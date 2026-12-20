# SPDX-License-Identifier: GPL-3.0-or-later

"""Object-space decal projection using only native shader nodes."""

from . import blends


KEY = "texture_studio_decal"
MIN_FACING = 2 ** -0.5
IMAGE_NODE = "Decal Image"
ASPECT_NODE = "Decal Aspect"
SETTINGS = ("Decal Position", "Decal Rotation", "Decal Size", "Decal Depth")


def is_decal(layer):
    return bool(layer and layer.node_tree and layer.node_tree.get(KEY))


def legacy_facing_gate(layer):
    if not is_decal(layer):
        return None
    matches = [
        node for node in layer.node_tree.nodes
        if node.type == 'MATH' and node.operation == 'GREATER_THAN'
        and node.inputs[0].is_linked and not node.inputs[1].is_linked
        and abs(node.inputs[1].default_value - .001) < 1e-7
        and node.inputs[0].links[0].from_node.type == 'VECT_MATH'
        and node.inputs[0].links[0].from_node.operation == 'DOT_PRODUCT'
    ]
    return matches[0] if len(matches) == 1 else None


def image_node(layer):
    node = layer.node_tree.nodes.get(IMAGE_NODE) if is_decal(layer) else None
    return node if node and node.type == 'TEX_IMAGE' else None


def image_aspect(image):
    width, height = image.size
    longest = max(width, height)
    return (longest / width, longest / height, 0)


def make_template(template, image, *, tint=False):
    tree = template.copy()
    tree.name = "Maggioni Texture Studio Decal"
    del tree[blends.DEFAULT_TEMPLATE]
    tree[KEY] = True
    nodes, link = tree.nodes, tree.links.new
    source = next(node for node in nodes if node.type == 'GROUP_INPUT')
    visibility = next(node for node in nodes if node.type == 'MATH'
                      and node.inputs[0].is_linked
                      and node.inputs[0].links[0].from_socket.name == "Visible")

    for name, kind, default, minimum, description in zip(
        SETTINGS, ('Vector', 'Vector', 'Float', 'Float'),
        ((0, 0, 0), (1.57079632679, 0, 0), 1.5, 1.1),
        (None, None, 0.001, 0.001),
        ("Move the decal projection origin in object space",
         "Tilt the decal projection around the object axes",
         "Change the size of the decal on the mesh",
         "Set how far the image projects in front of and behind its origin"),
        strict=True,
    ):
        socket = tree.interface.new_socket(
            name, in_out='INPUT', socket_type=f'NodeSocket{kind}', description=description,
        )
        if name == "Decal Rotation":
            socket.subtype = 'EULER'
        if minimum is not None:
            socket.min_value = minimum
        socket.default_value = default

    def vector(operation, origin, value):
        node = nodes.new('ShaderNodeVectorMath')
        node.operation = operation
        link(origin, node.inputs[0])
        target = node.inputs["Scale"] if operation == 'SCALE' else node.inputs[1]
        if isinstance(value, tuple):
            target.default_value = value
        else:
            link(value, target)
        return node.outputs["Value" if operation == 'DOT_PRODUCT' else "Vector"]

    def scalar(operation, origin, value):
        node = nodes.new('ShaderNodeMath')
        node.operation = operation
        if isinstance(origin, (int, float)):
            node.inputs[0].default_value = origin
        else:
            link(origin, node.inputs[0])
        if isinstance(value, (int, float)):
            node.inputs[1].default_value = value
        else:
            link(value, node.inputs[1])
        return node.outputs[0]

    def rotate(origin):
        node = nodes.new('ShaderNodeVectorRotate')
        node.rotation_type = 'EULER_XYZ'
        node.invert = True
        link(origin, node.inputs["Vector"])
        link(source.outputs["Decal Rotation"], node.inputs["Rotation"])
        return node.outputs[0]

    coordinates = nodes.new('ShaderNodeTexCoord')
    offset = vector('SUBTRACT', coordinates.outputs["Object"], source.outputs["Decal Position"])
    local = rotate(offset)
    depth = vector('DOT_PRODUCT', local, (0, 0, 1))
    in_depth = scalar('LESS_THAN', scalar('ABSOLUTE', depth, 0), source.outputs["Decal Depth"])

    geometry = nodes.new('ShaderNodeNewGeometry')
    normal = nodes.new('ShaderNodeVectorTransform')
    normal.vector_type = 'NORMAL'
    normal.convert_from = 'WORLD'
    normal.convert_to = 'OBJECT'
    link(geometry.outputs["True Normal"], normal.inputs["Vector"])
    facing = vector('DOT_PRODUCT', rotate(normal.outputs[0]), (0, 0, 1))
    # A projection inside a 45-degree cone cannot cover two perpendicular faces at once.
    facing_front = scalar('GREATER_THAN', facing, MIN_FACING)
    front_face = scalar('LESS_THAN', geometry.outputs["Backfacing"], 0.5)
    coverage = scalar('MULTIPLY', in_depth, scalar('MULTIPLY', facing_front, front_face))

    scale = scalar('DIVIDE', 1, source.outputs["Decal Size"])
    uv = vector('SCALE', local, scale)
    uv = vector('MULTIPLY', uv, image_aspect(image))
    uv.node.name = ASPECT_NODE
    uv = vector('ADD', uv, (0.5, 0.5, 0))
    texture = nodes.new('ShaderNodeTexImage')
    texture.name = IMAGE_NODE
    texture.extension = 'CLIP'
    texture.image = image
    link(uv, texture.inputs["Vector"])
    alpha = scalar('MULTIPLY', texture.outputs["Alpha"], coverage)
    opacity = scalar('MULTIPLY', alpha, source.outputs["Opacity"])
    link(opacity, visibility.inputs[1])
    # Keep the standard layer mixer, including masks, visibility and blend modes.
    if not tint:
        for target in tuple(edge.to_socket for edge in source.outputs["Base Color"].links):
            link(texture.outputs["Color"], target)
    luminance = nodes.new('ShaderNodeRGBToBW')
    link(texture.outputs["Color"], luminance.inputs["Color"])
    height_input = source.outputs["Height"]
    height_targets = tuple(edge.to_socket for edge in height_input.links)
    height = scalar('MULTIPLY', luminance.outputs["Val"], height_input)
    height.node[blends.SCALAR_SOURCE] = "Height"
    for target in height_targets:
        link(height, target)
    return tree
