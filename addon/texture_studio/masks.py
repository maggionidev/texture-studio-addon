# SPDX-License-Identifier: GPL-3.0-or-later

from uuid import uuid4

import bpy

from . import effect_capture, effect_masks, painting
from .materials import MASK_PREVIEW


OWNER = "texture_studio_mask_owner"
ROLE = "texture_studio_mask_role"
ARCHIVED_OWNER = "texture_studio_archived_mask_owner"
APPLIED = "texture_studio_applied_mask"
STACK_OWNER = "texture_studio_mask_stack_owner"
ARCHIVE_ID = "texture_studio_mask_archive_id"
PRIOR_COVERAGE = "Prior Coverage"
SOURCE = "texture_studio_mask_source"
STABLE_ROUTES = "texture_studio_stable_mask_routes"
INSTANCE_GATES = 2
PREVIEW_GATE = "Mask Preview Active"
PREVIEW_SOCKET = "Texture Studio Mask Preview"
SLOTS = ("A", "B")
BASE_SOURCES = (
    ('NONE', "Off", "Disable this source"),
    ('NOISE', "Noise", "Use Blender's Noise Texture"),
    ('IMAGE', "Image", "Use the loaded image with the mesh UVs"),
    ('PAINT', "Paint", "Use this slot's painted mask"),
)
MASK_SOURCES = BASE_SOURCES + effect_masks.SOURCES
SOURCE_IDS = frozenset(mode for mode, _, _ in MASK_SOURCES)
EFFECT_KIND = "texture_studio_effect_kind"
EFFECT_CAPTURE = "texture_studio_effect_capture"
COMBINATIONS = (
    ('MULTIPLY', "Multiply", "Keep areas shared by both masks"),
    ('ADD', "Add", "Add the masks and clamp to white"),
    ('SUBTRACT', "Subtract", "Subtract B from A and clamp to black"),
    ('MAXIMUM', "Maximum", "Keep the higher of the two masks"),
)


def attached(layer, owner):
    return next((node for node in layer.id_data.nodes if node.type == 'GROUP'
                 and node.get(OWNER) == owner), None)


def archived(mask):
    key = mask.get(ARCHIVE_ID) or mask.get(OWNER) or mask.get(STACK_OWNER)
    return next((node for node in mask.id_data.nodes if node.type == 'GROUP'
                 and node.get(ARCHIVED_OWNER) == key), None) if key else None


def _prior_mask(mask):
    socket = mask.inputs.get(PRIOR_COVERAGE)
    if socket is None or not socket.is_linked:
        return None
    source = socket.links[0].from_node
    owner = mask.get(OWNER) or mask.get(STACK_OWNER)
    if (not owner or not is_applied(source) or source.get(STACK_OWNER) != owner
            or socket.links[0].from_socket != source.outputs.get("Mask")):
        raise ValueError("Mask stack wiring changed.")
    return source


def stack(mask):
    members = []
    owner = mask.get(OWNER)
    while mask is not None:
        if mask in members:
            raise ValueError("Mask stack wiring changed.")
        members.append(mask)
        mask = _prior_mask(mask)
    if owner and {node for node in members[1:]} != {
        node for node in members[0].id_data.nodes if node.get(STACK_OWNER) == owner
    }:
        raise ValueError("Mask stack wiring changed.")
    return members


def stack_nodes(mask):
    return {node for member in stack(mask)
            for node in (member, archived(member) if is_applied(member) else None) if node}


def validate_controls(mask):
    for member in stack(mask):
        source = archived(member) if is_applied(member) else None
        if is_applied(member) and source is None:
            raise ValueError("The original applied mask is missing.")
        if (any(socket.is_linked and socket.name != PRIOR_COVERAGE for socket in member.inputs)
                or (source and any(socket.is_linked for socket in source.inputs))):
            raise ValueError("Mask stack needs intact masks with unlinked controls.")


def is_applied(mask):
    return bool(mask and mask.get(APPLIED))


def require_unapplied(mask):
    if is_applied(mask):
        raise ValueError("Restore the applied mask before changing its sources.")


