# SPDX-License-Identifier: GPL-3.0-or-later

import bpy

from . import triplanar

OWNER = "texture_studio_procedural_owner"
AUTO_HEIGHT = "texture_studio_auto_height"
PATTERNS = {
    'NOISE': ("Noise", 'ShaderNodeTexNoise', "Fac", ("Scale", "Detail", "Roughness", "Lacunarity", "Distortion")),
    'VORONOI': ("Voronoi", 'ShaderNodeTexVoronoi', "Distance", ("Scale", "Detail", "Roughness", "Randomness")),
    'WAVE': ("Wave", 'ShaderNodeTexWave', "Fac", ("Scale", "Distortion", "Detail", "Detail Scale", "Phase Offset")),
    'BRICK': ("Brick", 'ShaderNodeTexBrick', "Color", ("Scale", "Mortar Size", "Mortar Smooth", "Brick Width", "Row Height")),
    'GRADIENT': ("Gradient", 'ShaderNodeTexGradient', "Fac", ()),
    'WHITE_NOISE': ("White Noise", 'ShaderNodeTexWhiteNoise', "Value", ()),
    'CHECKER': ("Checker", 'ShaderNodeTexChecker', "Fac", ("Scale",)),
    'MAGIC': ("Magic", 'ShaderNodeTexMagic', "Fac", ("Scale", "Distortion")),
    'LEATHER': ("Leather", 'ShaderNodeTexVoronoi', "Distance", ("Scale", "Detail", "Roughness", "Randomness")),
    'SKIN': ("Skin", 'ShaderNodeGroup', "Distance", ("Scale", "Crease Width", "Micro Detail")),
}
PROJECTIONS = ("Generated", "UV", "Object", "Triplanar")
PATTERN_DESCRIPTIONS = {
    'NOISE': "Create continuous, irregular variation such as grain, clouds, or mottling.",
    'VORONOI': "Create cell shapes or vary values by distance to the nearest seed.",
    'WAVE': "Create repeating bands or rings with optional distortion.",
    'BRICK': "Create staggered tiles separated by mortar lines.",
    'GRADIENT': "Create a smooth transition across the chosen coordinates.",
    'WHITE_NOISE': "Generate an independent random value for each coordinate or cell.",
    'CHECKER': "Create an alternating checkerboard pattern.",
    'MAGIC': "Create a repeating three-dimensional turbulence pattern.",
    'LEATHER': "Create raised leather grain with fine creases between irregular cells.",
    'SKIN': "Create intersecting skin creases with fine surface grain; enable Relief to show their depth.",
}
PROJECTION_DESCRIPTIONS = {
    "Generated": "Map the pattern across the object's bounding box.",
    "UV": "Follow the active UV map of the mesh.",
    "Object": "Use the mesh object's local coordinates.",
    "Triplanar": "Blend projections from three axes to reduce stretching on steep surfaces.",
}
TEXTURE_PROPERTIES = {
    'VORONOI': (("distance", "Metric"),),
    'WAVE': (("wave_type", "Shape"), ("wave_profile", "Profile")),
    'GRADIENT': (("gradient_type", "Shape"),),
    'MAGIC': (("turbulence_depth", "Depth"),),
}
REQUIRED_NODES = {
    "Pattern", "Coordinates", "Mapping", "Center", "Contrast", "Intensity",
    "Color Ramp", "Relief", "Cell Scale", "Cells", "Procedural Output",
}
SECOND_PATTERN = "Second Pattern"
COMBINATION_NODES = {SECOND_PATTERN, "Pattern Math", "Pattern Mix", "Second Cell Scale", "Second Cells"}
COMBINATIONS = (
    ('MIX', "Mix", "Interpolate between the two patterns"),
    ('MULTIPLY', "Multiply", "Multiply the two patterns"),
    ('ADD', "Add", "Add the second pattern to the first"),
    ('SUBTRACT', "Subtract", "Subtract the second pattern from the first"),
    ('MAXIMUM', "Maximum", "Use the larger value at each point"),
)


