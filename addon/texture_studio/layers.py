# SPDX-License-Identifier: GPL-3.0-or-later

from uuid import uuid4

import bpy

from . import path_cache, blends, decals, filters, masks, materials, painting, pbr_maps, paths, procedural, text


STACK_KEY = "texture_studio_stack_id"
CHANNEL_ROUTING = "texture_studio_channel_routing"
PREVIEW_PREFIX = "texture_studio_preview_prefix"
PREVIEW_ANCHOR = "texture_studio_preview_anchor"
PREVIEW_NORMAL = "texture_studio_preview_normal"
LAYER_ID = "texture_studio_layer_id"
LAYER_ORDER = "texture_studio_order"
LAYER_GROUP = "texture_studio_is_group"
LAYER_PARENT = "texture_studio_parent_id"
MERGED_INTO = "texture_studio_merged_into"
APPLIED_MERGE = "texture_studio_applied_merge"
MERGED_NORMAL = "texture_studio_merged_normal"
MERGED_SCHEMA = 3
ACTIVE_INDEX = "texture_studio_active_layer"
ACTIVE_ID = "texture_studio_active_layer_id"
TEMPLATE_KEY = "texture_studio_fill_schema"
LEGACY_FILL_SCHEMA = 1
FILL_SCHEMA = 2
CHANNEL_NAMES = tuple(channel[0] for channel in materials.CHANNELS)


def _socket(interface, channel, name, direction):
    _, default, maximum, description = channel
    socket = interface.new_socket(
        name, in_out=direction,
        socket_type='NodeSocketColor' if maximum is None else 'NodeSocketFloat',
        description=description,
    )
    if direction == 'INPUT':
        socket.default_value = default
        if maximum is not None:
            socket.min_value = 0.0
            socket.max_value = maximum
    return socket


def _fill_template():
    template = next((group for group in bpy.data.node_groups
                     if group.bl_idname == 'ShaderNodeTree' and group.get(TEMPLATE_KEY) == FILL_SCHEMA
                     and group.get(blends.DEFAULT_TEMPLATE) and group.get(blends.LAZY_NORMAL)), None)
    if template is not None:
        return template

    template = bpy.data.node_groups.new("Maggioni Texture Studio Fill", 'ShaderNodeTree')
    interface = template.interface
    interface.new_socket(
        "Visible", in_out='INPUT', socket_type='NodeSocketBool',
        description="Show or hide this layer in the composed material",
    ).default_value = True
    opacity = interface.new_socket(
        "Opacity", in_out='INPUT', socket_type='NodeSocketFloat',
        description="Control the overall contribution of this layer",
    )
    opacity.default_value = 1.0
    opacity.min_value = 0.0
    opacity.max_value = 1.0
    for channel in materials.CHANNELS:
        name = channel[0]
        _socket(interface, channel, f"Under {name}", 'INPUT').hide_value = True
        _socket(interface, channel, name, 'INPUT')
        interface.new_socket(f"Use {name}", in_out='INPUT', socket_type='NodeSocketBool').default_value = (
            name == "Base Color"
        )
        _socket(interface, channel, name, 'OUTPUT')

    source = template.nodes.new('NodeGroupInput')
    source.location = (-660, 200)
    output = template.nodes.new('NodeGroupOutput')
    output.location = (460, 200)
    visibility = template.nodes.new('ShaderNodeMath')
    visibility.operation = 'MULTIPLY'
    visibility.location = (-435, 350)
    link = template.links.new
    link(source.outputs["Visible"], visibility.inputs[0])
    link(source.outputs["Opacity"], visibility.inputs[1])
    for index, channel in enumerate(materials.CHANNELS):
        name, _, maximum, _ = channel
        y = 80 - 235 * index
        weight = template.nodes.new('ShaderNodeMath')
        weight.operation = 'MULTIPLY'
        weight.location = (-225, y)
        link(visibility.outputs[0], weight.inputs[0])
        link(source.outputs[f"Use {name}"], weight.inputs[1])
        mix = template.nodes.new('ShaderNodeMix')
        mix.data_type = 'RGBA' if maximum is None else 'FLOAT'
        mix.location = (35, y)
        mix_inputs = {socket.name: socket for socket in mix.inputs if socket.enabled}
        link(weight.outputs[0], mix_inputs["Factor"])
        link(source.outputs[f"Under {name}"], mix_inputs["A"])
        link(source.outputs[name], mix_inputs["B"])
        link(next(socket for socket in mix.outputs if socket.enabled), output.inputs[name])
    blends.prepare(template, materials.CHANNELS)
    template[TEMPLATE_KEY] = FILL_SCHEMA
    template[blends.DEFAULT_TEMPLATE] = True
    return template