def owns_opacity(mask, socket):
    return bool(mask and socket.name == "Opacity" and socket.is_linked
                and socket.links[0].from_socket == mask.outputs.get("Weight"))


def _new(tree, kind, role, x, y):
    node = tree.nodes.new(kind)
    node[ROLE] = role
    node.label = role
    node.location = (x, y)
    return node


def _nodes(mask):
    return {node.get(ROLE): node for node in mask.node_tree.nodes if node.get(ROLE)}


def source_type(mask, slot):
    if mask.node_tree.get(STABLE_ROUTES) == INSTANCE_GATES:
        if not mask.inputs[f"Use {slot}"].default_value:
            return 'NONE'
        source = _nodes(mask)[f"Switch {slot}"].inputs["A"]
        if not source.is_linked:
            return 'NONE'
        node = source.links[0].from_node
        effect = node.get(EFFECT_KIND)
        if effect in effect_masks.KINDS:
            return effect
        role = node.get(ROLE)
        if role == f"Paint Coverage {slot}":
            return 'PAINT'
        return 'IMAGE' if role == f"Luminance {slot}" else 'NOISE'
    return mask.node_tree.get(f"{SOURCE}_{slot}", "NONE")


def source_nodes(mask, slot):
    nodes = _nodes(mask)
    return nodes[f"Noise {slot}"], nodes[f"Image {slot}"]


def effect_node(mask, slot, kind):
    return _nodes(mask).get(f"{kind} {slot}")


def _ensure_effect(mask, slot, kind):
    node = effect_node(mask, slot, kind)
    if node is None:
        group = effect_masks.build(kind)
        y = -2000 - 240 * [mode for mode, _, _ in effect_masks.SOURCES].index(kind)
        node = _new(mask.node_tree, 'ShaderNodeGroup', f"{kind} {slot}", -650 + 220 * SLOTS.index(slot), y)
        node.node_tree = group
        node[EFFECT_KIND] = kind
    return node


def fixed_effect(effect):
    return next((node for node in effect.node_tree.nodes if node.get(EFFECT_CAPTURE) == 'IMAGE'), None)


def capture_effect(context, mask, slot):
    require_unapplied(mask)
    kind = source_type(mask, slot)
    effect = effect_node(mask, slot, kind)
    if kind not in effect_masks.DISTANCE or effect is None or fixed_effect(effect):
        raise ValueError("Choose an unfixed Edge Wear or Cavities mask source.")
    if not mask.node_tree.is_editable or mask.node_tree.users > 1:
        raise ValueError("The mask is shared or read-only.")
    source = context.object
    material = source.active_material
    if any(obj != source and any(slot.material == material for slot in obj.material_slots)
           for obj in bpy.data.objects):
        raise ValueError("Make this material single-user before capturing an object-specific effect.")

    image, uv_name = effect_capture.capture(context, effect, kind)
    group = None
    try:
        group = effect.node_tree.copy()
        output = next(node for node in group.nodes if node.type == 'GROUP_OUTPUT' and node.is_active_output)
        target = output.inputs["Mask"]
        if not target.is_linked or target.links[0].from_node.type != 'MAP_RANGE':
            raise ValueError("The effect mask output wiring changed.")
        live = target.links[0].from_node
        live[EFFECT_CAPTURE] = 'LIVE'
        texture = group.nodes.new('ShaderNodeTexImage')
        texture[EFFECT_CAPTURE] = 'IMAGE'
        texture.image = image
        texture.extension = 'EXTEND'
        uv = group.nodes.new('ShaderNodeUVMap')
        uv[EFFECT_CAPTURE] = 'UV'
        uv.uv_map = uv_name
        group.links.new(uv.outputs["UV"], texture.inputs["Vector"])
        group.links.new(texture.outputs["Color"], target)
        effect.node_tree = group
    except Exception:
        if group is not None:
            bpy.data.node_groups.remove(group)
        bpy.data.images.remove(image)
        raise