def _combination_valid(tree):
    first = tree.nodes["Pattern"]
    second = tree.nodes[SECOND_PATTERN]
    math = tree.nodes["Pattern Math"]
    mix = tree.nodes["Pattern Mix"]
    cell_scale = tree.nodes["Second Cell Scale"]
    cells = tree.nodes["Second Cells"]
    mode = mix.get("mode")
    if (not _valid_pattern(second) or mix.type != 'MIX' or mix.data_type != 'FLOAT'
            or math.type != 'MATH' or mode not in {item[0] for item in COMBINATIONS}
            or tree.nodes["Center"].type != 'MATH'
            or tree.nodes["Mapping"].type != 'MAPPING'
            or tree.nodes["Cells"].type != 'VECT_MATH'
            or cell_scale.type != 'VECT_MATH' or cell_scale.operation != 'SCALE'
            or cells.type != 'VECT_MATH' or cells.operation != 'FLOOR'
            or (mode != 'MIX' and math.operation != mode)):
        return False
    inputs = mix_inputs(tree)
    if inputs["Factor"].is_linked:
        return False
    primary = _pattern_output(first)
    secondary = _pattern_output(second)
    calculated = math.outputs[0]
    expected = {
        (_pattern_vector(tree, first["pattern"]), first.inputs["Vector"]),
        (_pattern_vector(tree, second["pattern"], second=True), second.inputs["Vector"]),
        (tree.nodes["Mapping"].outputs["Vector"], cell_scale.inputs[0]),
        (cell_scale.outputs["Vector"], cells.inputs[0]),
        (primary, inputs["A"]), (primary, math.inputs[0]), (secondary, math.inputs[1]),
        (secondary if mode == 'MIX' else calculated, inputs["B"]),
        (_mix_output(mix), tree.nodes["Center"].inputs[0]),
    }
    if triplanar.WEIGHTS in tree.nodes:
        weights = tree.nodes[triplanar.WEIGHTS].outputs["Vector"]
        expected.update((weights, node.inputs["Weights"]) for node in (first, second))
    nodes = {first, second, math, mix, cell_scale, cells}
    return {(link.from_socket, link.to_socket) for link in tree.links
            if link.from_node in nodes or link.to_node in nodes} == expected


def _managed_nodes(tree):
    names = {node.name for node in tree.nodes}
    projected = triplanar.WEIGHTS in names
    slots = ("Pattern", SECOND_PATTERN) if SECOND_PATTERN in names else ("Pattern",)
    for slot in slots:
        node = tree.nodes.get(slot)
        if not _valid_pattern(node) or triplanar.is_projected(node) != projected:
            return False
    base = REQUIRED_NODES | set(triplanar.WEIGHT_NODES) if projected else REQUIRED_NODES
    if projected:
        weights = tree.nodes.get(triplanar.WEIGHTS)
        normal = tree.nodes.get("Triplanar Object Normal")
        geometry = tree.nodes.get("Triplanar Surface")
        if (weights.type != 'VECT_MATH' or normal is None or geometry is None
                or normal.type != 'VECT_TRANSFORM' or geometry.type != 'NEW_GEOMETRY'):
            return False
        expected = {(geometry.outputs["True Normal"], normal.inputs["Vector"]),
                    (normal.outputs["Vector"], weights.inputs[0])}
        expected.update((weights.outputs["Vector"], tree.nodes[name].inputs["Weights"]) for name in slots)
        nodes = {weights, normal, geometry}
        if {(link.from_socket, link.to_socket) for link in tree.links
                if link.from_node in nodes or link.to_node in nodes} != expected:
            return False
    return names == base or (names == base | COMBINATION_NODES and _combination_valid(tree))


def _valid_pattern(node):
    pattern = PATTERNS.get(node.get("pattern")) if node else None
    try:
        if pattern is None or (triplanar.is_projected(node) and not triplanar.intact(node)):
            return False
        native = triplanar.native(node)
        if node["pattern"] == 'SKIN':
            if native.type == 'TEX_VORONOI':  # Skin saved by 0.33.0
                return True
            group = native.node_tree
            return bool(group.get(triplanar.SKIN_PATTERN) and
                        group.get(triplanar.WIRING) == triplanar._wiring(group))
        return native.bl_idname == pattern[1]
    except (AttributeError, KeyError):
        return False


def attached(layer, owner):
    return next((node for node in layer.id_data.nodes if node.type == 'GROUP'
                 and node.get(OWNER) == owner), None)


def owns_input(source, socket):
    return (source is not None and socket.is_linked
            and socket.links[0].from_socket == source.outputs.get(socket.name))


