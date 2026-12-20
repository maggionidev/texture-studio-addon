# SPDX-License-Identifier: GPL-3.0-or-later
"""A surface-sampled ribbon in the native material graph."""

import json
import math

import bpy
from mathutils import Vector

from . import blends, decals, triplanar

KEY = "texture_studio_path"
POINTS = "texture_studio_path_points"
CHAINS = "texture_studio_path_chains"
RIBBON = "Path Ribbon"
SEGMENT_COUNT = "texture_studio_path_segments"
WIRING = "texture_studio_path_wiring"
SOLID_COVERAGE = "texture_studio_path_solid_coverage"
CACHE_SOURCE = "Path Cache Source"
CACHE_IMAGE = "Path Cache Image"
MAX_POINTS = 48
SETTINGS = (
    ("Width", 0.02, 0.0001, 100000, "Set the full width of the stroke in object space"),
    ("Texture Scale", 1.0, 0.01, 100, "Resize the texture across and along the stroke"),
    ("Repeat", 1.0, 0.01, 100, "Set the number of repeats along the stroke at unit texture scale"),
    ("Texture Angle", 0.0, -math.tau, math.tau, "Rotate the texture around the stroke UV origin"),
)
EMPTY_SCORE = 1e10


def is_path(layer):
    return bool(layer and layer.node_tree and layer.node_tree.get(KEY))


def image_node(layer):
    return layer.node_tree.nodes.get(decals.IMAGE_NODE) if is_path(layer) else None


def points(layer):
    data = json.loads(layer.node_tree.get(POINTS, "[]"))
    if (not isinstance(data, list) or len(data) > MAX_POINTS
            or any(not isinstance(point, list) or len(point) != 7 or type(point[6]) is not bool
                   or any(type(value) not in (float, int) or not math.isfinite(value) for value in point[:6])
                   for point in data)):
        raise ValueError("The saved path control points are invalid.")
    return data


def chains(layer, points_data):
    if CHAINS not in layer.node_tree:
        return [list(range(len(points_data)))]
    data = json.loads(layer.node_tree[CHAINS])
    if (not isinstance(data, list) or not 1 <= len(data) <= MAX_POINTS
            or any(not isinstance(chain, list) or not 1 <= len(chain) <= MAX_POINTS
                   or any(type(index) is not int or not 0 <= index < len(points_data) for index in chain)
                   or len(set(chain)) != len(chain) for chain in data)
            or sum(map(len, data)) > MAX_POINTS * 2
            or {index for chain in data for index in chain} != set(range(len(points_data)))):
        raise ValueError("The saved path branches are invalid.")
    return data


def _interface(tree, name, kind='Float', *, output=False):
    return tree.interface.new_socket(
        name, in_out='OUTPUT' if output else 'INPUT', socket_type=f'NodeSocket{kind}',
    )


def _input(tree, target, value):
    if isinstance(value, bpy.types.NodeSocket):
        tree.links.new(value, target)
    else:
        target.default_value = value


def _math(tree, operation, a, b=0.0):
    node = tree.nodes.new('ShaderNodeMath')
    node.operation = operation
    _input(tree, node.inputs[0], a)
    _input(tree, node.inputs[1], b)
    return node.outputs[0]


def _vector(tree, operation, a, b=None):
    node = tree.nodes.new('ShaderNodeVectorMath')
    node.operation = operation
    _input(tree, node.inputs[0], a)
    if b is not None:
        _input(tree, node.inputs["Scale"] if operation == 'SCALE' else node.inputs[1], b)
    return node.outputs["Value" if operation in {'DOT_PRODUCT', 'LENGTH'} else "Vector"]


