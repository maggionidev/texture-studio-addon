# SPDX-License-Identifier: GPL-3.0-or-later

"""Native shader groups that feed imported images into editable Fill Layers."""

import bpy

from . import materials

OWNER = "texture_studio_pbr_maps_owner"
PROJECTION = "texture_studio_pbr_projection"
NORMAL_UV = "texture_studio_pbr_normal_uv"
PROJECTIONS = (
    ('UV', "UV", "Use the mesh's active UV map"),
    ('GENERATED', "Generated (Planar)", "Project along the local Z axis using the bounds of the mesh"),
    ('BOX', "Object (Box)", "Blend the three local projections using the surface direction"),
)
UV_SCALE = "UV Scale"
PROJECTED_SCALE = "Projection Scale"
COORDINATES = "Texture Coordinate"
SCALE = "Texture Scale"


def attached(layer, owner):
    return next((node for node in layer.id_data.nodes if node.type == 'GROUP' and node.get(OWNER) == owner), None)


def owns_input(source, socket):
    return bool(source and socket.is_linked and socket.links[0].from_socket == source.outputs.get(socket.name))


def validate(source, layer):
    if not source:
        return
    channels = {name for name, *_ in materials.CHANNELS}
    if (not source.node_tree or not source.node_tree.is_editable
            or not source.outputs or any(socket.is_linked for socket in source.inputs)
            or any(socket.name not in channels for socket in source.outputs)
            or any(not owns_input(source, layer.inputs[socket.name]) for socket in source.outputs)
            or any(link.to_node != layer or not owns_input(source, link.to_socket)
                   for socket in source.outputs for link in socket.links)):
        raise ValueError("Imported texture wiring changed.")


def _math(tree, operation, origin):
    node = tree.nodes.new('ShaderNodeMath')
    node.operation = operation
    node.inputs[0].default_value = 1
    tree.links.new(origin, node.inputs[1])
    return node.outputs[0]


def _output(tree, image, channel, operation):
    if operation in {'RED', 'GREEN', 'BLUE', 'FLIP_GREEN'}:
        separate = tree.nodes.new('ShaderNodeSeparateColor')
        tree.links.new(image.outputs["Color"], separate.inputs["Color"])
        if operation != 'FLIP_GREEN':
            return separate.outputs[operation.title()]
        combine = tree.nodes.new('ShaderNodeCombineColor')
        tree.links.new(separate.outputs["Red"], combine.inputs["Red"])
        tree.links.new(_math(tree, 'SUBTRACT', separate.outputs["Green"]), combine.inputs["Green"])
        tree.links.new(separate.outputs["Blue"], combine.inputs["Blue"])
        return combine.outputs["Color"]
    if channel in {"Base Color", "Normal", "Emission"}:
        return image.outputs["Color"]
    gray = tree.nodes.new('ShaderNodeRGBToBW')
    tree.links.new(image.outputs["Color"], gray.inputs["Color"])
    value = gray.outputs[0]
    return _math(tree, 'SUBTRACT', value) if operation == 'INVERT' else value


def strength_name(channel):
    return f"{channel} Strength"


def _input(tree, name, default, minimum, maximum):
    description = ("Scale the imported textures together on the surface" if name == SCALE
                   else f"Control the contribution of the imported {name.removesuffix(' Strength')} map")
    socket = tree.interface.new_socket(
        name, in_out='INPUT', socket_type='NodeSocketFloat', description=description,
    )
    socket.default_value = default
    socket.min_value = minimum
    socket.max_value = maximum


def _vector(tree, operation, source, second=None, scale=None):
    node = tree.nodes.new('ShaderNodeVectorMath')
    node.operation = operation
    tree.links.new(source, node.inputs[0])
    if second is not None:
        if isinstance(second, bpy.types.NodeSocket):
            tree.links.new(second, node.inputs[1])
        else:
            node.inputs[1].default_value = second
    if scale is not None:
        tree.links.new(scale, node.inputs["Scale"])
    return node.outputs["Vector"]


def _strength(tree, channel, original, factor):
    if channel == "Normal":
        # Vary only the tangent components. Retain the encoded Z hemisphere.
        centered = _vector(tree, 'SUBTRACT', original, (.5, .5, 0))
        axes = tree.nodes.new('ShaderNodeCombineXYZ')
        for name in ("X", "Y"):
            tree.links.new(factor, axes.inputs[name])
        axes.inputs["Z"].default_value = 1
        scaled = _vector(tree, 'MULTIPLY', centered, axes.outputs[0])
        return _vector(tree, 'ADD', scaled, (.5, .5, 0))
    if channel in {"Base Color", "Emission"}:
        return _vector(tree, 'SCALE', original, scale=factor)
    node = tree.nodes.new('ShaderNodeMath')
    node.operation = 'MULTIPLY'
    if channel in {"AO", "Alpha"}:
        neutral = tree.nodes.new('ShaderNodeMath')
        neutral.operation = 'SUBTRACT'
        tree.links.new(original, neutral.inputs[0])
        neutral.inputs[1].default_value = 1
        original = neutral.outputs[0]
        node.operation = 'MULTIPLY_ADD'
        node.inputs[2].default_value = 1
    tree.links.new(original, node.inputs[0])
    tree.links.new(factor, node.inputs[1])
    node.use_clamp = channel in {"AO", "Alpha", "Roughness", "Metallic"}
    return node.outputs[0]