def is_layer(node):
    return node.type == 'GROUP' and bool(node.get(LAYER_ID))


def is_group(node):
    return bool(node.get(LAYER_GROUP))


def is_merged(node):
    return bool(node and node.node_tree and node.node_tree.get(TEMPLATE_KEY) == MERGED_SCHEMA)


def has_merge_originals(node):
    return is_merged(node) and not node.get(APPLIED_MERGE)


def merge_locked(node):
    return bool(node and (has_merge_originals(node) or node.get(MERGED_INTO)))


def parent_id(node):
    return node.get(LAYER_PARENT, "")


def ordered(tree):
    return sorted((node for node in tree.nodes if is_layer(node)), key=lambda node: node[LAYER_ORDER])


def _selection_tree(material):
    graph = material.node_tree
    stack_id = material.get(STACK_KEY)
    if graph is not None and stack_id:
        for node in graph.nodes:
            if node.type == 'GROUP' and node.node_tree and node.node_tree.get(STACK_KEY) == stack_id:
                return node.node_tree
    return None


def active(material, tree):
    if ACTIVE_ID in material:
        layer_id = material[ACTIVE_ID]
        return next((node for node in tree.nodes if node.get(LAYER_ID) == layer_id), None) if layer_id else None
    index = getattr(material, ACTIVE_INDEX)
    if 0 <= index < len(tree.nodes) and is_layer(tree.nodes[index]):
        return tree.nodes[index]
    return None


def active_index(material, stored, _is_set):
    if ACTIVE_ID not in material:
        return stored
    tree = _selection_tree(material)
    node = active(material, tree) if tree is not None else None
    return tree.nodes.find(node.name) if node is not None else 0


def set_active_index(material, index, _stored, _is_set):
    tree = _selection_tree(material)
    if tree is not None and 0 <= index < len(tree.nodes):
        node = tree.nodes[index]
        if is_layer(node):
            material[ACTIVE_ID] = node[LAYER_ID]
    return index


def paint_target(layer, target):
    if layer is None:
        return None
    if target == 'COLOR':
        return painting.image_node(layer)
    mask = masks.attached(layer, layer[LAYER_ID])
    if masks.owns_opacity(mask, layer.inputs["Opacity"]) and not masks.is_applied(mask):
        source = masks.source_type(mask, target)
        if source == 'PAINT':
            return masks.paint_node(mask, target)
        if source != 'NONE':
            return masks.eraser_node(mask, target)
    return None


def paint_targets(layer):
    if layer is None:
        return ()
    return tuple(node for target in ('COLOR', *masks.SLOTS)
                 if (node := paint_target(layer, target)) is not None)


def _select(material, tree, node):
    material[ACTIVE_ID] = node[LAYER_ID] if node is not None else ""
    setattr(material, ACTIVE_INDEX, tree.nodes.find(node.name) if node is not None else 0)


def _stack_output(tree):
    return next((node for node in tree.nodes if node.type == 'GROUP_OUTPUT' and node.is_active_output), None)


def _hierarchy(order):
    groups = {node[LAYER_ID] for node in order if is_group(node)}
    if "" in groups or len({node[LAYER_ID] for node in order}) != len(order):
        raise ValueError("Layer IDs are invalid.")
    children = {"": []}
    for node in order:
        parent = parent_id(node)
        if parent and (parent not in groups or is_group(node)):
            raise ValueError("Layer hierarchy changed.")
        children.setdefault(parent, []).append(node)
    return children


def _flatten(children):
    order = []
    for root in children[""]:
        if is_group(root):
            order.extend(children.get(root[LAYER_ID], ()))
        order.append(root)
    return order


def siblings(tree, node):
    return [entry for entry in ordered(tree) if parent_id(entry) == parent_id(node)]


def _normal_is_processed(node):
    if node.type != 'GROUP':
        return False
    if is_merged(node):
        return bool(node.node_tree.get(MERGED_NORMAL))
    return node.get(PREVIEW_NORMAL) or node.node_tree.get(TEMPLATE_KEY) == FILL_SCHEMA


