# SPDX-License-Identifier: GPL-3.0-or-later
"""Bake Maggioni Texture Studio channels on an evaluated mesh in a scratch scene."""

from array import array
from math import isfinite
from pathlib import Path
from tempfile import TemporaryDirectory
from types import SimpleNamespace

import bmesh
import bpy

from . import blends, decals, filters, layers, masks, materials, painting, pbr_files


CHANNELS = tuple(name for name in layers.CHANNEL_NAMES if name != "Emission Strength")
COLOR_CHANNELS = {"Base Color", "Emission"}
LAST_MATERIAL = "texture_studio_baked_material"
PREVIEW_IMAGE = "texture_studio_2d_preview"


def _feed(tree, source, target):
    if source.is_output:
        tree.links.new(source, target)
    elif source.is_linked:
        tree.links.new(source.links[0].from_socket, target)
    else:
        value = source.default_value
        if target.type == 'RGBA' and source.type != 'RGBA':
            value = (value, value, value, 1)
        target.default_value = value


def _math(tree, operation, first, second):
    node = tree.nodes.new('ShaderNodeMath')
    node.operation = operation
    _feed(tree, first, node.inputs[0])
    _feed(tree, second, node.inputs[1])
    return node.outputs[0]


def _straight_color(tree, texture, scratch_images):
    # Cycles associates RGB with alpha when both outputs of the same texture
    # are used. Sample RGB separately so the baked coverage is applied once.
    links = tuple(texture.outputs["Color"].links)
    source = texture.image
    if not links or source is None or source.alpha_mode != 'STRAIGHT':
        return
    image = source.copy()
    scratch_images.append(image)
    image.alpha_mode = 'CHANNEL_PACKED'
    if source.source == 'GENERATED' or source.is_dirty:
        pixels = array('f', [0]) * len(source.pixels)
        source.pixels.foreach_get(pixels)
        image.pixels.foreach_set(pixels)
        image.update()
    color = tree.nodes.new('ShaderNodeTexImage')
    color.image = image
    color.interpolation = texture.interpolation
    color.projection = texture.projection
    color.projection_blend = texture.projection_blend
    color.extension = texture.extension
    _feed(tree, texture.inputs["Vector"], color.inputs["Vector"])
    for link in links:
        tree.links.new(color.outputs["Color"], link.to_socket)


def _layer_outputs(group, enabled, scratch_images):
    output = next(node for node in group.nodes if node.type == 'GROUP_OUTPUT' and node.is_active_output)
    controls = next(node for node in group.nodes if node.type == 'GROUP_INPUT')
    visibility = next((link.to_node for link in controls.outputs["Visible"].links
                       if link.to_node.type == 'MATH' and link.to_node.operation == 'MULTIPLY'), None)
    if visibility is None:
        raise ValueError("The layer's visibility mixer changed.")
    coverage = visibility.outputs[0]
    if texture := group.nodes.get(painting.IMAGE_NODE):
        _straight_color(group, texture, scratch_images)
        coverage = _math(group, 'MULTIPLY', coverage, texture.outputs["Alpha"])
    elif texture := group.nodes.get(decals.IMAGE_NODE):
        _straight_color(group, texture, scratch_images)
    for name in enabled:
        mixer = blends._mixer(group, name)
        target = output.inputs[name]
        if mixer is None and group.get(layers.TEMPLATE_KEY) == layers.LEGACY_FILL_SCHEMA and target.is_linked:
            mixer = target.links[0].from_node
        if mixer is None or mixer.type != 'MIX':
            raise ValueError(f"The layer's {name} mixer changed.")
        inputs = {socket.name: socket for socket in mixer.inputs if socket.enabled}
        if name == "Normal" and mixer.data_type == 'VECTOR':
            detail = next((node for node in group.nodes if node.get(blends.DETAIL_VECTOR)), None)
            if detail is None:
                if not blends.slim_template(group):
                    raise ValueError("The layer's tangent normal mixer changed.")
                detail = next(node for node in group.nodes if node.get(blends.DETAIL_VECTOR))
            encode = group.nodes.new('ShaderNodeVectorMath')
            encode.operation = 'MULTIPLY_ADD'
            group.links.new(detail.outputs[0], encode.inputs[0])
            encode.inputs[1].default_value = (0.5, 0.5, 0.5)
            encode.inputs[2].default_value = (0.5, 0.5, 0.5)
            group.links.new(encode.outputs[0], target)
        elif name == "Alpha":
            coverage = _math(group, 'MULTIPLY', coverage, inputs["B"])
        else:
            _feed(group, inputs["B"], target)
    group.links.new(coverage, output.inputs["Alpha"])