def inspect(source, layer):
    if source is None:
        if layer.inputs["Base Color"].is_linked:
            return "Base Color has an external link."
    elif (source.node_tree is None or not source.node_tree.is_editable or source.node_tree.users != 1
          or not _managed_nodes(source.node_tree)
          or not owns_input(source, layer.inputs["Base Color"])
          or any(link.from_node == source and (
              link.to_node != layer or link.to_socket.name not in {"Base Color", "Height"}
              or not owns_input(source, link.to_socket)
          ) for link in layer.id_data.links)):
        return "Procedural wiring changed or is shared."
    return None


def _node(tree, kind, name, x, y=0):
    node = tree.nodes.new(kind)
    node.name = node.label = name
    node.location = (x, y)
    return node


def _math(tree, name, operation, x, y=0):
    node = _node(tree, 'ShaderNodeMath', name, x, y)
    node.operation = operation
    return node


def projection(tree):
    if triplanar.WEIGHTS in tree.nodes:
        return "Triplanar"
    socket = tree.nodes["Mapping"].inputs["Vector"]
    return socket.links[0].from_socket.name if socket.is_linked else ""


def set_projection(tree, value):
    if value not in PROJECTIONS:
        raise ValueError("Unknown procedural coordinates.")
    mapping = tree.nodes["Mapping"].inputs["Vector"]
    projected = value == "Triplanar"
    output = tree.nodes["Coordinates"].outputs["Object" if projected else value]
    if mapping.is_linked and mapping.links[0].from_node != output.node:
        raise ValueError("Mapping has an external link.")
    if projected != (triplanar.WEIGHTS in tree.nodes):
        _convert_projection(tree, projected)
    if not mapping.is_linked or mapping.links[0].from_socket != output:
        tree.links.new(output, mapping)


def _pattern_output(node):
    return node.outputs["Value" if triplanar.is_projected(node) else PATTERNS[node["pattern"]][2]]


def _mix_output(node):
    return next(socket for socket in node.outputs if socket.enabled)


def mix_inputs(tree):
    return {socket.name: socket for socket in tree.nodes["Pattern Mix"].inputs if socket.enabled}


def _pattern_vector(tree, pattern, *, second=False):
    if pattern == 'WHITE_NOISE':
        return tree.nodes["Second Cells" if second else "Cells"].outputs["Vector"]
    return tree.nodes["Mapping"].outputs["Vector"]


def _skin_tree():
    tree = bpy.data.node_groups.new("Maggioni Texture Studio Skin", 'ShaderNodeTree')
    tree[triplanar.SKIN_PATTERN] = True
    tree.interface.new_socket("Vector", in_out='INPUT', socket_type='NodeSocketVector')
    for name, default, minimum, maximum, description in (
        ("Scale", 55, 0.01, 1000, "Set the size of the skin creases and fine grain"),
        ("Crease Width", 0.15, 0.01, 0.45, "Adjust the width of the recessed skin lines"),
        ("Micro Detail", 0.14, 0, 1, "Adjust the fine grain between the creases"),
    ):
        socket = tree.interface.new_socket(name, in_out='INPUT', socket_type='NodeSocketFloat')
        socket.default_value, socket.min_value, socket.max_value = default, minimum, maximum
        socket.description = description
    tree.interface.new_socket("Distance", in_out='OUTPUT', socket_type='NodeSocketFloat')
    source = _node(tree, 'NodeGroupInput', "Input", -940)
    output = _node(tree, 'NodeGroupOutput', "Output", 800)
    frequency = _node(tree, 'ShaderNodeVectorMath', "Frequency", -730)
    frequency.operation = 'SCALE'
    stretch = _node(tree, 'ShaderNodeVectorMath', "Elongate", -520)
    stretch.operation = 'MULTIPLY'
    stretch.inputs[1].default_value = (1.65, 0.72, 1.28)
    warp = _node(tree, 'ShaderNodeTexNoise', "Bend Creases", -520, -230)
    warp.inputs["Scale"].default_value = 0.72
    warp.inputs["Detail"].default_value = 2
    bend = _node(tree, 'ShaderNodeVectorMath', "Bend Amount", -300, -230)
    bend.operation = 'SCALE'
    bend.inputs["Scale"].default_value = 0.65
    warped = _node(tree, 'ShaderNodeVectorMath', "Warped Coordinates", -85)
    warped.operation = 'ADD'
    creases = _node(tree, 'ShaderNodeTexVoronoi', "Skin Creases", 100)
    creases.feature = 'DISTANCE_TO_EDGE'
    creases.inputs["Scale"].default_value = 1
    profile = _node(tree, 'ShaderNodeMapRange', "Crease Profile", 330)
    profile.interpolation_type = 'SMOOTHSTEP'
    profile.inputs["To Max"].default_value = 0.67
    grain = _node(tree, 'ShaderNodeTexNoise', "Fine Grain", -85, -270)
    grain.inputs["Scale"].default_value = 8
    grain.inputs["Detail"].default_value = 2
    finish = _math(tree, "Surface Height", 'MULTIPLY_ADD', 570)
    link = tree.links.new
    link(source.outputs["Vector"], frequency.inputs[0])
    link(source.outputs["Scale"], frequency.inputs["Scale"])
    link(frequency.outputs[0], stretch.inputs[0])
    link(stretch.outputs[0], warp.inputs["Vector"])
    link(warp.outputs["Color"], bend.inputs[0])
    link(stretch.outputs[0], warped.inputs[0])
    link(bend.outputs[0], warped.inputs[1])
    link(warped.outputs[0], creases.inputs["Vector"])
    link(creases.outputs["Distance"], profile.inputs["Value"])
    link(source.outputs["Crease Width"], profile.inputs["From Max"])
    link(frequency.outputs[0], grain.inputs["Vector"])
    link(grain.outputs["Fac"], finish.inputs[0])
    link(source.outputs["Micro Detail"], finish.inputs[1])
    link(profile.outputs["Result"], finish.inputs[2])
    link(finish.outputs[0], output.inputs["Distance"])
    tree[triplanar.WIRING] = triplanar._wiring(tree)
    return tree