def _segment_tree(*, textured):
    tree = bpy.data.node_groups.new("Maggioni Texture Studio Path Segment", 'ShaderNodeTree')
    for name in ("Position", "Surface Normal", "Start", "Tangent", "Normal", "Side"):
        _interface(tree, name, 'Vector')
    for name in ("Width", "Length", "U Start", "U Rate"):
        _interface(tree, name)
    if textured:
        _interface(tree, "UV", 'Vector', output=True)
        _interface(tree, "Score", output=True)
    else:
        _interface(tree, "Coverage", output=True)
    source = tree.nodes.new('NodeGroupInput').outputs
    output = tree.nodes.new('NodeGroupOutput').inputs

    relative = _vector(tree, 'SUBTRACT', source["Position"], source["Start"])
    along = _vector(tree, 'DOT_PRODUCT', relative, source["Tangent"])
    along = _math(tree, 'MINIMUM', _math(tree, 'MAXIMUM', along), source["Length"])
    nearest = _vector(tree, 'SCALE', source["Tangent"], along)
    delta = _vector(tree, 'SUBTRACT', relative, nearest)
    distance = _vector(tree, 'LENGTH', delta)
    facing = _vector(tree, 'DOT_PRODUCT', source["Surface Normal"], source["Normal"])
    depth = _math(tree, 'ABSOLUTE', _vector(tree, 'DOT_PRODUCT', delta, source["Normal"]))
    half_width = _math(tree, 'MULTIPLY', source["Width"], 0.5)
    inside = _math(tree, 'LESS_THAN', distance, half_width)
    same_side = _math(tree, 'GREATER_THAN', facing, 0.25)
    near_surface = _math(tree, 'LESS_THAN', depth, _math(tree, 'MULTIPLY', half_width, 0.65))
    valid = _math(tree, 'MULTIPLY', inside, _math(tree, 'MULTIPLY', same_side, near_surface))
    if not textured:
        _input(tree, output["Coverage"], valid)
        return tree
    penalty = _math(tree, 'MULTIPLY', _math(tree, 'SUBTRACT', 1.0, valid), EMPTY_SCORE)
    lateral = _vector(tree, 'DOT_PRODUCT', delta, source["Side"])
    uv = tree.nodes.new('ShaderNodeCombineXYZ')
    _input(tree, uv.inputs["X"], _math(tree, 'ADD', source["U Start"],
                                      _math(tree, 'MULTIPLY', along, source["U Rate"])))
    _input(tree, uv.inputs["Y"], _math(tree, 'ADD', 0.5,
                                      _math(tree, 'DIVIDE', lateral, source["Width"])))
    _input(tree, output["UV"], uv.outputs[0])
    _input(tree, output["Score"], _math(tree, 'ADD', distance, penalty))
    return tree


def _segment_nodes(tree):
    return (tree.nodes[f"Segment {i}"] for i in range(tree[SEGMENT_COUNT]))


def _ribbon_tree(count, *, textured):
    tree = bpy.data.node_groups.new("Maggioni Texture Studio Path Ribbon", 'ShaderNodeTree')
    tree[SEGMENT_COUNT] = count
    if not textured:
        tree[SOLID_COVERAGE] = True
    _interface(tree, "Width")
    _interface(tree, "UV", 'Vector', output=True)
    _interface(tree, "Coverage", output=True)
    output = tree.nodes.new('NodeGroupOutput').inputs
    if not count:
        tree[WIRING] = triplanar._wiring(tree)
        return tree

    width = tree.nodes.new('NodeGroupInput').outputs["Width"]
    position = tree.nodes.new('ShaderNodeTexCoord').outputs["Object"]
    geometry = tree.nodes.new('ShaderNodeNewGeometry')
    normal = tree.nodes.new('ShaderNodeVectorTransform')
    normal.vector_type = 'NORMAL'
    normal.convert_from = 'WORLD'
    normal.convert_to = 'OBJECT'
    _input(tree, normal.inputs["Vector"], geometry.outputs["True Normal"])
    segment_tree = _segment_tree(textured=textured)
    coverage = []
    uv, score = (0, 0, 0), EMPTY_SCORE
    for index in range(count):
        node = tree.nodes.new('ShaderNodeGroup')
        node.name = f"Segment {index}"
        node.node_tree = segment_tree
        node.location = (0, -index * 220)
        for name, value in (("Position", position), ("Surface Normal", normal.outputs[0]), ("Width", width)):
            _input(tree, node.inputs[name], value)
        if not textured:
            coverage.append(node.outputs["Coverage"])
            continue
        take = _math(tree, 'LESS_THAN', node.outputs["Score"], score)
        mix = tree.nodes.new('ShaderNodeMix')
        mix.data_type = 'VECTOR'
        sockets = {socket.name: socket for socket in mix.inputs if socket.enabled}
        for name, value in (("Factor", take), ("A", uv), ("B", node.outputs["UV"])):
            _input(tree, sockets[name], value)
        uv = next(socket for socket in mix.outputs if socket.enabled)
        score = _math(tree, 'MINIMUM', score, node.outputs["Score"])
        take.node.location = (220, -index * 220)
        mix.location = (430, -index * 220)
        score.node.location = (220, -index * 220 - 100)
    front = _math(tree, 'SUBTRACT', 1.0, geometry.outputs["Backfacing"])
    if textured:
        mask = _math(tree, 'LESS_THAN', score, EMPTY_SCORE)
        _input(tree, output["UV"], uv)
    else:
        while len(coverage) > 1:
            coverage = [_math(tree, 'MAXIMUM', left, right)
                        for left, right in zip(coverage[::2], coverage[1::2])] + (
                            coverage[-1:] if len(coverage) % 2 else [])
        mask = coverage[0]
    _input(tree, output["Coverage"], _math(tree, 'MULTIPLY', front, mask))
    tree[WIRING] = triplanar._wiring(tree)
    segment_tree[WIRING] = triplanar._wiring(segment_tree)
    return tree


