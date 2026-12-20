# SPDX-License-Identifier: GPL-3.0-or-later
"""Build native object-space triplanar sampling groups."""

import json

import bpy


WEIGHTS = "Triplanar Weights"
WEIGHT_NODES = (WEIGHTS, "Triplanar Object Normal", "Triplanar Surface")
SAMPLERS = ("Sample X", "Sample Y", "Sample Z")
MARKER = "texture_studio_triplanar"
WIRING = "texture_studio_projection_wiring"
SKIN_PATTERN = "texture_studio_skin_pattern"
SETTINGS = (
    "noise_dimensions", "noise_type", "normalize", "voronoi_dimensions", "feature", "distance",
    "wave_type", "bands_direction", "rings_direction", "wave_profile", "gradient_type",
    "turbulence_depth", "offset", "offset_frequency", "squash", "squash_frequency",
)


def _node(tree, kind, name, x, y=0):
    node = tree.nodes.new(kind)
    node.name = node.label = name
    node.location = (x, y)
    return node


def _socket(tree, name, direction, kind='NodeSocketVector'):
    return tree.interface.new_socket(name, in_out=direction, socket_type=kind)


def is_projected(node):
    return node.type == 'GROUP' and node.node_tree is not None and bool(node.node_tree.get(MARKER))


def native(node):
    if is_projected(node):
        return node.node_tree.nodes[SAMPLERS[0]].node_tree.nodes["Texture"]
    return node


def _wiring(tree):
    nodes = sorted((node.name, node.bl_idname) for node in tree.nodes)
    links = sorted((link.from_node.name, link.from_socket.identifier,
                    link.to_node.name, link.to_socket.identifier) for link in tree.links)
    return json.dumps((nodes, links))


def intact(node):
    evaluator = node.node_tree
    sampler = evaluator.nodes[SAMPLERS[0]].node_tree
    return (all(evaluator.nodes[name].node_tree == sampler for name in SAMPLERS)
            and evaluator.get(WIRING) == _wiring(evaluator)
            and sampler.get(WIRING) == _wiring(sampler))


def copy_settings(source, target):
    if source.type == 'GROUP':
        target.node_tree = source.node_tree
    for name in SETTINGS:
        if hasattr(source, name):
            setattr(target, name, getattr(source, name))
    for original, copy in zip(source.inputs, target.inputs, strict=True):
        if hasattr(original, "default_value"):
            copy.default_value = original.default_value


def new_weights(tree):
    result = _node(tree, 'ShaderNodeVectorMath', WEIGHTS, -610, -960)
    result.operation = 'ABSOLUTE'
    normal = _node(tree, 'ShaderNodeVectorTransform', "Triplanar Object Normal", -830, -960)
    normal.vector_type = 'NORMAL'
    normal.convert_from = 'WORLD'
    normal.convert_to = 'OBJECT'
    geometry = _node(tree, 'ShaderNodeNewGeometry', "Triplanar Surface", -1060, -960)
    tree.links.new(geometry.outputs["True Normal"], normal.inputs["Vector"])
    tree.links.new(normal.outputs["Vector"], result.inputs[0])
    return result