def restore_effect(mask, slot):
    require_unapplied(mask)
    kind = source_type(mask, slot)
    effect = effect_node(mask, slot, kind)
    if effect is None or not fixed_effect(effect):
        raise ValueError("Choose a fixed effect.")
    if not mask.node_tree.is_editable or mask.node_tree.users > 1:
        raise ValueError("The mask is shared or read-only.")
    group = None
    try:
        group = effect.node_tree.copy()
        output = next(node for node in group.nodes if node.type == 'GROUP_OUTPUT' and node.is_active_output)
        live = next((node for node in group.nodes if node.get(EFFECT_CAPTURE) == 'LIVE'), None)
        if live is None or live.type != 'MAP_RANGE' or "Result" not in live.outputs:
            raise ValueError("The effect's original mask wiring changed.")
        target = output.inputs["Mask"]
        if not target.is_linked or target.links[0].from_node.get(EFFECT_CAPTURE) != 'IMAGE':
            raise ValueError("The fixed mask output wiring changed.")
        group.links.new(live.outputs["Result"], target)
        del live[EFFECT_CAPTURE]
        for node in tuple(group.nodes):
            if node.get(EFFECT_CAPTURE) in {'IMAGE', 'UV'}:
                group.nodes.remove(node)
        effect.node_tree = group
    except Exception:
        if group is not None:
            bpy.data.node_groups.remove(group)
        raise


def paint_node(mask, slot):
    if mask is not None:
        node = mask.node_tree.nodes.get(f"Paint Image {slot}")
        if node and node.type == 'TEX_IMAGE' and node.image and node.image.get(painting.PAINT_IMAGE):
            return node
    return None


def eraser_node(mask, slot):
    return mask.node_tree.nodes.get(f"Eraser Image {slot}")


def add_eraser(mask, slot, resolution, uv_name):
    require_unapplied(mask)
    tree = mask.node_tree
    if not tree.is_editable or tree.users > 1:
        raise ValueError("The mask is shared or read-only.")
    if source_type(mask, slot) in {'NONE', 'PAINT'} or eraser_node(mask, slot):
        raise ValueError("Select an enabled image or procedural mask without an eraser.")
    if not tree.get(STABLE_ROUTES) and not optimize_routes(mask):
        raise ValueError("The mask output has an external connection.")

    origin = _nodes(mask)[f"Switch {slot}"].outputs["Result"]
    roles = {"Combine", "A or White"} if slot == 'A' else {"Combine", "B or Combined"}
    targets = [link.to_socket for link in origin.links if link.to_node.get(ROLE) in roles]
    if len(targets) != 2:
        raise ValueError("The mask coverage has been manually rewired.")

    image = painting.new_image(f"Mask Eraser {slot}", resolution, mask=True)
    image[painting.PAINT_IMAGE] = painting.MASK_ERASER
    image.generated_color = (1, 1, 1, 1)
    created = []
    y = -1550 - 420 * SLOTS.index(slot)
    try:
        texture = _new(tree, 'ShaderNodeTexImage', f"Eraser Image {slot}", -650, y)
        created.append(texture)
        texture.name = f"Eraser Image {slot}"
        texture.image = image
        uv = _new(tree, 'ShaderNodeUVMap', f"Eraser UV {slot}", -860, y)
        created.append(uv)
        uv.uv_map = uv_name
        coverage = _new(tree, 'ShaderNodeMath', f"Erased Coverage {slot}", -190, y)
        created.append(coverage)
        coverage.operation = 'MULTIPLY'
        tree.links.new(uv.outputs["UV"], texture.inputs["Vector"])
        tree.links.new(origin, coverage.inputs[0])
        tree.links.new(texture.outputs["Alpha"], coverage.inputs[1])
        painting.pack(image)
        for target in targets:
            tree.links.new(coverage.outputs[0], target)
    except Exception:
        for target in targets:
            _connect(tree, origin, target)
        for node in reversed(created):
            tree.nodes.remove(node)
        bpy.data.images.remove(image)
        raise
    return texture


def combination_node(mask):
    return _nodes(mask)["Combine"]


def _connect(tree, origin, target):
    if not target.is_linked or target.links[0].from_socket != origin:
        tree.links.new(origin, target)