def _contributes(node, channel, incoming):
    enabled = node.inputs[f"Use {channel}"]
    if enabled.default_value or enabled.is_linked:
        return True
    # Modern Normal mixers sanitize even a zero-opacity input. Keep that
    # conversion once when the incoming value did not pass through one yet.
    return (channel == "Normal" and node.node_tree.get(TEMPLATE_KEY) == FILL_SCHEMA
            and not _normal_is_processed(incoming.node))


def _routes(node, channel, incoming, selective):
    return not node.get(MERGED_INTO) and (not selective or _contributes(node, channel, incoming))


def _connections(tree, order, *, use_cache=True):
    source = next((node for node in tree.nodes if node.type == 'GROUP_INPUT' and node.get(STACK_KEY)), None)
    output = _stack_output(tree)
    if source is None or output is None or not output.get(STACK_KEY):
        raise ValueError("Layer stack inputs or output changed.")
    children = _hierarchy(order)
    selective = tree.get(CHANNEL_ROUTING)
    cache = next((node for node in tree.nodes if PREVIEW_PREFIX in node), None) if use_cache else None
    if cache is not None:
        roots = children[""]
        anchor = next((i for i, node in enumerate(roots) if node[LAYER_ID] == cache[PREVIEW_ANCHOR]), 0)
        if not anchor or cache[PREVIEW_PREFIX] != "|".join(node[LAYER_ID] for node in roots[:anchor]):
            cache = None
    for name in CHANNEL_NAMES:
        current = source.outputs[name]
        for node in children[""]:
            if cache is not None and node[LAYER_ID] == cache[PREVIEW_ANCHOR]:
                current = cache.outputs[name]
            yield current, node.inputs[f"Under {name}"]
            if is_group(node):
                # Blend the children's result against the incoming value once.
                result = current
                for child in children.get(node[LAYER_ID], ()):
                    yield result, child.inputs[f"Under {name}"]
                    if _routes(child, name, result, selective):
                        result = child.outputs[name]
                yield result, node.inputs[name]
            if _routes(node, name, current, selective):
                current = node.outputs[name]
        yield current, output.inputs[name]


def _tree_links(tree):
    return {link.to_socket: link for link in tree.links}


def _sync(tree, order):
    links = _tree_links(tree)
    for index, node in enumerate(order):
        if node.get(LAYER_ORDER) != index:
            node[LAYER_ORDER] = index
        location = (index * 260, -180 if parent_id(node) else 0)
        if tuple(node.location) != location:
            node.location = location
    for source, target in _connections(tree, order):
        previous = links.get(target)
        if previous is None or previous.from_socket != source:
            tree.links.new(source, target)
    output = _stack_output(tree)
    location = (len(order) * 260, 0)
    if tuple(output.location) != location:
        output.location = location


def inspect(material):
    """Return the managed shader, its layer stack node, and an editing conflict, if any."""
    shader = materials.editable_group(material)
    if shader is None:
        return None, None, "Managed shader changed or unavailable."
    stack_id = material.get(STACK_KEY)
    if not stack_id:
        if any(shader.inputs[name].is_linked for name in CHANNEL_NAMES):
            return shader, None, "Layer setup requires unlinked PBR inputs."
        return shader, None, None

    base_links = _tree_links(material.node_tree)
    first = base_links.get(shader.inputs[CHANNEL_NAMES[0]])
    stack = first.from_node if first is not None else None
    if stack is None or stack.type != 'GROUP' or not stack.node_tree or stack.node_tree.get(STACK_KEY) != stack_id:
        return shader, None, "Managed layer stack connection changed."
    tree = stack.node_tree
    try:
        for name in CHANNEL_NAMES:
            link = base_links.get(shader.inputs[name])
            if link is None or link.from_socket != stack.outputs[name]:
                return shader, stack, "Managed layer stack connection changed."
        nodes = ordered(tree)
        children = _hierarchy(nodes)
        if nodes != _flatten(children):
            return shader, stack, "Layer hierarchy order changed."
        for entries in children.values():
            merge_id = None
            for node in reversed(entries):
                if original := node.get(MERGED_INTO):
                    if original != merge_id:
                        return shader, stack, "A merged layer range changed."
                else:
                    merge_id = node[LAYER_ID] if has_merge_originals(node) else None
        for node in nodes:
            if not node.node_tree or node.node_tree.get(TEMPLATE_KEY) not in {LEGACY_FILL_SCHEMA, FILL_SCHEMA, MERGED_SCHEMA}:
                return shader, stack, "A layer node group changed."
            if any(name not in node.inputs for name in _setting_names(node)):
                return shader, stack, "Layer stack interface changed."
        links = _tree_links(tree)
        if any(target not in links or links[target].from_socket != source
               for source, target in _connections(tree, nodes)):
            return shader, stack, "Layer stack wiring changed."
    except (KeyError, ValueError):
        return shader, stack, "Layer stack interface changed."
    if not tree.is_editable or tree.users > 1:
        return shader, stack, "Layer stack is shared or read-only."
    return shader, stack, None