def make_template(template, image=None):
    tree = template.copy()
    tree.name = "Maggioni Texture Studio Path"
    del tree[blends.DEFAULT_TEMPLATE]
    tree[KEY] = True
    for name, default, minimum, maximum, description in SETTINGS if image else SETTINGS[:1]:
        socket = _interface(tree, name)
        socket.default_value, socket.min_value, socket.max_value = default, minimum, maximum
        socket.description = description
        if name == "Texture Angle":
            socket.subtype = 'ANGLE'

    source = next(node for node in tree.nodes if node.type == 'GROUP_INPUT').outputs
    visibility = next(node for node in tree.nodes if node.type == 'MATH'
                      and node.inputs[0].is_linked
                      and node.inputs[0].links[0].from_socket.name == "Visible")
    ribbon = tree.nodes.new('ShaderNodeGroup')
    ribbon.name = RIBBON
    ribbon.node_tree = _ribbon_tree(0, textured=image is not None)
    _input(tree, ribbon.inputs["Width"], source["Width"])
    if image is None:
        opacity = _math(tree, 'MULTIPLY', ribbon.outputs["Coverage"], source["Opacity"])
        _input(tree, visibility.inputs[1], opacity)
        return tree

    repeated = tree.nodes.new('ShaderNodeCombineXYZ')
    _input(tree, repeated.inputs["X"], source["Repeat"])
    repeated.inputs["Y"].default_value = 1
    scaled = _vector(tree, 'MULTIPLY', ribbon.outputs["UV"], repeated.outputs[0])
    centered = _vector(tree, 'SUBTRACT', scaled, (0, 0.5, 0))
    scaled = _vector(tree, 'SCALE', centered, _math(tree, 'DIVIDE', 1.0, source["Texture Scale"]))
    rotate = tree.nodes.new('ShaderNodeVectorRotate')
    rotate.rotation_type = 'Z_AXIS'
    _input(tree, rotate.inputs["Vector"], scaled)
    _input(tree, rotate.inputs["Angle"], source["Texture Angle"])
    uv = _vector(tree, 'ADD', rotate.outputs[0], (0, 0.5, 0))
    texture = tree.nodes.new('ShaderNodeTexImage')
    texture.name = decals.IMAGE_NODE
    texture.extension = 'REPEAT'
    texture.image = image
    _input(tree, texture.inputs["Vector"], uv)
    alpha = _math(tree, 'MULTIPLY', texture.outputs["Alpha"], ribbon.outputs["Coverage"])
    _input(tree, visibility.inputs[1], _math(tree, 'MULTIPLY', alpha, source["Opacity"]))
    for edge in tuple(source["Base Color"].links):
        _input(tree, edge.to_socket, texture.outputs["Color"])
    luminance = tree.nodes.new('ShaderNodeRGBToBW')
    _input(tree, luminance.inputs["Color"], texture.outputs["Color"])
    targets = tuple(edge.to_socket for edge in source["Height"].links)
    height = _math(tree, 'MULTIPLY', luminance.outputs[0], source["Height"])
    height.node[blends.SCALAR_SOURCE] = "Height"
    for target in targets:
        _input(tree, target, height)
    return tree


