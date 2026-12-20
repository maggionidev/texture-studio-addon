# SPDX-License-Identifier: GPL-3.0-or-later

"""Import a local PBR set through the file browser or the Workspace drop handler."""

from pathlib import Path, PurePosixPath
from shutil import copyfileobj
from tempfile import TemporaryDirectory
from zipfile import BadZipFile, ZipFile

import bpy

from . import layers, library, masks, materials, painting, pbr_files, pbr_maps, workspace


_COLOR_CHANNELS = {"Base Color", "Emission"}
_FORMATS = (
    ('AUTO', "Automatic", "Use the channel and image format"),
    ('SRGB', "sRGB", "Read encoded sRGB color"),
    ('LINEAR', "Linear Rec.709", "Read scene-linear color"),
    ('DATA', "Non-Color", "Read untransformed numeric data"),
)
_TRANSFORMS = (
    ('NONE', "None", ""),
    ('INVERT', "Invert gloss", "Convert glossiness to roughness"),
    ('FLIP_GREEN', "Flip green (DirectX)", "Convert a DirectX normal map to OpenGL"),
    ('RED', "Red channel", ""),
    ('GREEN', "Green channel", ""),
    ('BLUE', "Blue channel", ""),
)
_DESTINATIONS = (
    ('AUTO', "Automatic", "Add a Fill Layer to an existing Maggioni Texture Studio material or create a new material"),
    ('MATERIAL', "New Material", "Assign a new material and keep the former slot recoverable"),
    ('LAYER', "Fill Layer", "Add an editable layer above the current stack"),
    ('MASK', "Mask", "Use an image as coverage on the active layer"),
)
_ERRORS = (ValueError, RuntimeError, OSError, BadZipFile, NotImplementedError)


def _format(channel, selected):
    if selected == 'AUTO':
        return None if channel in _COLOR_CHANNELS else "Non-Color"
    return {'SRGB': "sRGB", 'LINEAR': "Linear Rec.709", 'DATA': "Non-Color"}[selected]


def _image(path, entry, color_space):
    image = bpy.data.images.load(str(path), check_existing=False)
    if color_space:
        image.colorspace_settings.name = color_space
    width, height = image.size
    if (image.source != 'FILE' or not width or not height or width > 16384 or height > 16384
            or width * height > 100_000_000):
        raise ValueError(f"Unsupported image dimensions or format: {entry.name}")
    painting.pack(image)
    file_name = PurePosixPath(entry.name).name
    image.name = file_name
    image.filepath = f"//{file_name}"
    return image


def load_single_image(path):
    if not path.is_file() or path.suffix.lower() not in pbr_files.IMAGE_EXTENSIONS:
        raise ValueError("Choose a supported local image.")
    size = path.stat().st_size
    if not 0 < size <= pbr_files.MAX_IMAGE_SIZE:
        raise ValueError("The image exceeds the import size limit.")
    return _image(path, pbr_files.Entry(path.name, size), None)


def _read_images(path, choices):
    unique = {entry for entry, _, _ in choices.values()}
    if (any(entry.size <= 0 or entry.size > pbr_files.MAX_IMAGE_SIZE for entry in unique)
            or sum(entry.size for entry in unique) > pbr_files.MAX_SELECTED_SIZE):
        raise ValueError("The selected images exceed the import size limits.")
    loaded = {}
    result = {}

    def load(channel, entry, operation, color_space, image_path):
        key = entry, color_space
        if key not in loaded:
            loaded[key] = _image(image_path, entry, color_space)
        result[channel] = loaded[key], operation

    if path.is_dir():
        for channel, (entry, operation, color_space) in choices.items():
            image_path = path.joinpath(*PurePosixPath(entry.name).parts).resolve(strict=True)
            if not image_path.is_relative_to(path) or image_path.stat().st_size != entry.size:
                raise ValueError("The source folder changed. Select it again.")
            load(channel, entry, operation, color_space, image_path)
    else:
        with ZipFile(path) as archive, TemporaryDirectory(prefix="texture-studio-pbr-") as folder:
            extracted = {}
            for channel, (entry, operation, color_space) in choices.items():
                if entry not in extracted:
                    member = archive.getinfo(entry.name)
                    if member.file_size != entry.size:
                        raise ValueError("The ZIP changed. Select it again.")
                    suffix = PurePosixPath(entry.name).suffix.lower()
                    destination = Path(folder) / f"{len(extracted)}{suffix}"
                    with archive.open(member) as source, destination.open("xb") as output:
                        copyfileobj(source, output)
                    extracted[entry] = destination
                load(channel, entry, operation, color_space, extracted[entry])
    return result


