# SPDX-License-Identifier: GPL-3.0-or-later

"""Discover local PBR maps without opening non-image files or extracting a ZIP tree."""

from collections import defaultdict
from dataclasses import dataclass
import os
from pathlib import Path, PurePosixPath
import re
from stat import S_ISLNK
from zipfile import ZipFile


IMAGE_EXTENSIONS = (".png", ".jpg", ".jpeg", ".exr", ".tif", ".tiff", ".tga", ".webp", ".bmp", ".hdr")
MAX_IMAGES = 512
MAX_IMAGE_SIZE = 256 * 1024 * 1024
MAX_SELECTED_SIZE = 1024 * 1024 * 1024
CHANNELS = ("Base Color", "Roughness", "Metallic", "Normal", "Height", "AO", "Emission", "Alpha")
NORMAL_WITH_HEIGHT = "normal_with_height"
ALIASES = {
    "Base Color": "basecolor basecolour albedo albedomap diffuse diffusemap diff color colormap colour col basecol basecolormap",
    "Roughness": "roughness roughnessmap rough rgh",
    "Metallic": "metallic metallicmap metalness metalnessmap metal mtl",
    "Normal": "normalwithheight normalgl norgl normalopengl noropengl normalogl ogl normal normalmap nor nrm normaldx nordx normaldirectx nordirectx",
    "Height": "height heightmap displacement displacementmap displace disp bump",
    "AO": "ambientocclusion ambientocclusionmap occlusion ao",
    "Emission": "emission emissive emit",
    "Alpha": "opacity alpha transparency cutout",
    "Gloss": "glossiness glossinessmap gloss smoothness smooth",
    "Packed": "arm orm occlusionroughnessmetallic ambientocclusionroughnessmetallic",
}
_ALIAS_TO_CHANNEL = {name: channel for channel, names in ALIASES.items() for name in names.split()}
_TOKEN = re.compile(r"\d{3,5}x\d{3,5}|\d+k|\d+bit|[a-z]+[0-9]*|[0-9]+", re.ASCII)
_CAMEL = re.compile(r"([a-z])([A-Z])")
_QUALIFIER = re.compile(r"\d+k|\d{3,5}(?:x\d{3,5})?|\d+bit|png|jpg|jpeg|exr|tga|tif|tiff|srgb|linear|raw|map|tex|texture")
_PREVIEWS = {"preview", "thumb", "thumbnail", "render", "swatch", "sphere", "sample"}


@dataclass(frozen=True)
class Entry:
    name: str
    size: int


@dataclass(frozen=True)
class Choice:
    entry: Entry
    operation: str = 'NONE'
    priority: int = 30


@dataclass(frozen=True)
class Scan:
    entries: tuple
    channels: dict
    review: bool
    uncertain: tuple


def entries(path):
    if path.is_dir():
        found = []
        for folder, directories, files in os.walk(path):
            current = Path(folder)
            directories[:] = [name for name in directories if not (current / name).is_symlink()
                              and not (current / name).is_junction() and not name.startswith(".")
                              and name != "__MACOSX"]
            for name in files:
                image = current / name
                if (image.suffix.lower() in IMAGE_EXTENSIONS and not name.startswith(".")
                        and not image.is_symlink() and image.is_file()):
                    found.append(Entry(image.relative_to(path).as_posix(), image.stat().st_size))
                    if len(found) > MAX_IMAGES:
                        raise ValueError("Choose a folder with at most 512 texture images.")
    elif path.is_file() and path.suffix.lower() == ".zip":
        found = []
        seen = set()
        with ZipFile(path) as archive:
            for item in archive.infolist():
                name = PurePosixPath(item.filename)
                if (item.is_dir() or name.suffix.lower() not in IMAGE_EXTENSIONS
                        or "__MACOSX" in name.parts or name.name.startswith(".")):
                    continue
                if (name.is_absolute() or "\\" in item.filename or ".." in name.parts
                        or ":" in item.filename or S_ISLNK(item.external_attr >> 16)
                        or item.flag_bits & 1 or item.filename.casefold() in seen):
                    raise ValueError("The ZIP contains unsafe, encrypted or duplicate image entries.")
                seen.add(item.filename.casefold())
                found.append(Entry(item.filename, item.file_size))
                if len(found) > MAX_IMAGES:
                    raise ValueError("Choose a ZIP with at most 512 texture images.")
    else:
        raise ValueError("Choose a local ZIP file or texture folder.")
    if not found:
        raise ValueError("No supported texture images were found.")
    return tuple(sorted(found, key=lambda entry: entry.name.casefold()))


def _tokens(value):
    return _TOKEN.findall(_CAMEL.sub(r"\1 \2", value).casefold())


def _strip_qualifiers(tokens):
    return [token for token in tokens if not _QUALIFIER.fullmatch(token)]


def _match(tokens):
    stripped = _strip_qualifiers(tokens)
    for count in range(min(4, len(stripped)), 0, -1):
        alias = "".join(stripped[-count:])
        if channel := _ALIAS_TO_CHANNEL.get(alias):
            return channel, alias, "".join(stripped[:-count])
    for count in range(min(4, len(stripped) - 1), 0, -1):
        alias = "".join(stripped[:count])
        if channel := _ALIAS_TO_CHANNEL.get(alias):
            return channel, alias, "".join(stripped[count:])
    return None, "", "".join(stripped)


def paired_baked_relief(normal, height):
    normal = PurePosixPath(normal.name)
    height = PurePosixPath(height.name)
    marker = f"_{NORMAL_WITH_HEIGHT}"
    stem = normal.stem.casefold()
    return (stem.endswith(marker) and normal.parent == height.parent
            and normal.suffix.casefold() == height.suffix.casefold()
            and height.stem.casefold() == stem.removesuffix(marker) + "_height")


def scan(path):
    images = entries(path)
    candidates = defaultdict(list)
    identified_sets = set()
    unknown = []
    for entry in images:
        name = PurePosixPath(entry.name)
        tokens = _tokens(name.stem)
        if set(tokens) & _PREVIEWS:
            continue
        channel, alias, stem = _match(tokens)
        priority = 30
        if channel is None:
            channel, alias, _ = _match(_tokens(name.parent.name))
            stem = "".join(_strip_qualifiers(tokens))
            priority = 15
        if channel is None:
            unknown.append((entry, stem))
            continue
        if stem:
            identified_sets.add(stem)
        if channel == "Packed":
            for output, component in (("AO", 'RED'), ("Roughness", 'GREEN'), ("Metallic", 'BLUE')):
                candidates[output].append(Choice(entry, component, 10))
            continue
        operation = 'NONE'
        if channel == "Gloss":
            channel, operation, priority = "Roughness", 'INVERT', priority - 3
        elif channel == "Normal":
            if alias.endswith(("dx", "directx")):
                operation, priority = 'FLIP_GREEN', priority - 3
            elif alias.endswith(("gl", "opengl")):
                priority += 3
        candidates[channel].append(Choice(entry, operation, priority))

    selected = {}
    uncertain = {entry.name for entry, stem in unknown if not stem or stem not in identified_sets}
    for channel, options in candidates.items():
        best = max(option.priority for option in options)
        matching = [option for option in options if option.priority == best]
        if len(matching) == 1:
            selected[channel] = matching[0]
        else:
            uncertain.add(channel)
    if len(identified_sets) > 1:
        uncertain.add("Multiple texture sets")
    return Scan(images, selected, bool(uncertain or "Base Color" not in selected), tuple(sorted(uncertain)))