def _isolate(tree, layer_name, scratch_groups, scratch_images):
    layer = tree.nodes[layer_name]
    enabled = {name for name in layers.CHANNEL_NAMES if layer.inputs[f"Use {name}"].default_value}
    if any(layer.inputs[f"Use {name}"].is_linked for name in layers.CHANNEL_NAMES):
        raise ValueError("The layer has externally driven channel switches. Bake the stack instead.")
    group = layer.node_tree.copy()
    scratch_groups.append(group)
    layer.node_tree = group
    _layer_outputs(group, enabled, scratch_images)
    output = next(node for node in tree.nodes if node.type == 'GROUP_OUTPUT' and node.is_active_output)
    coverage = layer.outputs["Alpha"]
    parent_id = layers.parent_id(layer)
    if parent_id:
        parent = next(node for node in layers.ordered(tree) if node[layers.LAYER_ID] == parent_id)
        parent_weight = _math(tree, 'MULTIPLY', parent.inputs["Visible"], parent.inputs["Opacity"])
        coverage = _math(tree, 'MULTIPLY', coverage, parent_weight)
    source = next(node for node in tree.nodes if node.type == 'GROUP_INPUT' and node.get(layers.STACK_KEY))
    for name in layers.CHANNEL_NAMES:
        if name == "Alpha":
            channel = coverage
        elif name in enabled:
            channel = layer.outputs[name]
        else:
            channel = source.outputs[name]
        tree.links.new(channel, output.inputs[name])


def _prepare(source, shader_name, stack_name, layer_name, scratch_groups, scratch_images, mask_name):
    tree = source.node_tree
    shader = tree.nodes[shader_name]
    if layer_name or mask_name:
        stack = tree.nodes[stack_name]
        group = stack.node_tree.copy()
        scratch_groups.append(group)
        stack.node_tree = group
        if layer_name:
            _isolate(group, layer_name, scratch_groups, scratch_images)
        if mask_name:
            output = next(node for node in group.nodes if node.type == 'GROUP_OUTPUT' and node.is_active_output)
            if masks.PREVIEW_SOCKET not in output.inputs:
                group.interface.new_socket(masks.PREVIEW_SOCKET, in_out='OUTPUT', socket_type='NodeSocketFloat')
            group.links.new(group.nodes[mask_name].outputs["Mask"], output.inputs[masks.PREVIEW_SOCKET])
    emission = tree.nodes.new('ShaderNodeEmission')
    if mask_name:
        tree.links.new(stack.outputs[masks.PREVIEW_SOCKET], emission.inputs["Color"])
    tree.links.new(emission.outputs[0], tree.get_output_node('CYCLES').inputs["Surface"])
    target = tree.nodes.new('ShaderNodeTexImage')
    target.select = True
    tree.nodes.active = target
    return shader, emission, target


def _route(tree, shader, emission, channel):
    for socket in emission.inputs:
        for link in tuple(socket.links):
            tree.links.remove(link)
    emission.inputs["Strength"].default_value = 1
    _feed(tree, shader.inputs[channel], emission.inputs["Color"])
    if channel == "Emission":
        _feed(tree, shader.inputs["Emission Strength"], emission.inputs["Strength"])


def _rebuild(name, images, baked_relief):
    result = materials.new_managed_material(f"{name} · Baked")
    shader = materials.editable_group(result)
    try:
        for index, (channel, image) in enumerate(images.items()):
            texture = result.node_tree.nodes.new('ShaderNodeTexImage')
            texture.label = channel
            texture.image = image
            texture.location = (-340, 220 - index * 290)
            result.node_tree.links.new(texture.outputs["Color"], shader.inputs[channel])
        if baked_relief:
            bump = next(node for node in shader.node_tree.nodes if node.type == 'BUMP')
            bump.inputs["Strength"].default_value = 0
        del result[materials.ID_KEY]
        del result[materials.GROUP_KEY]
        del result[materials.SCHEMA_KEY]
        result.use_fake_user = True
        return result
    except Exception:
        group = shader.node_tree
        bpy.data.materials.remove(result)
        bpy.data.node_groups.remove(group)
        raise