def _new_pattern(tree, pattern, *, second=False, projected=False, previous=None):
    label, node_type, output, _ = PATTERNS[pattern]
    original = triplanar.native(previous) if previous is not None else None
    if original is not None:
        node_type = original.bl_idname
    node = _node(tree, node_type, label, -350, -440 if second else 0)
    try:
        if pattern == 'BRICK':
            node.inputs["Color1"].default_value = (0.3, 0.3, 0.3, 1)
            node.inputs["Color2"].default_value = (1, 1, 1, 1)
            node.inputs["Mortar"].default_value = (0, 0, 0, 1)
        node["pattern"] = pattern
        if previous is not None:
            triplanar.copy_settings(original, node)
        elif pattern == 'LEATHER':
            node.feature = 'DISTANCE_TO_EDGE'
            node.inputs["Scale"].default_value = 65
            node.inputs["Detail"].default_value = 1
        elif pattern == 'SKIN':
            node.node_tree = _skin_tree()
        if projected:
            wrapper = triplanar.create(tree, node, output)
            _remove_pattern(tree, node)
            node = wrapper
            tree.links.new(tree.nodes[triplanar.WEIGHTS].outputs["Vector"], node.inputs["Weights"])
        tree.links.new(_pattern_vector(tree, pattern, second=second), node.inputs["Vector"])
    except Exception:
        _remove_pattern(tree, node)
        raise
    return node


def _remove_pattern(tree, node):
    group = node.node_tree if node.type == 'GROUP' else None
    tree.nodes.remove(node)
    triplanar.discard(group)


def _convert_projection(tree, projected):
    if SECOND_PATTERN in tree.nodes:
        if not _combination_valid(tree):
            raise ValueError("Pattern combination wiring changed.")
        slots = ("Pattern", SECOND_PATTERN)
    else:
        _solo_target(tree)
        slots = ("Pattern",)
    replacements = []
    try:
        if projected:
            triplanar.new_weights(tree)
        for name in slots:
            previous = tree.nodes[name]
            replacement = _new_pattern(tree, previous["pattern"], second=name == SECOND_PATTERN,
                                       projected=projected, previous=previous)
            targets = [link.to_socket for link in _pattern_output(previous).links]
            replacements.append((name, previous, replacement, targets))
        for _, _, replacement, targets in replacements:
            for target in targets:
                tree.links.new(_pattern_output(replacement), target)
    except Exception:
        for _, previous, replacement, targets in replacements:
            _remove_pattern(tree, replacement)
            for target in targets:
                if not target.is_linked:
                    tree.links.new(_pattern_output(previous), target)
        if projected:
            _remove_weights(tree)
        raise
    for name, previous, replacement, _ in replacements:
        _remove_pattern(tree, previous)
        replacement.name = name
    if not projected:
        _remove_weights(tree)


def _remove_weights(tree):
    for name in triplanar.WEIGHT_NODES:
        if (node := tree.nodes.get(name)) is not None:
            tree.nodes.remove(node)