def _create_stack(material, shader):
    tree = bpy.data.node_groups.new("Maggioni Texture Studio Layers", 'ShaderNodeTree')
    stack = None
    try:
        tree[STACK_KEY] = uuid4().hex
        tree[CHANNEL_ROUTING] = True
        for channel in materials.CHANNELS:
            _socket(tree.interface, channel, channel[0], 'INPUT')
            _socket(tree.interface, channel, channel[0], 'OUTPUT')
        source = tree.nodes.new('NodeGroupInput')
        source[STACK_KEY] = True
        source.location = (-245, 0)
        output = tree.nodes.new('NodeGroupOutput')
        output[STACK_KEY] = True
        output.location = (260, 0)
        _sync(tree, [])
        stack = material.node_tree.nodes.new('ShaderNodeGroup')
        stack.node_tree = tree
        stack.label = "Maggioni Texture Studio Layers"
        stack.location = (shader.location.x - 260, shader.location.y)
        stack.width = 210
        for name in CHANNEL_NAMES:
            stack.inputs[name].default_value = shader.inputs[name].default_value
            material.node_tree.links.new(stack.outputs[name], shader.inputs[name])
        material[STACK_KEY] = tree[STACK_KEY]
    except Exception:
        if stack is not None:
            material.node_tree.nodes.remove(stack)
        bpy.data.node_groups.remove(tree)
        raise
    return stack


def _add_node(tree, template, label):
    node = tree.nodes.new('ShaderNodeGroup')
    node.node_tree = template
    node[LAYER_ID] = uuid4().hex
    node.label = label
    node.width = 220
    return node


def _setting_names(node):
    if channel := painting.channel(node):
        settings = ("Visible", "Opacity", f"Use {channel}")
        return (*settings, channel) if channel == "Emission Strength" else settings
    if selected := filters.kind(node):
        return ("Visible", "Opacity", *(name for name, *_ in filters.CONTROLS.get(selected, ())))
    flags = tuple(f"Use {name}" for name in CHANNEL_NAMES)
    if is_group(node) or is_merged(node):
        return ("Visible", "Opacity", *flags)
    settings = ("Visible", "Opacity", *CHANNEL_NAMES, *flags)
    if paths.is_path(node):
        return (*settings, *(name for name, *_ in paths.SETTINGS if name in node.inputs))
    return (*settings, *decals.SETTINGS) if decals.is_decal(node) else settings


def _settings(node):
    return (node.inputs[name] for name in _setting_names(node))


def _rebind_fill(node, template):
    """Preserve instance settings and links when a Fill template becomes local."""
    graph = node.id_data
    previous = node.node_tree
    defaults = {}
    for socket in node.inputs:
        value = socket.default_value
        defaults[socket.name] = tuple(value) if socket.type in {'RGBA', 'VECTOR'} else value
    incoming = [(link.from_socket, link.to_socket.name) for link in graph.links if link.to_node == node]
    outgoing = [(link.from_socket.name, link.to_socket) for link in graph.links if link.from_node == node]

    def bind(group):
        node.node_tree = group
        for name, value in defaults.items():
            node.inputs[name].default_value = value
        for origin, name in incoming:
            socket = node.inputs[name]
            if not socket.is_linked or socket.links[0].from_socket != origin:
                graph.links.new(origin, socket)
        for name, socket in outgoing:
            origin = node.outputs[name]
            if not socket.is_linked or socket.links[0].from_socket != origin:
                graph.links.new(origin, socket)

    try:
        bind(template)
    except Exception:
        bind(previous)
        raise