def _mix(tree, label, x, y, factor, a, b):
    node = _new(tree, 'ShaderNodeMix', label, x, y)
    node.data_type = 'FLOAT'
    for value, name in ((factor, "Factor"), (a, "A"), (b, "B")):
        tree.links.new(value, node.inputs[name])
    return node.outputs["Result"]


def optimize_routes(mask):
    tree = mask.node_tree
    if tree.get(STABLE_ROUTES) == INSTANCE_GATES or not tree.is_editable or tree.users > 1:
        return False
    nodes = _nodes(mask)
    if tree.get(STABLE_ROUTES):
        for slot in SLOTS:
            gate = nodes[f"Use {slot}"].outputs[0]
            if (gate.default_value not in (0.0, 1.0)
                    or any(link.to_node.get(ROLE) not in {"A or White", "B or Combined", "Mask Coverage"}
                           or link.to_socket.name != "Factor" for link in gate.links)):
                return False
        for slot in SLOTS:
            gate = nodes[f"Use {slot}"].outputs[0]
            targets = [link.to_socket for link in gate.links]
            origin = _instance_gate(mask, nodes["Controls"], slot, bool(gate.default_value))
            for target in targets:
                tree.links.new(origin, target)
            tree.nodes.remove(gate.node)
        tree[STABLE_ROUTES] = INSTANCE_GATES
        return True
    switches = {slot: nodes[f"Switch {slot}"].outputs["Result"] for slot in SLOTS}
    operation = nodes["Combine"]
    output = nodes["Outputs"].inputs["Mask"]
    weight = nodes["Weight"].inputs[0]
    white = nodes["White"].outputs[0]
    legacy_outputs = (white, *switches.values(), operation.outputs[0])
    if any(socket.is_linked and socket.links[0].from_socket not in legacy_outputs for socket in (output, weight)):
        return False
    gates = {}
    for slot in SLOTS:
        gates[slot] = _instance_gate(mask, nodes["Controls"], slot, source_type(mask, slot) != 'NONE')
        _connect(tree, switches[slot], operation.inputs[SLOTS.index(slot)])
    without_b = _mix(tree, "A or White", 230, -290, gates["A"], white, switches["A"])
    with_b = _mix(tree, "B or Combined", 230, -90, gates["A"], switches["B"], operation.outputs[0])
    result = _mix(tree, "Mask Coverage", 440, -130, gates["B"], without_b, with_b)
    tree.links.new(result, output)
    tree.links.new(result, weight)
    nodes["Outputs"].location.x = 850
    nodes["Weight"].location.x = 650
    tree[STABLE_ROUTES] = INSTANCE_GATES
    return True


def _instance_gate(mask, controls, slot, enabled):
    name = f"Use {slot}"
    socket = mask.node_tree.interface.new_socket(name, in_out='INPUT', socket_type='NodeSocketBool')
    socket.hide_value = True
    mask.inputs[name].default_value = enabled
    return controls.outputs[name]


