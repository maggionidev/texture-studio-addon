# SPDX-License-Identifier: GPL-3.0-or-later

from collections import defaultdict
from math import ceil, floor

import numpy as np


MODES = (
    ('POLYGON', "Polygon", "Click a face in the viewport"),
    ('MESH', "Connected Mesh", "Click a connected component"),
    ('ISLAND', "UV Island", "Click a face belonging to a UV island"),
    ('SELECTION', "Selected Faces", "Fill faces selected in Edit Mode"),
    ('FULL', "Full Image", "Fill the entire target image"),
    ('FLOOD', "Flood Fill 2D", "Fill connected pixels within the selected tolerance"),
)
CLICK_MODES = {'POLYGON', 'MESH', 'ISLAND'}


def faces_for(mesh, uv, eligible, mode, seed=None):
    if mode == 'SELECTION':
        return {face.index for face in mesh.polygons if face.select and face.index in eligible}
    if seed not in eligible:
        raise ValueError("Click a visible face of the active material.")
    if mode == 'POLYGON':
        return {seed}

    membership = defaultdict(list)
    keys_by_face = {}
    for index in sorted(eligible):
        face = mesh.polygons[index]
        if mode == 'MESH':
            keys = tuple(face.vertices)
        else:
            loops = tuple(face.loop_indices)
            keys = []
            for start, end in zip(loops, (*loops[1:], loops[0]), strict=True):
                endpoints = tuple(sorted((mesh.loops[i].vertex_index, *uv.uv[i].vector) for i in (start, end)))
                keys.append(endpoints)
        keys_by_face[index] = keys
        for key in keys:
            membership[key].append(index)

    visited = {seed}
    pending = [seed]
    while pending:
        face = pending.pop()
        for key in keys_by_face[face]:
            for adjacent in membership.pop(key, ()):
                if adjacent not in visited:
                    visited.add(adjacent)
                    pending.append(adjacent)
    return visited


def _triangle_pixels(points, width, height):
    (ax, ay), (bx, by), (cx, cy) = points
    area = (bx - ax) * (cy - ay) - (by - ay) * (cx - ax)
    if abs(area) < 1e-10:
        return None
    if area < 0:
        points = (points[0], points[2], points[1])
    px, py = zip(*points, strict=True)
    left = max(0, ceil(min(px) - 0.5))
    right = min(width, floor(max(px) - 0.5) + 1)
    bottom = max(0, ceil(min(py) - 0.5))
    top = min(height, floor(max(py) - 0.5) + 1)
    if left >= right or bottom >= top:
        return None
    x = np.arange(left, right) + 0.5
    y = np.arange(bottom, top)[:, None] + 0.5
    mask = np.ones((top - bottom, right - left), dtype=np.bool_)
    for (x0, y0), (x1, y1) in zip(points, (*points[1:], points[0]), strict=True):
        dx, dy = x1 - x0, y1 - y0
        edge = dx * (y - y0) - dy * (x - x0)
        # A half-open edge rule gives shared boundaries to only one triangle.
        mask &= edge >= 0 if dy > 0 or (dy == 0 and dx < 0) else edge > 0
    return (slice(bottom, top), slice(left, right)), mask


def _expand(covered, protected, margin):
    for _ in range(margin):
        expanded = covered.copy()
        for dy, dx in ((0, 1), (0, -1), (1, 0), (-1, 0), (1, 1), (1, -1), (-1, 1), (-1, -1)):
            ys = slice(max(0, dy), None if dy >= 0 else dy)
            xs = slice(max(0, dx), None if dx >= 0 else dx)
            yo = slice(max(0, -dy), None if dy <= 0 else -dy)
            xo = slice(max(0, -dx), None if dx <= 0 else -dx)
            expanded[ys, xs] |= covered[yo, xo]
        covered = expanded & ~protected
    return covered


def coverage(mesh, uv, eligible, selected, size, margin):
    width, height = size
    covered = np.zeros((height, width), dtype=np.bool_)
    protected = np.zeros_like(covered)
    overlap = np.zeros_like(covered)
    mesh.calc_loop_triangles()
    for triangle in mesh.loop_triangles:
        face = triangle.polygon_index
        if face not in eligible:
            continue
        chosen = face in selected
        coordinates = tuple(tuple(uv.uv[loop].vector) for loop in triangle.loops)
        if any(not -1e-6 <= value <= 1.000001 for point in coordinates for value in point):
            raise ValueError("Selective fill requires the active material's UVs inside tile 0–1.")
        hit = _triangle_pixels(tuple((u * width, v * height) for u, v in coordinates), width, height)
        if hit is None:
            continue
        placement, pixels = hit
        if chosen:
            overlap[placement] |= covered[placement] & pixels
            covered[placement] |= pixels
        else:
            protected[placement] |= pixels
    shared = covered & protected
    covered &= ~protected
    return _expand(covered, protected, margin), int((overlap | shared).sum()), int(shared.sum())


def image_pixels(image):
    width, height = image.size
    pixels = np.empty(width * height * 4, dtype=np.float32)
    image.pixels.foreach_get(pixels)
    return pixels.reshape(height, width, 4)


def flood_region(pixels, seed, tolerance):
    height, width, _ = pixels.shape
    x, y = seed
    if not (0 <= x < width and 0 <= y < height):
        raise ValueError("Click inside the target image.")

    reference = pixels[y, x]
    alpha = pixels[:, :, 3]
    limit = tolerance / 100 + 1e-7
    allowed = np.abs(alpha - reference[3]) <= limit
    for channel in range(3):
        # Hidden RGB in transparent pixels must not create invisible barriers.
        allowed &= np.abs(pixels[:, :, channel] * alpha - reference[channel] * reference[3]) <= limit

    covered = np.zeros_like(allowed)
    pending = [(x, y)]
    while pending:
        x, y = pending.pop()
        row = allowed[y]
        if not row[x]:
            continue
        left, right = x, x + 1
        while left > 0 and row[left - 1]:
            left -= 1
        while right < width and row[right]:
            right += 1
        row[left:right] = False
        covered[y, left:right] = True
        # A neighboring run needs only one seed, and diagonal-only pixels never connect.
        for adjacent in (y - 1, y + 1):
            if 0 <= adjacent < height:
                run = allowed[adjacent, left:right]
                start = run.copy()
                start[1:] &= ~run[:-1]
                pending.extend((left + int(pos), adjacent) for pos in np.flatnonzero(start))
    return covered


def color_pixels(image, covered, color, erase, *, pixels=None):
    if pixels is None:
        pixels = image_pixels(image)
    rgb = np.asarray(color)
    if image.colorspace_settings.name == 'sRGB':
        rgb = np.where(rgb <= .0031308, rgb * 12.92, 1.055 * rgb ** (1 / 2.4) - .055)
    rgba = np.asarray((0, 0, 0, 0) if erase else (*rgb, 1), dtype=np.float32)
    if not np.any(np.abs(pixels[covered] - rgba) > 1 / 510):
        return None
    pixels[covered] = rgba
    return pixels.reshape(-1)