def _mask_target(material):
    _, stack, conflict = layers.inspect(material)
    layer = layers.active(material, stack.node_tree) if stack is not None else None
    if conflict or layer is None or layers.is_merged(layer) or layers.merge_locked(layer):
        raise ValueError(conflict or "Select an editable original layer for the mask.")
    if masks.attached(layer, layer[layers.LAYER_ID]) or layer.inputs["Opacity"].is_linked:
        raise ValueError("Remove the existing mask or opacity link first.")
    return layer


def _apply(obj, name, kind, choices, path):
    if not materials.can_edit(obj):
        raise ValueError("Select an editable mesh in Object Mode.")
    previous = obj.active_material
    if kind == 'LAYER':
        _, _, conflict = layers.inspect(previous)
        if conflict:
            raise ValueError(conflict)
    target = _mask_target(previous) if kind == 'MASK' else None
    before = library._datablocks()
    try:
        maps = _read_images(path, choices)
        if target is not None:
            mask = masks.add(target, target[layers.LAYER_ID])
            try:
                texture = masks.source_nodes(mask, "A")[1]
                texture.image = maps["Mask"][0]
                masks.set_source(mask, "A", 'IMAGE')
                mask.label = name
            except Exception:
                masks.remove(previous, target, mask)
                raise
            return
        material = materials.new_managed_material(name)
        layer = layers.edit(material, 'ADD')
        layer.label = name
        imported = pbr_maps.add(layer, layer[layers.LAYER_ID], maps)
        if ("Normal" in choices and "Height" in choices
                and pbr_files.paired_baked_relief(choices["Normal"][0], choices["Height"][0])):
            imported.inputs[pbr_maps.strength_name("Height")].default_value = 0
        # The source owns only imported channels, so a partial set preserves the stack beneath it.
        for channel in layers.CHANNEL_NAMES:
            layer.inputs[f"Use {channel}"].default_value = channel in maps
        layers._sync(layer.id_data, [layer])
        if kind == 'LAYER':
            layers.copy_to_material(material, previous)
        else:
            materials.assign_material(obj, material)
    finally:
        library._discard_unused(library._datablocks() - before)


class TEXTURE_STUDIO_PG_import_image(bpy.types.PropertyGroup):
    name: bpy.props.StringProperty()


class TEXTURE_STUDIO_PG_import_map(bpy.types.PropertyGroup):
    name: bpy.props.StringProperty()
    image: bpy.props.StringProperty(
        name="Image",
        description="Choose the source image assigned to this PBR channel.",
    )
    color_space: bpy.props.EnumProperty(
        name="Color Space",
        description="Choose how Blender interprets the color values in this image.", items=_FORMATS,
    )
    transform: bpy.props.EnumProperty(
        name="Conversion",
        description="Choose whether to convert the source values when creating this map.", items=_TRANSFORMS,
    )