def _make_mask():
    tree = bpy.data.node_groups.new("Maggioni Texture Studio Mask", 'ShaderNodeTree')
    interface = tree.interface
    opacity = interface.new_socket(
        "Opacity", in_out='INPUT', socket_type='NodeSocketFloat',
        description="Scale this layer's opacity after combining its masks",
    )
    opacity.default_value = 1.0
    opacity.min_value = 0.0
    opacity.max_value = 1.0
    for slot in SLOTS:
        interface.new_socket(
            f"Invert {slot}", in_out='INPUT', socket_type='NodeSocketBool',
            description=f"Swap revealed and hidden areas in mask {slot}",
        )
    for name in ("Mask", "Weight"):
        interface.new_socket(name, in_out='OUTPUT', socket_type='NodeSocketFloat')

    inputs = _new(tree, 'NodeGroupInput', "Controls", -860, 420)
    coordinates = _new(tree, 'ShaderNodeTexCoord', "Coordinates", -860, 120)
    outputs = _new(tree, 'NodeGroupOutput', "Outputs", 460, 180)
    weight = _new(tree, 'ShaderNodeMath', "Weight", 220, 30)
    weight.operation = 'MULTIPLY'
    white = _new(tree, 'ShaderNodeValue', "White", -180, -700)
    white.outputs[0].default_value = 1.0
    combination = _new(tree, 'ShaderNodeMath', "Combine", 20, 180)
    combination.operation = 'MULTIPLY'
    combination.use_clamp = True

    link = tree.links.new
    link(inputs.outputs["Opacity"], weight.inputs[1])
    link(weight.outputs[0], outputs.inputs["Weight"])
    for slot, y in zip(SLOTS, (100, -470), strict=True):
        noise = _new(tree, 'ShaderNodeTexNoise', f"Noise {slot}", -650, y)
        noise.inputs["Scale"].default_value = 5.0
        image = _new(tree, 'ShaderNodeTexImage', f"Image {slot}", -650, y - 240)
        luminance = _new(tree, 'ShaderNodeRGBToBW', f"Luminance {slot}", -410, y - 190)
        inverse = _new(tree, 'ShaderNodeMath', f"Invert {slot}", -410, y + 70)
        inverse.operation = 'SUBTRACT'
        inverse.inputs[0].default_value = 1.0
        switch = _new(tree, 'ShaderNodeMix', f"Switch {slot}", -190, y)
        switch.data_type = 'FLOAT'
        link(coordinates.outputs["Generated"], noise.inputs["Vector"])
        link(coordinates.outputs["UV"], image.inputs["Vector"])
        link(image.outputs["Color"], luminance.inputs[0])
        link(inputs.outputs[f"Invert {slot}"], switch.inputs["Factor"])
        link(inverse.outputs[0], switch.inputs["B"])
    return tree


def add(layer, owner, source='NOISE'):
    opacity = layer.inputs["Opacity"]
    previous = attached(layer, owner)
    if previous:
        if not is_applied(previous) or not owns_opacity(previous, opacity):
            raise ValueError("Apply the editable mask before adding another one.")
        validate_controls(previous)
    elif opacity.is_linked:
        raise ValueError("This layer has a linked opacity.")
    tree = layer.id_data
    mask_tree = _make_mask()
    mask = tree.nodes.new('ShaderNodeGroup')
    mask.node_tree = mask_tree
    mask[OWNER] = owner
    mask.label = "Maggioni Texture Studio Mask"
    mask.location = (layer.location.x, layer.location.y - 420)
    mask.inputs["Opacity"].default_value = (
        previous.inputs["Opacity"].default_value if previous else opacity.default_value
    )
    try:
        optimize_routes(mask)
        set_source(mask, "A", source)
        _enable_stacking(mask)
        if previous:
            tree.links.new(previous.outputs["Mask"], mask.inputs[PRIOR_COVERAGE])
        tree.links.new(mask.outputs["Weight"], opacity)
    except Exception:
        tree.nodes.remove(mask)
        bpy.data.node_groups.remove(mask_tree)
        raise
    if previous:
        previous[STACK_OWNER] = owner
        del previous[OWNER]
        # Keep an active preview on the whole mask stack when a new head is added.
        output = next((node for node in tree.nodes if node.type == 'GROUP_OUTPUT' and node.is_active_output), None)
        preview = output.inputs.get(PREVIEW_SOCKET) if output else None
        if preview and preview.is_linked and preview.links[0].from_node == previous:
            tree.links.new(mask.outputs["Mask"], preview)
    return mask


def _enable_stacking(mask):
    tree = mask.node_tree
    socket = tree.interface.new_socket(PRIOR_COVERAGE, in_out='INPUT', socket_type='NodeSocketFloat')
    socket.default_value = 1.0
    socket.hide_value = True
    mask.inputs[PRIOR_COVERAGE].default_value = 1.0
    nodes = _nodes(mask)
    output = nodes["Outputs"].inputs["Mask"]
    weight = nodes["Weight"].inputs[0]
    coverage = output.links[0].from_socket
    combined = _new(tree, 'ShaderNodeMath', "Stacked Coverage", 620, -180)
    combined.operation = 'MULTIPLY'
    tree.links.new(coverage, combined.inputs[0])
    tree.links.new(nodes["Controls"].outputs[PRIOR_COVERAGE], combined.inputs[1])
    tree.links.new(combined.outputs[0], output)
    tree.links.new(combined.outputs[0], weight)