def _evaluate(tree, sampler):
    _socket(tree, "Vector", 'INPUT')
    _socket(tree, "Weights", 'INPUT')
    _socket(tree, "Value", 'OUTPUT', 'NodeSocketFloat')
    source = _node(tree, 'NodeGroupInput', "Input", -720)
    coords = _node(tree, 'ShaderNodeSeparateXYZ', "Coordinates", -520)
    weights = _node(tree, 'ShaderNodeSeparateXYZ', "Weights", -500, -215)
    output = _node(tree, 'NodeGroupOutput', "Output", 580)
    link = tree.links.new
    link(source.outputs["Vector"], coords.inputs[0])
    link(source.outputs["Weights"], weights.inputs[0])
    total = _node(tree, 'ShaderNodeVectorMath', "Sum of Weights", -470, -420)
    total.operation = 'DOT_PRODUCT'
    total.inputs[1].default_value = (1, 1, 1)
    link(source.outputs["Weights"], total.inputs[0])
    weighted = []
    for index, (axis, name, pair) in enumerate(zip("XYZ", SAMPLERS, ("YZ", "XZ", "XY"), strict=True)):
        y = -220 * index
        plane = _node(tree, 'ShaderNodeCombineXYZ', f"Plane {pair}", -285, y)
        for component, channel in enumerate(pair):
            link(coords.outputs[channel], plane.inputs[component])
        sample = _node(tree, 'ShaderNodeGroup', name, -85, y)
        sample.node_tree = sampler
        link(plane.outputs[0], sample.inputs["Vector"])
        product = _node(tree, 'ShaderNodeMath', f"Weighted {axis}", 110, y)
        product.operation = 'MULTIPLY'
        link(sample.outputs["Value"], product.inputs[0])
        link(weights.outputs[axis], product.inputs[1])
        weighted.append(product.outputs[0])
    summed = weighted[0]
    for index, value in enumerate(weighted[1:], start=1):
        addition = _node(tree, 'ShaderNodeMath', f"Add {index}", 235 + 115 * index, -155 * index)
        addition.operation = 'ADD'
        link(summed, addition.inputs[0])
        link(value, addition.inputs[1])
        summed = addition.outputs[0]
    normalized = _node(tree, 'ShaderNodeMath', "Normalize Weights", 490, -155)
    normalized.operation = 'DIVIDE'
    link(summed, normalized.inputs[0])
    link(total.outputs["Value"], normalized.inputs[1])
    link(normalized.outputs[0], output.inputs["Value"])


def create(tree, texture, output_name):
    sampler = bpy.data.node_groups.new("Maggioni Texture Studio Pattern Sample", 'ShaderNodeTree')
    evaluator = bpy.data.node_groups.new("Maggioni Texture Studio Triplanar Pattern", 'ShaderNodeTree')
    projected = None
    try:
        _socket(sampler, "Vector", 'INPUT')
        _socket(sampler, "Value", 'OUTPUT', 'NodeSocketFloat')
        source = _node(sampler, 'NodeGroupInput', "Input", -240)
        node = _node(sampler, texture.bl_idname, "Texture", -20)
        output = _node(sampler, 'NodeGroupOutput', "Output", 250)
        copy_settings(texture, node)
        sampler.links.new(source.outputs["Vector"], node.inputs["Vector"])
        sampler.links.new(node.outputs[output_name], output.inputs["Value"])
        _evaluate(evaluator, sampler)
        sampler[WIRING] = _wiring(sampler)
        evaluator[WIRING] = _wiring(evaluator)
        evaluator[MARKER] = True
        projected = _node(tree, 'ShaderNodeGroup', texture.label, *texture.location)
        projected.node_tree = evaluator
        projected["pattern"] = texture["pattern"]
    except Exception:
        if projected is not None:
            tree.nodes.remove(projected)
        bpy.data.node_groups.remove(evaluator)
        bpy.data.node_groups.remove(sampler)
        raise
    return projected


def duplicate(node):
    evaluator = node.node_tree.copy()
    sampler = evaluator.nodes[SAMPLERS[0]].node_tree.copy()
    duplicate_skin(sampler.nodes["Texture"])
    for name in SAMPLERS:
        evaluator.nodes[name].node_tree = sampler
    node.node_tree = evaluator


def duplicate_skin(node):
    if node.type == 'GROUP' and node.node_tree.get(SKIN_PATTERN):
        node.node_tree = node.node_tree.copy()


def discard(group):
    if group is None or group.users:
        return
    if group.get(SKIN_PATTERN):
        bpy.data.node_groups.remove(group)
    elif group.get(MARKER):
        samplers = {node.node_tree for node in group.nodes if node.type == 'GROUP'}
        bpy.data.node_groups.remove(group)
        for sampler in samplers:
            if sampler is not None and not sampler.users:
                texture = sampler.nodes.get("Texture")
                nested = texture.node_tree if texture and texture.type == 'GROUP' else None
                bpy.data.node_groups.remove(sampler)
                discard(nested)