def replace_text_image(layer, image):
    tree = layer.node_tree
    texture = decals.image_node(layer)
    previous = texture.image if texture else None
    aspect = tree.nodes.get(decals.ASPECT_NODE)
    if (text.settings(previous) is None or aspect is None or aspect.type != 'VECT_MATH'
            or aspect.operation != 'MULTIPLY' or aspect.inputs[1].is_linked):
        raise ValueError("The text projection wiring changed.")
    old_label = text.label(previous)
    factors = decals.image_aspect(image)
    if tree.users > 1:
        variant = tree.copy()
        try:
            variant.nodes[decals.IMAGE_NODE].image = image
            variant.nodes[decals.ASPECT_NODE].inputs[1].default_value = factors
            _rebind_fill(layer, variant)
        except Exception:
            bpy.data.node_groups.remove(variant)
            raise
    else:
        texture.image = image
        aspect.inputs[1].default_value = factors
    if layer.label == old_label:
        layer.label = text.label(image)
    if previous.users == 0:
        old_font = text.settings(previous).get("font")
        bpy.data.images.remove(previous)
        if old_font is not None and old_font.users == 0:
            bpy.data.texts.remove(old_font)


def blend_layer(material, layer_id=""):
    _, stack, conflict = inspect(material)
    if conflict or stack is None:
        raise ValueError(conflict or "Select a Maggioni Texture Studio layer.")
    tree = stack.node_tree
    node = (next((layer for layer in ordered(tree) if layer[LAYER_ID] == layer_id), None)
            if layer_id else active(material, tree))
    if not blend_channels(node):
        raise ValueError("This layer does not have editable blend modes.")
    return node


def blend_channels(node):
    if node is None or is_group(node) or is_merged(node) or merge_locked(node) or filters.kind(node):
        return ()
    if painted := painting.channel(node):
        return (painted,)
    return CHANNEL_NAMES


def set_blend(material, channel, selected, *, layer_id=""):
    node = blend_layer(material, layer_id)
    if channel not in CHANNEL_NAMES or selected not in {mode[0] for mode in blends.choices(channel)}:
        raise ValueError("This blend mode is unavailable for the selected channel.")
    painted = painting.channel(node)
    if painted is not None and channel != painted:
        raise ValueError(f"This Paint Layer only owns {painted}.")
    current = node.node_tree
    schema = current.get(TEMPLATE_KEY)
    if schema == FILL_SCHEMA and blends.mode(current, channel) == selected:
        return
    maximum = next(entry[2] for entry in materials.CHANNELS if entry[0] == channel)
    if schema == FILL_SCHEMA and not current.get(blends.DEFAULT_TEMPLATE) and current.users == 1:
        blends.apply_mode(current, channel, selected, maximum)
        return

    variant = current.copy()
    variant.name = f"Maggioni Texture Studio Fill · {node.label}"
    try:
        if schema == LEGACY_FILL_SCHEMA:
            blends.prepare(variant, materials.CHANNELS)
            variant[TEMPLATE_KEY] = FILL_SCHEMA
        if blends.DEFAULT_TEMPLATE in variant:
            del variant[blends.DEFAULT_TEMPLATE]
        blends.apply_mode(variant, channel, selected, maximum)
        _rebind_fill(node, variant)
    except Exception:
        bpy.data.node_groups.remove(variant)
        raise


def needs_preview_optimization(tree):
    if not tree.get(CHANNEL_ROUTING):
        return True
    for node in ordered(tree):
        if paths.needs_optimization(node):
            return True
        if node.node_tree.get(TEMPLATE_KEY) == FILL_SCHEMA and not node.node_tree.get(blends.LAZY_NORMAL):
            return True
        mask = masks.attached(node, node[LAYER_ID])
        if mask is not None and mask.node_tree.get(masks.STABLE_ROUTES) != masks.INSTANCE_GATES:
            return True
    return False


def set_channel_enabled(material, channel, enabled, *, layer=None):
    _, stack, conflict = inspect(material)
    node = (layer or active(material, stack.node_tree)) if stack is not None else None
    if conflict or node is None or node.id_data != stack.node_tree or is_merged(node) or channel not in CHANNEL_NAMES:
        raise ValueError(conflict or "Select a layer and a valid channel.")
    if filters.kind(node):
        raise ValueError("Choose the filter channel when creating the layer.")
    painted = painting.channel(node)
    if painted is not None and channel != painted:
        raise ValueError(f"This Paint Layer only owns {painted}.")
    socket = node.inputs[f"Use {channel}"]
    if socket.is_linked:
        raise ValueError("This channel switch has a link.")
    previous = socket.default_value
    if previous == enabled:
        return
    tree = stack.node_tree
    order = ordered(tree)
    socket.default_value = enabled
    try:
        if tree.get(CHANNEL_ROUTING):
            _sync(tree, order)
    except Exception:
        socket.default_value = previous
        _sync(tree, order)
        raise