def set_source(mask, slot, mode):
    require_unapplied(mask)
    if slot not in SLOTS or mode not in SOURCE_IDS:
        raise ValueError("Unknown mask source.")
    nodes = _nodes(mask)
    if mode == 'IMAGE' and nodes[f"Image {slot}"].image is None:
        raise ValueError("Load a mask image first.")
    if mode == 'PAINT' and paint_node(mask, slot) is None:
        raise ValueError("Create a paint image first.")
    if source_type(mask, slot) == mode:
        return
    if not mask.node_tree.is_editable or mask.node_tree.users > 1:
        raise ValueError("The mask is shared or read-only.")
    if (mode in effect_masks.KINDS and mask.node_tree.get(STABLE_ROUTES) != INSTANCE_GATES
            and not optimize_routes(mask)):
        raise ValueError("The mask output has an external connection.")
    if not mask.node_tree.get(STABLE_ROUTES) and not optimize_routes(mask):
        raise ValueError("The mask output has an external connection.")
    if mask.node_tree.get(STABLE_ROUTES) == INSTANCE_GATES and mask.inputs[f"Use {slot}"].is_linked:
        raise ValueError("This mask source switch has a link.")
    nodes = _nodes(mask)
    if mode != 'NONE':
        roles = {'NOISE': f"Noise {slot}", 'IMAGE': f"Luminance {slot}", 'PAINT': f"Paint Coverage {slot}"}
        if mode in effect_masks.KINDS:
            origin = _ensure_effect(mask, slot, mode).outputs["Mask"]
        else:
            origin = nodes[roles[mode]].outputs["Fac" if mode == 'NOISE' else 0]
        _connect(mask.node_tree, origin, nodes[f"Switch {slot}"].inputs["A"])
        _connect(mask.node_tree, origin, nodes[f"Invert {slot}"].inputs[1])
    if eraser_node(mask, slot):
        coverage = nodes[f"Erased Coverage {slot}"]
        alpha = eraser_node(mask, slot).outputs["Alpha"]
        if mode == 'PAINT':
            if coverage.inputs[1].is_linked and coverage.inputs[1].links[0].from_socket == alpha:
                mask.node_tree.links.remove(coverage.inputs[1].links[0])
            coverage.inputs[1].default_value = 1.0
        elif not coverage.inputs[1].is_linked:
            _connect(mask.node_tree, alpha, coverage.inputs[1])
    if mask.node_tree.get(STABLE_ROUTES) == INSTANCE_GATES:
        mask.inputs[f"Use {slot}"].default_value = mode != 'NONE'
    else:
        nodes[f"Use {slot}"].outputs[0].default_value = float(mode != 'NONE')
        mask.node_tree[f"{SOURCE}_{slot}"] = mode


def add_paint_source(mask, slot, resolution, uv_name):
    require_unapplied(mask)
    tree = mask.node_tree
    if not tree.is_editable or tree.users > 1:
        raise ValueError("The mask is shared or read-only.")
    if paint_node(mask, slot):
        raise ValueError("This slot already has a paint image.")
    created = []
    image = None
    try:
        image = painting.new_image(f"Paint Mask {slot}", resolution, mask=True)
        y = -1050 - 420 * SLOTS.index(slot)
        texture = _new(tree, 'ShaderNodeTexImage', f"Paint Image {slot}", -650, y)
        created.append(texture)
        texture.name = f"Paint Image {slot}"
        texture.image = image
        uv = _new(tree, 'ShaderNodeUVMap', f"Paint UV {slot}", -860, y)
        created.append(uv)
        uv.uv_map = uv_name
        luminance = _new(tree, 'ShaderNodeRGBToBW', f"Paint Luminance {slot}", -410, y)
        created.append(luminance)
        coverage = _new(tree, 'ShaderNodeMath', f"Paint Coverage {slot}", -190, y)
        created.append(coverage)
        coverage.operation = 'MULTIPLY'
        tree.links.new(uv.outputs["UV"], texture.inputs["Vector"])
        tree.links.new(texture.outputs["Color"], luminance.inputs[0])
        tree.links.new(luminance.outputs[0], coverage.inputs[0])
        tree.links.new(texture.outputs["Alpha"], coverage.inputs[1])
        set_source(mask, slot, 'PAINT')
    except Exception:
        for node in reversed(created):
            tree.nodes.remove(node)
        if image is not None:
            bpy.data.images.remove(image)
        raise
    return texture


