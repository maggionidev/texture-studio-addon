# SPDX-License-Identifier: GPL-3.0-or-later

"""Rasterize Blender text outlines into packed decal images."""

from base64 import b64decode, b64encode
from pathlib import Path
import re
from tempfile import TemporaryDirectory

import bpy
import numpy as np

KEY = "texture_studio_text"
MAX_BODY = 256
MAX_FONT_BYTES = 16 * 1024 * 1024
ALIGNMENTS = (
    ('LEFT', "Left", "Align the start of each line"),
    ('CENTER', "Center", "Center each line"),
    ('RIGHT', "Right", "Align the end of each line"),
)


def settings(image):
    return image.get(KEY) if image else None


def label(image):
    body = settings(image)["body"].replace(r"\n", " ")
    preview = " ".join(body.split())
    return f"Text · {preview[:24]}{'…' if len(preview) > 24 else ''}"


def embed_font(filepath):
    path = Path(filepath)
    if path.suffix.lower() not in {".ttf", ".otf"}:
        raise ValueError("Choose a TTF or OTF font.")
    with path.open('rb') as source:
        data = source.read(MAX_FONT_BYTES + 1)
    if not data or len(data) > MAX_FONT_BYTES:
        raise ValueError("Choose a font of up to 16 MiB.")
    encoded = b64encode(data)
    with TemporaryDirectory(prefix="texture-studio-font-") as folder:
        payload = Path(folder) / "font.txt"
        payload.write_bytes(b"\n".join(encoded[offset:offset + 4096] for offset in range(0, len(encoded), 4096)))
        font = bpy.data.texts.load(str(payload), internal=True)
    font.name = f"Maggioni Texture Studio Font · {path.name}"
    font["filename"] = path.name
    return font


def _outlines(body, alignment, tracking, line_spacing, font):
    curve = bpy.data.curves.new("Maggioni Texture Studio Text Outline", 'FONT')
    obj = bpy.data.objects.new("Maggioni Texture Studio Text Outline", curve)
    try:
        curve.body = body
        curve.align_x = alignment
        curve.space_character = tracking
        curve.space_line = line_spacing
        if font is not None:
            curve.font = font
        mesh = obj.to_mesh()
        if mesh is None or not mesh.polygons:
            raise ValueError("The chosen font produced no visible glyphs.")
        mesh.calc_loop_triangles()
        coordinates = np.empty((len(mesh.vertices), 3), dtype=np.float32)
        mesh.vertices.foreach_get("co", coordinates.ravel())
        indices = np.empty((len(mesh.loop_triangles), 3), dtype=np.int32)
        mesh.loop_triangles.foreach_get("vertices", indices.ravel())
        return coordinates[:, :2], indices
    finally:
        obj.to_mesh_clear()
        bpy.data.objects.remove(obj)
        bpy.data.curves.remove(curve)


def _font_outlines(body, alignment, tracking, line_spacing, font):
    if font is None:
        return _outlines(body, alignment, tracking, line_spacing, None)
    with TemporaryDirectory(prefix="texture-studio-font-") as folder:
        suffix = Path(font["filename"]).suffix
        path = Path(folder) / f"font{suffix}"
        path.write_bytes(b64decode("".join(font.as_string().splitlines()), validate=True))
        native_font = bpy.data.fonts.load(str(path), check_existing=False)
        try:
            return _outlines(body, alignment, tracking, line_spacing, native_font)
        finally:
            bpy.data.fonts.remove(native_font)


def _coverage(points, triangles):
    # Raster coordinates are bottom-up, matching Blender's Image.pixels.
    oversample, padding = 2, 4
    minimum = points.min(axis=0)
    extent = points.max(axis=0) - minimum
    if min(extent) <= 0:
        raise ValueError("The text must have a visible width and height.")
    scale = (1024 - 2 * padding) / max(extent)
    width, height = np.rint(extent * scale).astype(int) + 2 * padding
    projected = ((points - minimum) * scale + padding) * oversample
    canvas = np.zeros((height * oversample, width * oversample), dtype=bool)

    for triangle in projected[triangles]:
        start_x, start_y = np.floor(triangle.min(axis=0)).astype(int)
        end_x, end_y = np.ceil(triangle.max(axis=0)).astype(int)
        a, b, c = triangle
        ab, bc, ca = b - a, c - b, a - c
        area = ab[0] * (c[1] - a[1]) - ab[1] * (c[0] - a[0])
        if not area or start_x == end_x or start_y == end_y:
            continue
        x = np.arange(start_x, end_x)[None, :] + .5
        y = np.arange(start_y, end_y)[:, None] + .5
        sign = 1 if area > 0 else -1
        inside = (
            (sign * (ab[0] * (y - a[1]) - ab[1] * (x - a[0])) >= 0)
            & (sign * (bc[0] * (y - b[1]) - bc[1] * (x - b[0])) >= 0)
            & (sign * (ca[0] * (y - c[1]) - ca[1] * (x - c[0])) >= 0)
        )
        canvas[start_y:end_y, start_x:end_x] |= inside
    return canvas.reshape(height, oversample, width, oversample).mean(axis=(1, 3), dtype=np.float32)


def make_image(body, alignment, tracking, line_spacing, font=None):
    if not body.strip() or len(body) > MAX_BODY:
        raise ValueError(f"Enter visible text of up to {MAX_BODY} characters.")
    content = re.sub(r"\\([\\n])", lambda match: "\n" if match[1] == "n" else "\\", body)
    if not content.strip():
        raise ValueError("Enter visible text.")
    points, triangles = _font_outlines(content, alignment, tracking, line_spacing, font)
    alpha = _coverage(points, triangles)
    if not alpha.any():
        raise ValueError("The text is too thin to rasterize at this size.")
    height, width = alpha.shape
    pixels = np.ones((height, width, 4), dtype=np.float32)
    pixels[:, :, 3] = alpha
    image = bpy.data.images.new("Maggioni Texture Studio Text", width=width, height=height, alpha=True)
    try:
        image.pixels.foreach_set(pixels.ravel())
        image.update()
        image.pack()
        if image.packed_file is None:
            raise ValueError("The text image could not be packed.")
        image[KEY] = {"body": body, "alignment": alignment, "tracking": tracking, "line_spacing": line_spacing}
        if font is not None:
            image[KEY]["font"] = font
        return image
    except Exception:
        bpy.data.images.remove(image)
        raise