def bake(context, settings, *, preview=False, mask_name=None):
    from . import stack_cache

    stack_cache.restore_live()
    output_folder = settings.directory
    if not preview and not output_folder.strip():
        raise ValueError("Choose an existing output folder.")
    obj = context.object
    if not bpy.app.build_options.cycles:
        raise ValueError("Cycles is required for PBR baking.")
    if not materials.can_edit(obj) or not any(uv.active_render for uv in obj.data.uv_layers):
        raise ValueError("Select a mesh in Object Mode with a UV map marked for rendering.")
    original = obj.active_material
    shader, stack, conflict = layers.inspect(original)
    if conflict:
        raise ValueError(conflict)
    layer_name = None
    if settings.source == 'LAYER':
        layer = layers.active(original, stack.node_tree) if stack else None
        if (layer is None or layers.is_group(layer) or layers.is_merged(layer)
                or layer.node_tree.get(filters.KIND)):
            raise ValueError("Select a layer with independent PBR inputs. Groups, merged layers and filters require the stack source.")
        layer_name = layer.name
    channels = ["Mask"] if mask_name else [channel for channel in CHANNELS if channel in settings.channels]
    if not channels:
        raise ValueError("Select at least one map.")
    prefix = settings.prefix.strip()
    if not prefix or prefix in {".", ".."} or any(char in prefix for char in '<>:"/\\|?*'):
        raise ValueError("Enter a file name prefix without path separators or reserved characters.")
    directory = Path(bpy.path.abspath(output_folder)) if output_folder else None
    suffix = ".exr" if settings.format == 'OPEN_EXR' else ".png"
    depth = settings.exr_depth if settings.format == 'OPEN_EXR' else settings.png_depth
    names = {channel: f"{prefix}_{channel.lower().replace(' ', '_')}{suffix}" for channel in channels}
    baked_relief = "Normal" in channels and settings.source == 'STACK'
    if baked_relief:
        names["Normal"] = f"{prefix}_{pbr_files.NORMAL_WITH_HEIGHT}{suffix}"
    if mask_name:
        names["Mask"] = f"{prefix}.png"
    if directory is not None:
        if not directory.is_dir():
            raise ValueError("Choose an existing output folder.")
        if any((directory / name).exists() for name in names.values()):
            raise ValueError("An output file already exists. Choose another prefix or folder.")

    mesh = sample = scratch = scene = None
    groups = []
    source_images = []
    images = {}
    written = []
    success = False
    window_manager = context.window_manager
    window_manager.progress_begin(0, len(channels))
    try:
        context.view_layer.update()
        depsgraph = context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(depsgraph)
        mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=depsgraph)
        uv = next((item for item in mesh.uv_layers if item.active_render), None)
        faces = [face for face in mesh.polygons if face.material_index == obj.active_material_index]
        if uv is None or not faces:
            raise ValueError("The evaluated mesh needs UVs and faces using the active material.")
        uv_name = uv.name
        coords = uv.uv
        for face in faces:
            polygon = [coords[index].vector for index in face.loop_indices]
            if any(not isfinite(value) or value < -1e-6 or value > 1.000001
                   for point in polygon for value in point):
                raise ValueError("Bake UVs must be finite and inside the 0–1 tile.")
            area = sum(first.x * second.y - first.y * second.x
                       for first, second in zip(polygon, polygon[1:] + polygon[:1], strict=True))
            if abs(area) < 1e-12:
                raise ValueError("The active material has a face with no UV area.")
        if len(faces) != len(mesh.polygons):
            location = mesh.texspace_location.copy()
            size = mesh.texspace_size.copy()
            mesh.use_auto_texspace = False
            mesh.texspace_location = location
            mesh.texspace_size = size
            edit = bmesh.new()
            try:
                edit.from_mesh(mesh)
                bmesh.ops.delete(edit, geom=[face for face in edit.faces
                                             if face.material_index != obj.active_material_index],
                                 context='FACES')
                edit.to_mesh(mesh)
                mesh.uv_layers[uv_name].active_render = True
            finally:
                edit.free()
        mesh.materials.clear()
        scratch = original.copy()
        mesh.materials.append(scratch)
        for face in mesh.polygons:
            face.material_index = 0
        shader, emission, target = _prepare(scratch, shader.name, stack.name if stack else None,
                                            layer_name, groups, source_images, mask_name)

        scene = bpy.data.scenes.new("Maggioni Texture Studio PBR Bake")
        scene.render.engine = 'CYCLES'
        scene.cycles.device = 'CPU'
        scene.cycles.samples = settings.samples
        scene.view_settings.view_transform = 'Standard'
        sample = bpy.data.objects.new("Maggioni Texture Studio Bake Mesh", mesh)
        sample.matrix_world = evaluated.matrix_world.copy()
        scene.collection.objects.link(sample)
        view_layer = scene.view_layers[0]
        view_layer.objects.active = sample
        sample.select_set(True, view_layer=view_layer)

        size = int(settings.resolution)
        with TemporaryDirectory(prefix="texture-studio-bake-") as temp:
            with context.temp_override(scene=scene, view_layer=view_layer, object=sample, active_object=sample,
                                       selected_objects=[sample], selected_editable_objects=[sample]):
                for index, channel in enumerate(channels):
                    image = bpy.data.images.new(names[channel], size, size, alpha=False, float_buffer=True,
                                                is_data=channel not in COLOR_CHANNELS)
                    images[channel] = image
                    target.image = image
                    tree = scratch.node_tree
                    surface = tree.get_output_node('CYCLES').inputs["Surface"]
                    normal_pass = baked_relief and channel == "Normal"
                    if normal_pass:
                        tree.links.new(shader.outputs["Surface"], surface)
                    elif not mask_name:
                        tree.links.new(emission.outputs[0], surface)
                        _route(tree, shader, emission, channel)
                    if bpy.ops.object.bake(type='NORMAL' if normal_pass else 'EMIT',
                                           normal_space='TANGENT', target='IMAGE_TEXTURES',
                                           margin=settings.margin, uv_layer=uv_name) != {'FINISHED'}:
                        raise RuntimeError(f"Cycles could not bake {channel}.")
                    output = scene.render.image_settings
                    output.file_format = settings.format
                    output.color_mode = 'BW' if mask_name else 'RGB'
                    output.color_depth = depth
                    path = Path(temp) / names[channel]
                    image.save_render(str(path), scene=scene)
                    if mask_name:
                        destination = directory / names[channel]
                        with destination.open('xb') as stream:
                            written.append(destination)
                            stream.write(path.read_bytes())
                        success = True
                        return destination
                    packed = bpy.data.images.load(str(path), check_existing=False)
                    images[channel] = packed
                    target.image = None
                    bpy.data.images.remove(image)
                    if channel not in COLOR_CHANNELS:
                        packed.colorspace_settings.name = "Non-Color"
                    packed.pack()
                    packed.filepath = "//" + names[channel]
                    if directory is not None:
                        destination = directory / names[channel]
                        with destination.open('xb') as stream:
                            written.append(destination)
                            stream.write(path.read_bytes())
                    window_manager.progress_update(index + 1)
        if preview:
            image = images["Base Color"]
            image.name = f"{original.name} · Base Color Preview"
            image[PREVIEW_IMAGE] = True
            success = True
            return image
        material = _rebuild(original.name, images, baked_relief)
        original[LAST_MATERIAL] = material
        success = True
        return material
    finally:
        window_manager.progress_end()
        if sample is not None:
            bpy.data.objects.remove(sample, do_unlink=True)
        if scene is not None:
            bpy.data.scenes.remove(scene)
        if mesh is not None:
            bpy.data.meshes.remove(mesh)
        if scratch is not None:
            bpy.data.materials.remove(scratch)
        for group in groups:
            bpy.data.node_groups.remove(group)
        for image in source_images:
            bpy.data.images.remove(image)
        if mask_name or not success:
            for image in images.values():
                bpy.data.images.remove(image)
        if not success:
            for path in written:
                path.unlink(missing_ok=True)