def load_image(mask, slot, filepath):
    require_unapplied(mask)
    image = bpy.data.images.load(filepath, check_existing=False)
    texture = source_nodes(mask, slot)[1]
    previous = texture.image
    try:
        if image.source != 'FILE' or not all(image.size):
            raise ValueError("Choose a readable still image.")
        image.colorspace_settings.name = "Non-Color"
        image.pack()
        texture.image = image
        set_source(mask, slot, 'IMAGE')
    except (ValueError, RuntimeError):
        texture.image = previous
        bpy.data.images.remove(image)
        raise


def _copy_instance(mask, tree):
    copy = tree.nodes.new('ShaderNodeGroup')
    images = []
    group = None
    try:
        group = mask.node_tree.copy()
        copy.node_tree = group
        for slot in SLOTS:
            for texture in (paint_node(copy, slot), eraser_node(copy, slot)):
                if texture is not None:
                    image = painting.duplicate_image(texture.image)
                    images.append(image)
                    texture.image = image
        copy.label = mask.label
        copy.location = mask.location
        copy.hide = mask.hide
        for socket in mask.inputs:
            copy.inputs[socket.name].default_value = socket.default_value
            if socket.is_linked and mask.id_data == tree:
                tree.links.new(socket.links[0].from_socket, copy.inputs[socket.name])
    except Exception:
        tree.nodes.remove(copy)
        if group is not None:
            bpy.data.node_groups.remove(group)
        for image in images:
            bpy.data.images.remove(image)
        raise
    return copy


def clone(mask, layer, owner, *, keep_applied=True):
    tree = layer.id_data
    validate_controls(mask)
    created = []
    previous = None
    try:
        for member in reversed(stack(mask)):
            copy = _copy_instance(member, tree)
            created.append(copy)
            if previous:
                tree.links.new(previous.outputs["Mask"], copy.inputs[PRIOR_COVERAGE])
            if is_applied(member) and (keep_applied or member != mask):
                backup = _copy_instance(archived(member), tree)
                created.append(backup)
                key = uuid4().hex
                backup[ARCHIVED_OWNER] = key
                copy[ARCHIVE_ID] = key
                copy[APPLIED] = True
            copy[OWNER if member == mask else STACK_OWNER] = owner
            previous = copy
        tree.links.new(copy.outputs["Weight"], layer.inputs["Opacity"])
    except Exception:
        for node in reversed(created):
            tree.nodes.remove(node)
        raise
    return copy


def apply(material, layer, mask):
    require_unapplied(mask)
    opacity = layer.inputs["Opacity"]
    if not owns_opacity(mask, opacity):
        raise ValueError("Apply Mask needs an intact mask.")
    validate_controls(mask)
    if preview_owner(material) == mask[OWNER]:
        clear_preview(material)

    tree = layer.id_data
    owner = mask[OWNER]
    coverage = _copy_instance(mask, tree)
    coverage[OWNER] = owner
    coverage[APPLIED] = True
    coverage.label = "Applied Mask"
    tree.links.new(coverage.outputs["Weight"], opacity)
    key = uuid4().hex
    coverage[ARCHIVE_ID] = key
    mask[ARCHIVED_OWNER] = key
    if (prior := mask.inputs.get(PRIOR_COVERAGE)) and prior.is_linked:
        tree.links.remove(prior.links[0])
    del mask[OWNER]
    mask.location.y -= 200
    return coverage