def _normal_textures(output):
    if output is None or not output.is_linked:
        return set()
    pending = [output.links[0].from_node]
    visited = set()
    images = set()
    while pending:
        node = pending.pop()
        if node in visited:
            continue
        visited.add(node)
        if node.type == 'TEX_IMAGE':
            images.add(node)
        else:
            pending.extend(link.from_node for socket in node.inputs for link in socket.links)
    return images


def _add_controls(tree):
    coordinates = next((node for node in tree.nodes if node.type == 'TEX_COORD'), None)
    output = next((node for node in tree.nodes if node.type == 'GROUP_OUTPUT' and node.is_active_output), None)
    textures = [node for node in tree.nodes if node.type == 'TEX_IMAGE']
    if (coordinates is None or coordinates.type != 'TEX_COORD' or output is None or not textures
            or any(node.projection != 'FLAT' or not node.inputs["Vector"].is_linked
                   or node.inputs["Vector"].links[0].from_socket != coordinates.outputs["UV"] for node in textures)):
        raise ValueError("Imported image projection was edited. Restore the original UV connections first.")
    outputs = [socket for socket in output.inputs if socket.type != 'CUSTOM']
    if any(not socket.is_linked for socket in outputs):
        raise ValueError("An imported texture channel has no source.")
    originals = [(socket.name, socket.links[0].from_socket) for socket in outputs]
    coordinates.name = COORDINATES
    normals = _normal_textures(output.inputs.get("Normal"))
    _input(tree, SCALE, 1, .001, 1000)
    controls = tree.nodes.new('NodeGroupInput')
    controls.location = (-1040, -140)
    coordinates.location = (-1040, 160)
    for index, name in enumerate((UV_SCALE, PROJECTED_SCALE)):
        socket = _vector(tree, 'SCALE', coordinates.outputs["UV"], scale=controls.outputs[SCALE])
        socket.node.name = socket.node.label = name
        socket.node.location = (-750, 160 - 220 * index)
    for texture in textures:
        if texture in normals:
            texture[NORMAL_UV] = True
        tree.links.new(tree.nodes[UV_SCALE].outputs["Vector"], texture.inputs["Vector"])
    for index, (channel, original) in enumerate(originals):
        name = strength_name(channel)
        _input(tree, name, 1, 0, 4)
        result = _strength(tree, channel, original, controls.outputs[name])
        result.node.location = (500, -210 * index)
        tree.links.new(result, output.inputs[channel])
    output.location = (780, 160)
    tree[PROJECTION] = 'UV'


def enable_controls(source, layer):
    validate(source, layer)
    previous = source.node_tree
    if previous.get(PROJECTION):
        return
    tree = previous.copy()
    try:
        _add_controls(tree)
        source.node_tree = tree
        for socket in source.outputs:
            layer.id_data.links.new(socket, layer.inputs[socket.name])
    except Exception:
        if source.node_tree != previous:
            source.node_tree = previous
            for socket in source.outputs:
                layer.id_data.links.new(socket, layer.inputs[socket.name])
        bpy.data.node_groups.remove(tree)
        raise
    if not previous.users:
        bpy.data.node_groups.remove(previous)


def set_projection(source, layer, mode):
    validate(source, layer)
    tree = source.node_tree
    current = tree.get(PROJECTION)
    coordinates = tree.nodes.get(COORDINATES)
    uv_scale = tree.nodes.get(UV_SCALE)
    projected_scale = tree.nodes.get(PROJECTED_SCALE)
    coordinates_by_mode = {'UV': "UV", 'GENERATED': "Generated", 'BOX': "Object"}
    if (current not in coordinates_by_mode or mode not in coordinates_by_mode
            or tree.users != 1 or coordinates is None or coordinates.type != 'TEX_COORD'):
        raise ValueError("Imported projection controls are changed or shared.")
    for mapping, coordinate in ((uv_scale, "UV"), (projected_scale, coordinates_by_mode[current])):
        if (mapping is None or mapping.type != 'VECT_MATH' or mapping.operation != 'SCALE'
                or not mapping.inputs[0].is_linked
                or mapping.inputs[0].links[0].from_socket != coordinates.outputs[coordinate]):
            raise ValueError("Imported mapping connections were edited.")
    textures = [node for node in tree.nodes if node.type == 'TEX_IMAGE']
    for texture in textures:
        uses_uv = current == 'UV' or texture.get(NORMAL_UV)
        origin = uv_scale if uses_uv else projected_scale
        vector = texture.inputs["Vector"]
        expected = 'BOX' if current == 'BOX' and not uses_uv else 'FLAT'
        if not vector.is_linked or vector.links[0].from_node != origin or texture.projection != expected:
            raise ValueError("Imported image projection was edited.")
    if mode == current:
        return
    tree.links.new(coordinates.outputs[coordinates_by_mode[mode]], projected_scale.inputs[0])
    for texture in textures:
        uses_uv = mode == 'UV' or texture.get(NORMAL_UV)
        origin = uv_scale if uses_uv else projected_scale
        tree.links.new(origin.outputs["Vector"], texture.inputs["Vector"])
        texture.projection = 'BOX' if mode == 'BOX' and not uses_uv else 'FLAT'
        if texture.projection == 'BOX':
            texture.projection_blend = .15
    tree[PROJECTION] = mode