def optimize_preview(material):
    _, stack, conflict = inspect(material)
    if conflict or stack is None:
        raise ValueError(conflict or "This material has no layer stack.")
    replacements = {}
    count = 0
    for node in ordered(stack.node_tree):
        current = node.node_tree
        if paths.needs_optimization(node):
            candidate = paths.optimized_template(node)
            try:
                _rebind_fill(node, candidate)
            except Exception:
                paths.discard(candidate)
                raise
            paths.discard(current)
            count += 1
            current = candidate
        if current.get(TEMPLATE_KEY) == FILL_SCHEMA and not current.get(blends.LAZY_NORMAL):
            if current not in replacements:
                candidate = current.copy()
                if blends.slim_template(candidate):
                    replacements[current] = candidate
                else:
                    bpy.data.node_groups.remove(candidate)
                    replacements[current] = None
            replacement = replacements[current]
            if replacement is not None:
                _rebind_fill(node, replacement)
                count += 1
        mask = masks.attached(node, node[LAYER_ID])
        if mask is not None and masks.owns_opacity(mask, node.inputs["Opacity"]):
            count += int(masks.optimize_routes(mask))
    tree = stack.node_tree
    if not tree.get(CHANNEL_ROUTING):
        order = ordered(tree)
        tree[CHANNEL_ROUTING] = True
        try:
            _sync(tree, order)
        except Exception:
            del tree[CHANNEL_ROUTING]
            _sync(tree, order)
            raise
        count += 1
    return count


def _clone_node(tree, original, label, parent=""):
    template = original.node_tree
    if painting.image_node(original):
        template = painting.duplicate(template)
    elif path_cache.cached(original) and original.id_data != tree:
        template = path_cache.uncached_template(original)
    elif filters.kind(original) == 'RAMP':
        template = template.copy()
    node = _add_node(tree, template, label)
    if original.get(path_cache.LIVE):
        node[path_cache.LIVE] = True
    if original.get(APPLIED_MERGE):
        node[APPLIED_MERGE] = True
    mask = masks.attached(original, original[LAYER_ID])
    source = procedural.attached(original, original[LAYER_ID])
    imported = pbr_maps.attached(original, original[LAYER_ID])
    if parent:
        node[LAYER_PARENT] = parent
    if is_group(original):
        node[LAYER_GROUP] = True
    for source_socket in _settings(original):
        target = node.inputs[source_socket.name]
        target.default_value = source_socket.default_value
        if source_socket.is_linked and not (
            masks.owns_opacity(mask, source_socket) or procedural.owns_input(source, source_socket)
            or pbr_maps.owns_input(imported, source_socket)
        ):
            tree.links.new(source_socket.links[0].from_socket, target)
    if masks.owns_opacity(mask, original.inputs["Opacity"]):
        masks.clone(mask, node, node[LAYER_ID])
    if source is not None:
        procedural.clone(source, original, node, node[LAYER_ID])
    if imported is not None:
        pbr_maps.clone(imported, node, node[LAYER_ID])
    return node


def _clone_branch(tree, source, source_children, destination_children, label, parent=""):
    clone = _clone_node(tree, source, label, parent)
    if is_group(source):
        original_members = source_children.get(source[LAYER_ID], ())
        key = clone[LAYER_ID]
        destination_children[key] = [
            _clone_node(tree, child, child.label, key) for child in original_members
        ]
    return clone


def _validate_snapshot_source(node):
    mask = masks.attached(node, node[LAYER_ID])
    pattern = procedural.attached(node, node[LAYER_ID])
    imported = pbr_maps.attached(node, node[LAYER_ID])
    pbr_maps.validate(imported, node)
    if pattern is not None and (error := procedural.inspect(pattern, node)):
        raise ValueError(error)
    if any(socket.is_linked and not (masks.owns_opacity(mask, socket) or procedural.owns_input(pattern, socket)
                                    or pbr_maps.owns_input(imported, socket)) for socket in _settings(node)):
        raise ValueError("Layer snapshots require unlinked settings or managed masks, patterns and texture maps.")
    if mask:
        masks.validate_controls(mask)


def merged_originals(tree, result):
    return [node for node in ordered(tree) if node.get(MERGED_INTO) == result[LAYER_ID]]