def _solo_target(tree):
    center = tree.nodes["Center"].inputs[0]
    old = tree.nodes.get("Pattern")
    if old is not None:
        links = {(_pattern_vector(tree, old["pattern"]), old.inputs["Vector"]), (_pattern_output(old), center)}
        if triplanar.is_projected(old):
            links.add((tree.nodes[triplanar.WEIGHTS].outputs["Vector"], old.inputs["Weights"]))
        if {(link.from_socket, link.to_socket) for link in tree.links
                if link.from_node == old or link.to_node == old} != links:
            raise ValueError("Pattern has an external link or its output was changed.")
    return center


def set_pattern(tree, pattern, *, second=False):
    name = SECOND_PATTERN if second else "Pattern"
    old = tree.nodes.get(name)
    if old is not None and old.get("pattern") == pattern:
        if pattern != 'SKIN' or triplanar.native(old).type == 'GROUP':
            return
    if second and old is None:
        _add_second_pattern(tree, pattern)
        return
    if SECOND_PATTERN in tree.nodes:
        if not _combination_valid(tree):
            raise ValueError("Pattern combination wiring changed.")
        targets = [link.to_socket for link in _pattern_output(old).links]
    else:
        targets = [_solo_target(tree)]
    node = _new_pattern(tree, pattern, second=second, projected=triplanar.WEIGHTS in tree.nodes)
    for target in targets:
        tree.links.new(_pattern_output(node), target)
    if old is not None:
        _remove_pattern(tree, old)
    node.name = name


def _add_second_pattern(tree, pattern):
    center = _solo_target(tree)
    primary = _pattern_output(tree.nodes["Pattern"])
    created = []
    try:
        created.extend(_cell_nodes(tree, "Second ", -740))
        secondary = _new_pattern(tree, pattern, second=True, projected=triplanar.WEIGHTS in tree.nodes)
        created.append(secondary)
        secondary.name = SECOND_PATTERN
        math = _math(tree, "Pattern Math", 'MULTIPLY', -230, -180)
        created.append(math)
        mix = _node(tree, 'ShaderNodeMix', "Pattern Mix", -125, -300)
        created.append(mix)
        mix.data_type = 'FLOAT'
        mix.clamp_factor = True
        mix["mode"] = 'MIX'
        inputs = mix_inputs(tree)
        inputs["Factor"].default_value = 0.5
        inputs["Factor"].description = "Control how much of the secondary pattern or combination is visible"
        for origin, target in (
            (primary, math.inputs[0]), (_pattern_output(secondary), math.inputs[1]),
            (primary, inputs["A"]), (_pattern_output(secondary), inputs["B"]),
            (_mix_output(mix), center),
        ):
            tree.links.new(origin, target)
    except Exception:
        for node in reversed(created):
            _remove_pattern(tree, node)
        if not center.is_linked:
            tree.links.new(primary, center)
        raise


def set_combination(tree, mode):
    if SECOND_PATTERN not in tree.nodes or not _combination_valid(tree):
        raise ValueError("Add a second pattern or restore its wiring.")
    if mode not in {value for value, _, _ in COMBINATIONS}:
        raise ValueError("Unknown combination.")
    mix = tree.nodes["Pattern Mix"]
    previous = mix["mode"]
    if previous == mode:
        return
    math = tree.nodes["Pattern Math"]
    if mode != 'MIX':
        math.operation = mode
    if mode == 'MIX' or previous == 'MIX':
        origin = _pattern_output(tree.nodes[SECOND_PATTERN]) if mode == 'MIX' else math.outputs[0]
        tree.links.new(origin, mix_inputs(tree)["B"])
    mix["mode"] = mode


def remove_second_pattern(tree):
    if SECOND_PATTERN not in tree.nodes or not _combination_valid(tree):
        raise ValueError("Add a second pattern or restore its wiring.")
    tree.links.new(_pattern_output(tree.nodes["Pattern"]), tree.nodes["Center"].inputs[0])
    for name in COMBINATION_NODES:
        _remove_pattern(tree, tree.nodes[name])