class TEXTURE_STUDIO_OT_preview_2d(bpy.types.Operator):
    bl_idname = "texture_studio.preview_2d"
    bl_label = "Refresh Base Color Preview"
    bl_description = "Bake the composed Base Color to the active mesh UVs for this 2D editor"
    bl_options = {'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.object
        return (context.area is not None and context.area.type == 'IMAGE_EDITOR'
                and materials.can_edit(obj) and materials.is_managed(obj.active_material))

    def execute(self, context):
        editor = context.area.spaces.active
        settings = SimpleNamespace(source='STACK', channels={"Base Color"}, prefix="base_color_preview",
                                   directory="", format='PNG', png_depth='16', resolution='512',
                                   samples=1, margin=4)
        try:
            image = bake(context, settings, preview=True)
        except (ValueError, OSError, RuntimeError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}

        previous = editor.image
        editor.mode = 'VIEW'
        editor.image = image
        if previous is not None and previous.get(PREVIEW_IMAGE) and previous.users == 0:
            bpy.data.images.remove(previous)
        region = next((region for region in context.area.regions if region.type == 'WINDOW'), None)
        if region is not None:
            with context.temp_override(region=region):
                if bpy.ops.image.view_all.poll():
                    bpy.ops.image.view_all(fit_view=True)
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_bake_pbr(bpy.types.Operator):
    bl_idname = "texture_studio.bake_pbr"
    bl_label = "Bake PBR Maps"
    bl_description = "Bake editable PBR channels into images and build a separate material"
    bl_options = {'UNDO'}

    source: bpy.props.EnumProperty(name="Source", description="Choose which part of the material supplies the baked pixels.", items=[
        ('STACK', "Composed Stack", "Bake the material's composed channels"),
        ('LAYER', "Selected Layer", "Bake the selected layer and its coverage"),
    ])
    resolution: bpy.props.EnumProperty(name="Resolution", description="Set the width and height of the texture in pixels.", items=[
        (str(size), str(size), f"{size} × {size} pixels") for size in (512, 1024, 2048, 4096, 8192)
    ], default='1024')
    channels: bpy.props.EnumProperty(name="Maps", description="Choose the material channels to bake.", items=[
        (name, name, "", 1 << index) for index, name in enumerate(CHANNELS)
    ], options={'ENUM_FLAG'}, default=set(CHANNELS))
    format: bpy.props.EnumProperty(name="Format", description="Choose the file format for exported maps.", items=[
        ('PNG', "PNG", "Save unsigned normalized maps"),
        ('OPEN_EXR', "OpenEXR", "Preserve linear values and HDR emission"),
    ])
    png_depth: bpy.props.EnumProperty(
        name="Bit Depth",
        description="Set the precision used to store each channel of the exported image.", items=[('8', "8-bit", ""), ('16', "16-bit", "")], default='16',
    )
    exr_depth: bpy.props.EnumProperty(
        name="Bit Depth",
        description="Set the precision used to store each channel of the exported image.", items=[('16', "Half Float", ""), ('32', "Full Float", "")],
    )
    margin: bpy.props.IntProperty(
        name="Margin",
        description="Extend baked pixels past UV island edges by this many pixels.", default=16, min=0, max=256,
    )
    samples: bpy.props.IntProperty(
        name="Samples",
        description="Set the number of Cycles samples used for each baked pixel.", default=8, min=1, max=4096,
    )
    directory: bpy.props.StringProperty(
        name="Output Folder",
        description="Choose where to write the exported texture maps.", subtype='DIR_PATH',
    )
    prefix: bpy.props.StringProperty(
        name="File Name Prefix",
        description="Add this prefix to each exported map name.", default="material",
    )

    @classmethod
    def poll(cls, context):
        obj = context.object
        return materials.can_edit(obj) and materials.is_managed(obj.active_material)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=400)

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "source")
        layout.prop(self, "resolution")
        layout.label(text="Maps")
        grid = layout.grid_flow(columns=2, even_columns=True, align=True)
        for channel in CHANNELS:
            grid.prop_enum(self, "channels", channel)
        for name in ("format", "exr_depth" if self.format == 'OPEN_EXR' else "png_depth",
                     "margin", "samples", "directory", "prefix"):
            layout.prop(self, name)

    def execute(self, context):
        try:
            material = bake(context, self)
        except (ValueError, OSError, RuntimeError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        self.report({'INFO'}, f"Baked material: {material.name}")
        return {'FINISHED'}