def copy_to_material(source_material, target_material):
    if target_material is None or target_material == source_material:
        raise ValueError("Choose another Maggioni Texture Studio material.")
    _, source_stack, conflict = inspect(source_material)
    if conflict or source_stack is None:
        raise ValueError(conflict or "Select a layer or group to copy.")
    source_tree = source_stack.node_tree
    source = active(source_material, source_tree)
    if source is None:
        raise ValueError("Select a layer or group to copy.")
    source_children = _hierarchy(ordered(source_tree))
    originals = merged_originals(source_tree, source) if has_merge_originals(source) else []
    if has_merge_originals(source) and len(originals) < 2:
        raise ValueError("The original layers are missing.")
    branch = [source, *originals, *source_children.get(source[LAYER_ID], ())]
    for node in branch:
        if is_group(source) and merge_locked(node):
            raise ValueError("Restore the original layers before copying this collection.")
        _validate_snapshot_source(node)

    shader, target_stack, conflict = inspect(target_material)
    if conflict:
        raise ValueError(conflict)
    if target_stack is None:
        target_stack = _create_stack(target_material, shader)
    tree = target_stack.node_tree
    previous_order = ordered(tree)
    previous_nodes = set(tree.nodes)
    children = _hierarchy(previous_order)
    try:
        copy = _clone_branch(tree, source, source_children, children, source.label)
        for original in originals:
            clone = _clone_node(tree, original, original.label)
            clone[MERGED_INTO] = copy[LAYER_ID]
            children[""].append(clone)
        children[""].append(copy)
        _sync(tree, _flatten(children))
    except Exception:
        for node in set(tree.nodes) - previous_nodes:
            tree.nodes.remove(node)
        _sync(tree, previous_order)
        raise
    _select(target_material, tree, copy)
    return copy