def _cell_nodes(tree, prefix, y):
    cell_scale = _node(tree, 'ShaderNodeVectorMath', f"{prefix}Cell Scale", -610, y)
    cell_scale.operation = 'SCALE'
    cell_scale.inputs["Scale"].default_value = 32
    cell_scale.inputs["Scale"].description = "Set the number of random cells per texture coordinate unit"
    cells = _node(tree, 'ShaderNodeVectorMath', f"{prefix}Cells", -410, y)
    cells.operation = 'FLOOR'
    tree.links.new(tree.nodes["Mapping"].outputs["Vector"], cell_scale.inputs[0])
    tree.links.new(cell_scale.outputs["Vector"], cells.inputs[0])
    return cell_scale, cells


def _build(tree, pattern):
    tree.interface.new_socket("Base Color", in_out='OUTPUT', socket_type='NodeSocketColor')
    tree.interface.new_socket("Height", in_out='OUTPUT', socket_type='NodeSocketFloat')
    _node(tree, 'ShaderNodeTexCoord', "Coordinates", -850)
    mapping = _node(tree, 'ShaderNodeMapping', "Mapping", -610)
    mapping.vector_type = 'POINT'
    center = _math(tree, "Center", 'SUBTRACT', -125)
    center.inputs[1].default_value = 0.5
    contrast = _math(tree, "Contrast", 'MULTIPLY_ADD', 60)
    contrast.inputs[1].default_value = 1
    contrast.inputs[1].description = "Increase or reduce differences between light and dark areas of the pattern"
    contrast.inputs[2].default_value = 0.5
    intensity = _math(tree, "Intensity", 'MULTIPLY', 245)
    intensity.inputs[1].default_value = 1
    intensity.inputs[1].description = "Scale the overall brightness of the pattern before the color ramp"
    intensity.use_clamp = True
    ramp = _node(tree, 'ShaderNodeValToRGB', "Color Ramp", 450)
    relief = _math(tree, "Relief", 'MULTIPLY', 450, -240)
    relief.inputs[1].default_value = 0.1
    relief.inputs[1].description = "Scale how strongly the procedural pattern affects bump height"
    relief.use_clamp = True
    output = _node(tree, 'NodeGroupOutput', "Procedural Output", 760)
    link = tree.links.new
    _cell_nodes(tree, "", -440)
    link(center.outputs[0], contrast.inputs[0])
    link(contrast.outputs[0], intensity.inputs[0])
    link(intensity.outputs[0], ramp.inputs["Fac"])
    link(intensity.outputs[0], relief.inputs[0])
    link(ramp.outputs["Color"], output.inputs["Base Color"])
    link(relief.outputs[0], output.inputs["Height"])
    set_projection(tree, "Generated")
    set_pattern(tree, pattern)


def add(layer, owner, pattern):
    graph = layer.id_data
    tree = bpy.data.node_groups.new("Maggioni Texture Studio Procedural", 'ShaderNodeTree')
    node = None
    try:
        _build(tree, pattern)
        node = _node(graph, 'ShaderNodeGroup', "Procedural", layer.location.x, layer.location.y - 440)
        node.node_tree = tree
        node[OWNER] = owner
        graph.links.new(node.outputs["Base Color"], layer.inputs["Base Color"])
    except Exception:
        if node is not None:
            graph.nodes.remove(node)
        bpy.data.node_groups.remove(tree)
        raise
    return node


def clone(source, original, layer, owner):
    graph = layer.id_data
    node = _node(graph, 'ShaderNodeGroup', "Procedural", layer.location.x, layer.location.y - 440)
    node.node_tree = source.node_tree.copy()
    for pattern in node.node_tree.nodes:
        if triplanar.is_projected(pattern):
            triplanar.duplicate(pattern)
        else:
            triplanar.duplicate_skin(pattern)
    node[OWNER] = owner
    if source.get(AUTO_HEIGHT):
        node[AUTO_HEIGHT] = True
    for name in ("Base Color", "Height"):
        if owns_input(source, original.inputs[name]):
            graph.links.new(node.outputs[name], layer.inputs[name])


def remove(source):
    tree = source.node_tree
    source.id_data.nodes.remove(source)
    if tree is not None and not tree.users:
        groups = {node.node_tree for node in tree.nodes if node.type == 'GROUP'}
        bpy.data.node_groups.remove(tree)
        for group in groups:
            triplanar.discard(group)


def set_relief(source, layer, enabled):
    socket = layer.inputs["Height"]
    if owns_input(source, socket):
        if not enabled:
            layer.id_data.links.remove(socket.links[0])
    elif socket.is_linked:
        raise ValueError("Height has an external link.")
    elif enabled:
        layer.id_data.links.new(source.outputs["Height"], socket)