def _attach(tree, layer, owner):
    source = layer.id_data.nodes.new('ShaderNodeGroup')
    source.node_tree = tree
    source.label = "Imported PBR Maps"
    source.location = layer.location.x - 300, layer.location.y - 240
    source[OWNER] = owner
    for socket in source.outputs:
        layer.id_data.links.new(socket, layer.inputs[socket.name])
    return source


def add(layer, owner, maps):
    tree = bpy.data.node_groups.new("Maggioni Texture Studio PBR Maps", 'ShaderNodeTree')
    try:
        coordinates = tree.nodes.new('ShaderNodeTexCoord')
        coordinates.location = (-630, 160)
        output = tree.nodes.new('NodeGroupOutput')
        output.location = (540, 160)
        textures = {}
        for index, (channel, (image, operation)) in enumerate(maps.items()):
            color = channel in {"Base Color", "Normal", "Emission"}
            tree.interface.new_socket(channel, in_out='OUTPUT',
                                      socket_type='NodeSocketColor' if color else 'NodeSocketFloat')
            key = image, channel == "Normal"
            if key not in textures:
                texture = tree.nodes.new('ShaderNodeTexImage')
                texture.image = image
                texture.label = image.name
                texture.location = (-360, -300 * index)
                tree.links.new(coordinates.outputs["UV"], texture.inputs["Vector"])
                textures[key] = texture
            result = _output(tree, textures[key], channel, operation)
            if result.node != textures[key]:
                result.node.location = (220, -180 * index)
            tree.links.new(result, output.inputs[channel])
        _add_controls(tree)
        return _attach(tree, layer, owner)
    except Exception:
        if not tree.users:
            bpy.data.node_groups.remove(tree)
        raise


def set_base_color(layer, owner, image):
    source = attached(layer, owner)
    if source is None:
        return add(layer, owner, {"Base Color": (image, 'NONE')})

    validate(source, layer)
    previous = source.node_tree
    tree = previous.copy()
    channel = "Base Color"
    try:
        if not tree.get(PROJECTION):
            _add_controls(tree)
        output = next(node for node in tree.nodes if node.type == 'GROUP_OUTPUT' and node.is_active_output)
        projection = tree.get(PROJECTION)
        mapping = tree.nodes.get(UV_SCALE if projection == 'UV' else PROJECTED_SCALE)
        if mapping is None or mapping.type != 'VECT_MATH':
            raise ValueError("Imported image projection was edited.")

        texture = tree.nodes.new('ShaderNodeTexImage')
        texture.image = image
        texture.label = image.name
        texture.location = (-360, 460)
        if projection == 'BOX':
            texture.projection = 'BOX'
            texture.projection_blend = .15
        tree.links.new(mapping.outputs["Vector"], texture.inputs["Vector"])

        if channel in output.inputs:
            links = output.inputs[channel].links
            factor = links[0].from_node if links else None
            if factor is None or factor.type != 'VECT_MATH' or factor.operation != 'SCALE':
                raise ValueError("Imported Base Color wiring was edited.")
            prior_links = factor.inputs[0].links
            prior_texture = prior_links[0].from_node if prior_links else None
            if prior_texture is None or prior_texture.type != 'TEX_IMAGE':
                raise ValueError("Imported Base Color wiring was edited.")
            tree.links.new(texture.outputs["Color"], factor.inputs[0])
            if not any(socket.is_linked for socket in prior_texture.outputs):
                tree.nodes.remove(prior_texture)
        else:
            tree.interface.new_socket(channel, in_out='OUTPUT', socket_type='NodeSocketColor')
            name = strength_name(channel)
            _input(tree, name, 1, 0, 4)
            controls = next(node for node in tree.nodes if node.type == 'GROUP_INPUT')
            result = _strength(tree, channel, texture.outputs["Color"], controls.outputs[name])
            result.node.location = (500, 460)
            tree.links.new(result, output.inputs[channel])

        source.node_tree = tree
        for socket in source.outputs:
            layer.id_data.links.new(socket, layer.inputs[socket.name])
    except Exception:
        if source.node_tree != previous:
            source.node_tree = previous
            for socket in source.outputs:
                layer.id_data.links.new(socket, layer.inputs[socket.name])
        bpy.data.node_groups.remove(tree)
        raise
    if not previous.users:
        bpy.data.node_groups.remove(previous)
    return source


def clone(source, layer, owner):
    copy = _attach(source.node_tree.copy(), layer, owner)
    for socket in source.inputs:
        copy.inputs[socket.name].default_value = socket.default_value
    return copy


def remove(source):
    tree = source.node_tree
    source.id_data.nodes.remove(source)
    if not tree.users:
        bpy.data.node_groups.remove(tree)