def restore(material, layer, mask):
    opacity = layer.inputs["Opacity"]
    source = archived(mask) if is_applied(mask) else None
    if source is None or not owns_opacity(mask, opacity):
        raise ValueError("This layer has no restorable applied mask.")
    validate_controls(mask)
    if preview_owner(material) == mask[OWNER]:
        clear_preview(material)

    source.inputs["Opacity"].default_value = mask.inputs["Opacity"].default_value
    source.location = mask.location
    tree = layer.id_data
    if previous := _prior_mask(mask):
        tree.links.new(previous.outputs["Mask"], source.inputs[PRIOR_COVERAGE])
    tree.links.new(source.outputs["Weight"], opacity)
    source[OWNER] = mask[OWNER]
    del source[ARCHIVED_OWNER]
    tree.nodes.remove(mask)
    return source


def remove(material, layer, mask, *, entire_stack=False):
    members = stack(mask)
    if preview_owner(material) == mask.get(OWNER):
        clear_preview(material)
    opacity = layer.inputs["Opacity"]
    opacity.default_value = mask.inputs["Opacity"].default_value
    tree = layer.id_data
    if not entire_stack and len(members) > 1:
        previous = members[1]
        previous.inputs["Opacity"].default_value = opacity.default_value
        tree.links.new(previous.outputs["Weight"], opacity)
        previous[OWNER] = mask[OWNER]
        del previous[STACK_OWNER]
    for member in members if entire_stack else members[:1]:
        if is_applied(member) and (source := archived(member)) is not None:
            tree.nodes.remove(source)
        tree.nodes.remove(member)


def _preview_router(material):
    tree = material.node_tree
    output = tree.get_output_node('ALL')
    if output and output.inputs["Surface"].is_linked:
        node = output.inputs["Surface"].links[0].from_node
        if node.type == 'MIX_SHADER' and node.get(MASK_PREVIEW):
            return node
    return None


def preview_owner(material):
    router = _preview_router(material)
    if router is None:
        return None
    factor = router.inputs[0]
    if factor.is_linked:
        gate = factor.links[0].from_node
        if gate.get(ROLE) != PREVIEW_GATE or gate.type != 'VALUE':
            return router[MASK_PREVIEW]
        value = gate.outputs[0].default_value
    else:
        value = factor.default_value
    return router[MASK_PREVIEW] if value > 0.5 else None


def _set_preview(material, router, value):
    factor = router.inputs[0]
    if factor.is_linked:
        gate = factor.links[0].from_node
        if gate.get(ROLE) != PREVIEW_GATE or gate.type != 'VALUE':
            raise ValueError("The preview switch has an external connection.")
    else:
        graph = material.node_tree
        gate = _new(graph, 'ShaderNodeValue', PREVIEW_GATE, -45, -15)
        graph.links.new(gate.outputs[0], factor)
    if gate.outputs[0].default_value != value:
        gate.outputs[0].default_value = value


def show_preview(material, stack, mask):
    tree = stack.node_tree
    output = next(node for node in tree.nodes if node.type == 'GROUP_OUTPUT' and node.is_active_output)
    if PREVIEW_SOCKET not in output.inputs:
        tree.interface.new_socket(PREVIEW_SOCKET, in_out='OUTPUT', socket_type='NodeSocketFloat')
    _connect(tree, mask.outputs["Mask"], output.inputs[PREVIEW_SOCKET])

    graph = material.node_tree
    surface = graph.get_output_node('ALL').inputs["Surface"]
    router = _preview_router(material)
    if router is None:
        original = surface.links[0].from_socket
        emission = _new(graph, 'ShaderNodeEmission', "Mask Preview", -10, -180)
        router = _new(graph, 'ShaderNodeMixShader', "Mask Preview Switch", 155, -40)
        router[MASK_PREVIEW] = mask[OWNER]
        graph.links.new(stack.outputs[PREVIEW_SOCKET], emission.inputs["Color"])
        graph.links.new(original, router.inputs[1])
        graph.links.new(emission.outputs[0], router.inputs[2])
        graph.links.new(router.outputs[0], surface)
    _set_preview(material, router, 1.0)
    if router[MASK_PREVIEW] != mask[OWNER]:
        router[MASK_PREVIEW] = mask[OWNER]


def clear_preview(material):
    router = _preview_router(material)
    if router is None:
        return
    if not router.inputs[1].is_linked:
        raise ValueError("Preview wiring changed. Restore the original shader connection.")
    _set_preview(material, router, 0.0)