def edit(material, action, destination="", *, resolution=1024, uv_name="", channel="Base Color", image=None, filter_kind="", top=False):
    if action not in {'ADD', 'ADD_PAINT', 'ADD_DECAL', 'ADD_PATH', 'ADD_TEXT', 'ADD_FILTER', 'ADD_GROUP', 'DUPLICATE', 'REMOVE', 'UP', 'DOWN', 'REPARENT'}:
        raise ValueError("Unknown layer operation.")
    shader, stack, conflict = inspect(material)
    if conflict:
        raise ValueError(conflict)
    adding = action in {'ADD', 'ADD_PAINT', 'ADD_DECAL', 'ADD_PATH', 'ADD_TEXT', 'ADD_FILTER', 'ADD_GROUP'}
    if action == 'ADD_PAINT':
        if channel not in CHANNEL_NAMES:
            raise ValueError("Choose a supported paint channel.")
        if not uv_name or str(resolution) not in {key for key, *_ in painting.RESOLUTIONS}:
            raise ValueError("Choose a UV map and a supported image resolution.")
    if action == 'ADD_PATH':
        if image is not None and not all(image.size):
            raise ValueError("Choose a readable path image.")
        template = paths.make_template(_fill_template(), image)
    elif action in {'ADD_DECAL', 'ADD_TEXT'}:
        if image is None or not all(image.size):
            raise ValueError("Choose a readable decal image.")
        template = decals.make_template(_fill_template(), image, tint=action == 'ADD_TEXT')
    elif action == 'ADD_FILTER':
        template = filters.make_template(_fill_template(), filter_kind, channel)
    elif adding:
        template = _fill_template()
    if stack is None:
        if not adding:
            raise ValueError("Create a layer first.")
        stack = _create_stack(material, shader)

    tree = stack.node_tree
    children = _hierarchy(ordered(tree))
    node = active(material, tree)
    if adding:
        if node is not None and (merge_id := node.get(MERGED_INTO)):
            node = next(entry for entry in children[parent_id(node)] if entry[LAYER_ID] == merge_id)
        group = action == 'ADD_GROUP'
        parent = ""
        if top:
            node = None
        if node is not None:
            if group and parent_id(node):
                node = next(entry for entry in children[""] if entry[LAYER_ID] == parent_id(node))
            elif not group:
                parent = node[LAYER_ID] if is_group(node) else parent_id(node)
        entries = children.setdefault(parent, [])
        index = entries.index(node) + 1 if node in entries else len(entries)
        label = "Layer Group" if group else "Fill Layer"
        if action == 'ADD_PAINT':
            maximum = next(maximum for name, _, maximum, _ in materials.CHANNELS if name == channel)
            template = painting.make_template(template, resolution, uv_name, channel, maximum)
            labels = {entry.label for entry in ordered(tree)}
            title = "Paint Layer" if channel == "Base Color" else f"Paint · {channel}"
            label = title
            number = 2
            while label in labels:
                label = f"{title} {number}"
                number += 1
        elif action == 'ADD_DECAL':
            label = f"Decal · {image.name}"
        elif action == 'ADD_PATH':
            label = f"Path · {image.name}" if image else "Path"
        elif action == 'ADD_TEXT':
            label = text.label(image)
        elif action == 'ADD_FILTER':
            label = f"{filters.label(filter_kind)} · {channel}"
        node = _add_node(tree, template, label)
        if action == 'ADD_TEXT':
            node.inputs["Base Color"].default_value = (.025, .025, .025, 1)
        if group:
            node[LAYER_GROUP] = True
            for name in CHANNEL_NAMES:
                node.inputs[f"Use {name}"].default_value = True
        elif parent:
            node[LAYER_PARENT] = parent
        if action == 'ADD_PAINT':
            node.inputs["Use Base Color"].default_value = channel == "Base Color"
            node.inputs[f"Use {channel}"].default_value = True
        entries.insert(index, node)
    elif node is None:
        raise ValueError("Select a layer or group first.")
    else:
        parent = parent_id(node)
        entries = children[parent]
        index = entries.index(node)
        if action == 'REMOVE' and has_merge_originals(node):
            from . import merge

            return merge.restore_originals(material)[-1]
        if merge_locked(node):
            raise ValueError("Restore the original layers before changing their arrangement.")
        if action == 'DUPLICATE':
            for member in (node, *children.get(node[LAYER_ID], ())):
                if merge_locked(member):
                    raise ValueError("Restore the original layers before duplicating this group.")
                pbr_maps.validate(pbr_maps.attached(member, member[LAYER_ID]), member)
                source = procedural.attached(member, member[LAYER_ID])
                if source is not None and (error := procedural.inspect(source, member)):
                    raise ValueError(error)
            node = _clone_branch(tree, node, children, children, f"{node.label} Copy", parent)
            entries.insert(index + 1, node)
        elif action == 'REMOVE':
            imported = pbr_maps.attached(node, node[LAYER_ID])
            pbr_maps.validate(imported, node)
            source = procedural.attached(node, node[LAYER_ID])
            if source is not None and (error := procedural.inspect(source, node)):
                raise ValueError(error)
            mask = masks.attached(node, node[LAYER_ID])
            if mask is not None:
                if not masks.owns_opacity(mask, node.inputs["Opacity"]):
                    raise ValueError("Mask wiring changed.")
                masks.remove(material, node, mask, entire_stack=True)
            if source is not None:
                procedural.remove(source)
            if imported is not None:
                pbr_maps.remove(imported)
            entries.pop(index)
            if is_group(node):
                former_members = children.pop(node[LAYER_ID], [])
                for member in former_members:
                    del member[LAYER_PARENT]
                entries[index:index] = former_members
            parent_group = next((entry for entry in children[""] if entry[LAYER_ID] == parent), None)
            cached_template = node.node_tree if path_cache.cached(node) else None
            tree.nodes.remove(node)
            if cached_template is not None:
                paths.discard(cached_template)
            node = entries[min(index, len(entries) - 1)] if entries else parent_group
        elif action == 'REPARENT':
            target = next((entry for entry in children[""]
                           if entry[LAYER_ID] == destination and is_group(entry)), None)
            if is_group(node) or parent == destination or (destination and target is None):
                raise ValueError("Choose a different group or the top level.")
            entries.remove(node)
            if destination:
                node[LAYER_PARENT] = destination
                children.setdefault(destination, []).append(node)
            else:
                del node[LAYER_PARENT]
                roots = children[""]
                previous_group = next(entry for entry in roots if entry[LAYER_ID] == parent)
                roots.insert(roots.index(previous_group) + 1, node)
        else:
            target = index + (1 if action == 'UP' else -1)
            if not 0 <= target < len(entries):
                raise ValueError("The layer is already at the edge of this group or stack.")
            if merge_locked(entries[target]):
                raise ValueError("Restore the original layers before moving across a merged range.")
            entries[index], entries[target] = entries[target], entries[index]
    _sync(tree, _flatten(children))
    _select(material, tree, node)
    return node
