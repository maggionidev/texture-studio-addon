# SPDX-License-Identifier: GPL-3.0-or-later

import bpy


SOURCES = (
    ('WEAR', "Edge Wear", "Find exposed edges with inward ambient occlusion"),
    ('CAVITY', "Cavities", "Find recesses and contacts with ambient occlusion"),
    ('HEIGHT', "Height", "Select the upper part of the object by its local bounding box"),
    ('DUST', "Dust", "Scatter dust on upward-facing surfaces"),
    ('DIRT', "Dirt", "Make mottled deposits, biased toward the bottom"),
    ('RUST', "Rust", "Make irregular corrosion patches"),
    ('SCRATCHES', "Scratches", "Make short directional marks in local coordinates"),
)
KINDS = frozenset(kind for kind, _, _ in SOURCES)
CONTROL_DESCRIPTIONS = {
    "Coverage": "Control how much of the surface the effect reveals",
    "Distance": "Set how far the ambient occlusion effect searches around the surface",
    "Scale": "Change the size of the generated marks or texture detail",
}
DISTANCE = {'WEAR', 'CAVITY'}
TEXTURE = {'DUST', 'DIRT', 'RUST', 'SCRATCHES'}


def _socket(tree, name, default, minimum, maximum):
    socket = tree.interface.new_socket(
        name, in_out='INPUT', socket_type='NodeSocketFloat', description=CONTROL_DESCRIPTIONS[name],
    )
    socket.default_value = default
    socket.min_value = minimum
    socket.max_value = maximum


def build(kind):
    label = next(label for identifier, label, _ in SOURCES if identifier == kind)
    tree = bpy.data.node_groups.new(f"Maggioni Texture Studio {label}", 'ShaderNodeTree')
    try:
        _build(tree, kind)
    except Exception:
        bpy.data.node_groups.remove(tree)
        raise
    return tree


def _build(tree, kind):
    nodes = tree.nodes
    link = tree.links.new

    def assign(value, socket):
        if isinstance(value, bpy.types.NodeSocket):
            link(value, socket)
        else:
            socket.default_value = value

    def math(operation, a, b):
        node = nodes.new('ShaderNodeMath')
        node.operation = operation
        assign(a, node.inputs[0])
        assign(b, node.inputs[1])
        return node.outputs[0]

    _socket(tree, "Coverage", .35, 0, 1)
    if kind in DISTANCE:
        _socket(tree, "Distance", .2, .001, 100)
    if kind in TEXTURE:
        scale = {'DUST': 45, 'DIRT': 8, 'RUST': 14, 'SCRATCHES': 18}[kind]
        _socket(tree, "Scale", scale, .1, 500)
    tree.interface.new_socket("Mask", in_out='OUTPUT', socket_type='NodeSocketFloat')
    controls = nodes.new('NodeGroupInput').outputs

    if kind in DISTANCE:
        ao = nodes.new('ShaderNodeAmbientOcclusion')
        ao.inside = kind == 'WEAR'
        ao.samples = 8
        link(controls["Distance"], ao.inputs["Distance"])
        signal = math('SUBTRACT', 1, ao.outputs["AO"])
    else:
        coordinates = nodes.new('ShaderNodeTexCoord')
        position = coordinates.outputs["Generated"]
        axes = nodes.new('ShaderNodeSeparateXYZ')
        link(position, axes.inputs[0])
        z = axes.outputs["Z"]
        if kind == 'HEIGHT':
            signal = z
        else:
            if kind == 'SCRATCHES':
                stretch = nodes.new('ShaderNodeVectorMath')
                stretch.operation = 'MULTIPLY'
                link(position, stretch.inputs[0])
                stretch.inputs[1].default_value = (.3, 6, 6)
                position = stretch.outputs[0]
            noise = nodes.new('ShaderNodeTexNoise')
            link(position, noise.inputs["Vector"])
            link(controls["Scale"], noise.inputs["Scale"])
            noise.inputs["Detail"].default_value = 3 if kind == 'RUST' else 2
            noise.inputs["Roughness"].default_value = .72 if kind == 'RUST' else .5
            signal = noise.outputs["Fac"]
            if kind == 'DUST':
                normal_z = nodes.new('ShaderNodeSeparateXYZ')
                link(coordinates.outputs["Normal"], normal_z.inputs[0])
                facing = math('MAXIMUM', normal_z.outputs["Z"], 0)
                signal = math('MULTIPLY', signal, facing)
            elif kind == 'DIRT':
                low_areas = math('SUBTRACT', 1, math('MULTIPLY', z, .55))
                signal = math('MULTIPLY', signal, low_areas)
            elif kind == 'SCRATCHES':
                signal = math('POWER', signal, 3)

    # Coverage shifts the selection boundary while preserving a soft transition.
    minimum = math('SUBTRACT', 1, controls["Coverage"])
    if kind in TEXTURE:
        base = {'DUST': .58, 'DIRT': .47, 'RUST': .59, 'SCRATCHES': .29}[kind]
        minimum = math('ADD', math('MULTIPLY', minimum, .5), base - .325)
    elif kind in DISTANCE:
        minimum = math('MULTIPLY', minimum, .25)
    ramp = nodes.new('ShaderNodeMapRange')
    ramp.interpolation_type = 'SMOOTHSTEP'
    link(signal, ramp.inputs["Value"])
    link(minimum, ramp.inputs["From Min"])
    link(math('ADD', minimum, .12), ramp.inputs["From Max"])
    output = nodes.new('NodeGroupOutput')
    link(ramp.outputs["Result"], output.inputs["Mask"])