def _curve(a, b, c, d, t):
    return 0.5 * ((2 * b) + (-a + c) * t
                  + (2 * a - 5 * b + 4 * c - d) * t ** 2
                  + (-a + 3 * b - 3 * c + d) * t ** 3)


def sample(points_data, surface, *, subdivisions=None):
    if len(points_data) < 2:
        return []
    coordinates, normals = [], []
    for point in points_data:
        location, normal, _, _ = surface.find_nearest(Vector(point[:3]))
        coordinates.append(location if location is not None else Vector(point[:3]))
        normals.append(normal if normal is not None else Vector(point[3:6]))
    if subdivisions is None:
        subdivisions = min(16, 128 // (len(coordinates) - 1))
    samples = [(coordinates[0], normals[0])]
    for index, (start, end) in enumerate(zip(coordinates, coordinates[1:])):
        for step in range(1, subdivisions + 1):
            t = step / subdivisions
            if step == subdivisions:
                samples.append((end, normals[index + 1]))
                continue
            seed = start.lerp(end, t)
            if points_data[index][6]:
                if len(coordinates) == 2:
                    side = (normals[0] + normals[1]).cross(end - start).normalized()
                    seed += side * ((end - start).length * 0.8 * t * (1 - t))
                else:
                    seed = _curve(coordinates[max(index - 1, 0)], start, end,
                                  coordinates[min(index + 2, len(coordinates) - 1)], t)
            location, normal, _, _ = surface.find_nearest(seed)
            if location is not None:
                samples.append((location, normal))
    return samples


def sample_chains(points_data, chains_data, surface):
    branch_edges = sum(len(chain) - 1 for chain in chains_data[1:])
    branch_subdivisions = min(16, 128 // max(1, branch_edges))
    return [sample([points_data[index] for index in chain], surface,
                   subdivisions=branch_subdivisions if order else None)
            for order, chain in enumerate(chains_data)]


def segments(samples):
    result = []
    for (start, normal_a), (end, normal_b) in zip(samples, samples[1:]):
        length = (end - start).length
        if length <= 1e-7:
            continue
        tangent = (end - start) / length
        normal = (normal_a + normal_b).normalized()
        side = normal.cross(tangent).normalized()
        if not side.length_squared:
            continue
        if result:
            previous_start, previous_tangent, previous_normal, previous_side, previous_length = result[-1]
            if ((previous_tangent - tangent).length_squared < 1e-10
                    and (previous_normal - normal).length_squared < 1e-10
                    and (previous_start + previous_tangent * previous_length - start).length_squared < 1e-12):
                result[-1] = (previous_start, previous_tangent, previous_normal,
                              previous_side, previous_length + length)
                continue
        result.append((start, tangent, normal, side, length))
    return result


def preview_triangles(samples, surface, width):
    sides = []
    for index, (point, normal) in enumerate(samples):
        before = samples[max(index - 1, 0)][0]
        after = samples[min(index + 1, len(samples) - 1)][0]
        side = normal.cross(after - before).normalized() * (width * 0.5)
        pair = []
        for edge in (point + side, point - side):
            hit, facing, _, _ = surface.find_nearest(edge, width * 0.6)
            if hit is not None and normal.dot(facing) > 0.25:
                edge = hit
                offset = facing
            else:
                offset = normal
            pair.append(edge + offset * (width * 0.012))
        sides.append(pair)
    return [vertex for (left, right), (next_left, next_right) in zip(sides, sides[1:])
            for vertex in (left, right, next_left, next_left, right, next_right)]


def cache_source(ribbon):
    source = ribbon.nodes.get(CACHE_SOURCE)
    return source.node_tree if source and source.type == 'GROUP' else None


def _discard_ribbon(tree):
    if tree.users:
        return
    source = cache_source(tree)
    if source is not None:
        texture = tree.nodes.get(CACHE_IMAGE)
        image = texture.image if texture and texture.type == 'TEX_IMAGE' else None
        bpy.data.node_groups.remove(tree)
        if image and not image.users:
            bpy.data.images.remove(image)
        _discard_ribbon(source)
        return
    subgroups = {node.node_tree for node in _segment_nodes(tree)}
    bpy.data.node_groups.remove(tree)
    for subgroup in subgroups:
        if not subgroup.users:
            bpy.data.node_groups.remove(subgroup)


def discard(tree):
    if tree.users:
        return
    ribbon = tree.nodes.get(RIBBON)
    group = ribbon.node_tree if ribbon and ribbon.type == 'GROUP' else None
    bpy.data.node_groups.remove(tree)
    if group and SEGMENT_COUNT in group:
        _discard_ribbon(group)


def validate(layer):
    ribbon = layer.node_tree.nodes.get(RIBBON)
    group = ribbon.node_tree if ribbon and ribbon.type == 'GROUP' else None
    if group is None or group.get(WIRING) != triplanar._wiring(group):
        raise ValueError("Path projection wiring changed.")
    analytic = cache_source(group) or group
    if analytic.get(WIRING) != triplanar._wiring(analytic):
        raise ValueError("Path projection wiring changed.")
    subgroups = {node.node_tree for node in _segment_nodes(analytic)}
    if any(subgroup is None or subgroup.get(WIRING) != triplanar._wiring(subgroup) for subgroup in subgroups):
        raise ValueError("Path segment wiring changed.")


def needs_optimization(layer):
    if not is_path(layer) or image_node(layer) is not None:
        return False
    ribbon = layer.node_tree.nodes.get(RIBBON)
    if not ribbon or ribbon.type != 'GROUP' or not ribbon.node_tree:
        return False
    uv = ribbon.outputs.get("UV")
    group = ribbon.node_tree
    return (uv is not None and not uv.is_linked and SEGMENT_COUNT in group
            and cache_source(group) is None and not group.get(SOLID_COVERAGE))


def optimized_template(layer):
    """Keep the exact saved segment geometry when upgrading a solid Path."""
    validate(layer)
    original = layer.node_tree.nodes[RIBBON].node_tree
    candidate = layer.node_tree.copy()
    replacement = None
    try:
        replacement = _ribbon_tree(original[SEGMENT_COUNT], textured=False)
        for old, new in zip(_segment_nodes(original), _segment_nodes(replacement), strict=True):
            for target in new.inputs:
                if not target.is_linked:
                    target.default_value = old.inputs[target.name].default_value
        candidate.nodes[RIBBON].node_tree = replacement
        return candidate
    except Exception:
        bpy.data.node_groups.remove(candidate)
        if replacement is not None:
            _discard_ribbon(replacement)
        raise


def update(layer, points_data, sampled, *, chains_data=None, branch_samples=()):
    tree = layer.node_tree
    ribbon = tree.nodes[RIBBON]
    runs = [segments(run) for run in (sampled, *branch_samples)]
    count = sum(map(len, runs))
    previous = ribbon.node_tree
    if source := cache_source(previous):
        ribbon.node_tree = source
        _discard_ribbon(previous)
        previous = source
    textured = image_node(layer) is not None or ribbon.outputs["UV"].is_linked
    if previous[SEGMENT_COUNT] != count or (not textured and not previous.get(SOLID_COVERAGE)):
        ribbon.node_tree = _ribbon_tree(count, textured=textured)
        _discard_ribbon(previous)
    elif previous.users > 1:
        ribbon.node_tree = previous.copy()

    nodes = iter(_segment_nodes(ribbon.node_tree))
    for run in runs:
        total = sum(segment[-1] for segment in run)
        traveled = 0.0
        for start, tangent, normal, side, length in run:
            node = next(nodes)
            for name, value in (("Start", start), ("Tangent", tangent), ("Normal", normal), ("Side", side),
                                ("Length", length), ("U Start", traveled / total), ("U Rate", 1.0 / total)):
                node.inputs[name].default_value = value
            traveled += length
    tree[POINTS] = json.dumps(points_data, separators=(",", ":"))
    if chains_data is not None and chains_data != [list(range(len(points_data)))]:
        tree[CHAINS] = json.dumps(chains_data, separators=(",", ":"))
    elif CHAINS in tree:
        del tree[CHAINS]