class TEXTURE_STUDIO_OT_import_pbr(bpy.types.Operator):
    bl_idname = "texture_studio.import_pbr"
    bl_label = "Import PBR"
    bl_description = "Import a material from textures in a local ZIP or folder"
    bl_options = {'UNDO'}

    filepath: bpy.props.StringProperty(subtype='FILE_PATH', options={'SKIP_SAVE'})
    directory: bpy.props.StringProperty(subtype='DIR_PATH', options={'SKIP_SAVE', 'HIDDEN'})
    files: bpy.props.CollectionProperty(type=bpy.types.OperatorFileListElement, options={'SKIP_SAVE', 'HIDDEN'})
    filter_glob: bpy.props.StringProperty(default="*.zip", options={'SKIP_SAVE', 'HIDDEN'})
    folder: bpy.props.BoolProperty(options={'SKIP_SAVE', 'HIDDEN'})
    review: bpy.props.BoolProperty(options={'SKIP_SAVE', 'HIDDEN'})
    name: bpy.props.StringProperty(
        name="Name",
        description="Enter the name displayed for this item.", options={'SKIP_SAVE'},
    )
    destination: bpy.props.EnumProperty(
        name="Destination",
        description="Choose whether to create a material, a layer, or a mask.", items=_DESTINATIONS, options={'SKIP_SAVE'},
    )
    images: bpy.props.CollectionProperty(type=TEXTURE_STUDIO_PG_import_image, options={'SKIP_SAVE'})
    maps: bpy.props.CollectionProperty(type=TEXTURE_STUDIO_PG_import_map, options={'SKIP_SAVE'})
    mask_image: bpy.props.StringProperty(
        name="Mask Image",
        description="Choose the source image to load as a grayscale mask.", options={'SKIP_SAVE'},
    )
    show_mask: bpy.props.BoolProperty(
        name="Preview Mask in Grayscale",
        description="Isolate the mask so you can inspect its coverage in grayscale.", default=True, options={'SKIP_SAVE'},
    )
    save_preset: bpy.props.BoolProperty(
        name="Save Local Preset",
        description="Save a reusable copy in the local Maggioni Texture Studio library.", options={'SKIP_SAVE'},
    )

    @classmethod
    def poll(cls, context):
        return materials.can_edit(context.object)

    def invoke(self, context, _event):
        if self.filepath or self.files:
            return self.execute(context)
        context.window_manager.fileselect_add(self)
        return {'RUNNING_MODAL'}

    def draw(self, _context):
        layout = self.layout
        if not self.maps:
            return
        layout.prop(self, "name")
        layout.prop(self, "destination")
        if self.destination == 'MASK':
            layout.prop_search(self, "mask_image", self, "images")
            layout.prop(self, "show_mask")
        else:
            columns = layout.row().split(factor=.22)
            columns.label(text="Channel")
            captions = columns.split(factor=.48)
            captions.label(text="Image")
            options = captions.row()
            options.label(text="Color Space")
            options.label(text="Conversion")
            for item in self.maps:
                row = layout.row().split(factor=.22)
                row.label(text=item.name)
                controls = row.split(factor=.48)
                controls.prop_search(item, "image", self, "images", text="")
                options = controls.row()
                options.prop(item, "color_space", text="")
                options.prop(item, "transform", text="")
        layout.prop(self, "save_preset")

    def _path(self):
        raw = self.directory if self.folder else self.filepath
        if not self.folder and self.files:
            if len(self.files) != 1:
                raise ValueError("Choose one ZIP or one image from the texture folder.")
            if not raw and self.directory:
                raw = str(Path(self.directory) / self.files[0].name)
        if not raw:
            raise ValueError("Choose a local ZIP file or texture folder.")
        path = Path(bpy.path.abspath(raw)).resolve()
        if path.is_file() and path.suffix.lower() in pbr_files.IMAGE_EXTENSIONS:
            return path.parent
        return path

    def _prepare(self, path):
        result = pbr_files.scan(path)
        self.images.clear()
        for entry in result.entries:
            self.images.add().name = entry.name
        for channel in pbr_files.CHANNELS:
            row = self.maps.add()
            row.name = channel
            if choice := result.channels.get(channel):
                row.image = choice.entry.name
                row.transform = choice.operation
        if not self.name:
            self.name = path.name if path.is_dir() else path.stem
        if not self.mask_image:
            for channel in ("AO", "Height", "Roughness", "Base Color"):
                if choice := result.channels.get(channel):
                    self.mask_image = choice.entry.name
                    break
        return result

    def execute(self, context):
        try:
            path = self._path()
            destination = self.destination
            if destination == 'AUTO':
                destination = 'LAYER' if materials.is_managed(context.object.active_material) else 'MATERIAL'
            if not self.maps:
                result = self._prepare(path)
                if self.review or (result.review and not bpy.app.background):
                    return context.window_manager.invoke_props_dialog(self, width=850, title="Review PBR Maps")
                if result.review:
                    raise ValueError("Some channels are uncertain. Review their assignments in Blender.")
            available = {entry.name: entry for entry in pbr_files.entries(path)}
            if destination == 'MASK':
                if not self.mask_image:
                    raise ValueError("Choose an image for the mask.")
                choices = {"Mask": (available[self.mask_image], 'NONE', "Non-Color")}
            else:
                choices = {row.name: (available[row.image], row.transform, _format(row.name, row.color_space))
                           for row in self.maps if row.image}
                if not choices or not choices.keys() <= set(pbr_files.CHANNELS):
                    raise ValueError("Assign at least one image to a supported channel.")
            if any(operation == 'FLIP_GREEN' and channel != "Normal"
                   or operation == 'INVERT' and channel != "Roughness"
                   or operation in {'RED', 'GREEN', 'BLUE'} and channel in _COLOR_CHANNELS | {"Normal"}
                   for channel, (_, operation, _) in choices.items()):
                raise ValueError("Choose a conversion that is compatible with its channel.")
            name = self.name.strip()
            if not name:
                raise ValueError("Enter a name for the import.")
            if self.save_preset:
                library._validate_title(name)
            _apply(context.object, name, destination, choices, path)
        except KeyError:
            self.report({'WARNING'}, "A selected image is unavailable. Select the source again.")
            return {'CANCELLED'}
        except _ERRORS as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        if destination == 'MASK' and self.show_mask:
            material = context.object.active_material
            _, stack, _ = layers.inspect(material)
            layer = layers.active(material, stack.node_tree)
            try:
                masks.show_preview(material, stack, masks.attached(layer, layer[layers.LAYER_ID]))
            except _ERRORS as error:
                self.report({'WARNING'}, f"Mask imported. Preview: {error}")
        label = {'MATERIAL': "new material", 'LAYER': "new Fill Layer", 'MASK': "mask"}[destination]
        self.report({'INFO'}, f"Imported {len(choices)} channels from {path.name} as a {label}.")
        if not context.object.data.uv_layers:
            self.report({'WARNING'}, "Import complete. Add a UV map to display the textures on this mesh.")
        if self.save_preset:
            if bpy.ops.texture_studio.save_preset('EXEC_DEFAULT', kind=destination, title=name) == {'CANCELLED'}:
                self.report({'WARNING'}, "Import completed. Save the preset again from Library.")
        return {'FINISHED'}


class TEXTURE_STUDIO_FH_import_pbr(bpy.types.FileHandler):
    bl_idname = "TEXTURE_STUDIO_FH_import_pbr"
    bl_label = "Maggioni Texture Studio PBR Set"
    bl_import_operator = "texture_studio.import_pbr"
    bl_file_extensions = ";".join((".zip", *pbr_files.IMAGE_EXTENSIONS))

    @classmethod
    def poll_drop(cls, context):
        return (context.area is not None and context.area.type == 'VIEW_3D'
                and workspace.is_texture_studio(context.workspace) and materials.can_edit(context.object))


CLASSES = (
    TEXTURE_STUDIO_PG_import_image,
    TEXTURE_STUDIO_PG_import_map,
    TEXTURE_STUDIO_OT_import_pbr,
    TEXTURE_STUDIO_FH_import_pbr,
)
