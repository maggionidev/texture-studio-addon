# SPDX-License-Identifier: GPL-3.0-or-later

import bpy

from . import layers, masks, materials, pbr_maps, procedural


SELECTION = "texture_studio_merge_selection"
SELECTION_ANCHOR = "texture_studio_merge_selection_anchor"


def selection(material):
    return set(material.get(SELECTION, "").split())


def clear_selection(material):
    for key in (SELECTION, SELECTION_ANCHOR):
        if key in material:
            del material[key]


def select_layer(material, stack, node, extend=False):
    tree = stack.node_tree
    if extend:
        roots = layers.ordered(tree)
        anchor_id = material.get(SELECTION_ANCHOR)
        anchor = (next((entry for entry in roots if entry[layers.LAYER_ID] == anchor_id), None)
                  if anchor_id else layers.active(material, tree))
        if not _eligible(anchor) or (node != anchor and node not in endpoints(stack, anchor)):
            raise ValueError("Shift-click an endpoint in the same consecutive layer range.")
        first, last = sorted((roots.index(anchor), roots.index(node)))
        material[SELECTION_ANCHOR] = anchor[layers.LAYER_ID]
        material[SELECTION] = " ".join(entry[layers.LAYER_ID] for entry in roots[first:last + 1])
    else:
        clear_selection(material)
    layers._select(material, tree, node)


def merge_selection(material):
    _, stack, conflict = layers.inspect(material)
    if conflict or stack is None:
        raise ValueError(conflict or "Select at least two adjacent layers.")
    selected = selection(material)
    order = layers.ordered(stack.node_tree)
    members = [node for node in order if node[layers.LAYER_ID] in selected]
    if (len(members) < 2 or len(members) != len(selected)
            or members[-1] not in endpoints(stack, members[0])
            or len(members) != order.index(members[-1]) - order.index(members[0]) + 1):
        raise ValueError("Shift-click to select one consecutive layer range first.")
    return merge_range(material, members[-1][layers.LAYER_ID], members[0][layers.LAYER_ID])


def _eligible(node):
    return node is not None and not layers.merge_locked(node) and not layers.is_group(node)


def endpoints(stack, anchor):
    if stack is None or not _eligible(anchor):
        return []
    siblings = layers.siblings(stack.node_tree, anchor)
    index = siblings.index(anchor)
    lower = index
    upper = index + 1
    while lower > 0 and _eligible(siblings[lower - 1]):
        lower -= 1
    while upper < len(siblings) and _eligible(siblings[upper]):
        upper += 1
    return [node for node in reversed(siblings[lower:upper]) if node != anchor]


def _template(members, selective):
    tree = bpy.data.node_groups.new("Maggioni Texture Studio Merged Fill", 'ShaderNodeTree')
    try:
        tree[layers.TEMPLATE_KEY] = layers.MERGED_SCHEMA
        interface = tree.interface
        interface.new_socket(
            "Visible", in_out='INPUT', socket_type='NodeSocketBool',
            description="Show or hide the merged result in the composed material",
        ).default_value = True
        opacity = interface.new_socket(
            "Opacity", in_out='INPUT', socket_type='NodeSocketFloat',
            description="Control the overall contribution of the merged result",
        )
        opacity.default_value, opacity.min_value, opacity.max_value = 1.0, 0.0, 1.0
        for channel in materials.CHANNELS:
            name = channel[0]
            layers._socket(interface, channel, f"Under {name}", 'INPUT').hide_value = True
            interface.new_socket(f"Use {name}", in_out='INPUT', socket_type='NodeSocketBool')
            layers._socket(interface, channel, name, 'OUTPUT')

        source = tree.nodes.new('NodeGroupInput')
        source.location = (-350, 0)
        output = tree.nodes.new('NodeGroupOutput')
        mix_x = 260 * len(members)
        output.location = (mix_x + 270, 0)
        weight = tree.nodes.new('ShaderNodeMath')
        weight.operation = 'MULTIPLY'
        weight.location = (mix_x, 220)
        link = tree.links.new
        link(source.outputs["Visible"], weight.inputs[0])
        link(source.outputs["Opacity"], weight.inputs[1])
        copies = [layers._clone_node(tree, node, node.label) for node in members]
        for index, copy in enumerate(copies):
            copy.location.x = index * 260
        for index, channel in enumerate(materials.CHANNELS):
            name, _, maximum, _ = channel
            inputs = f"Under {name}"
            base = source.outputs[inputs]
            result = base
            incoming = members[0].inputs[inputs].links[0].from_socket
            for original, copy in zip(members, copies, strict=True):
                link(result, copy.inputs[inputs])
                if layers._routes(original, name, incoming, selective):
                    incoming = original.outputs[name]
                    result = copy.outputs[name]
            if result == base:
                link(base, output.inputs[name])
                continue
            next(socket for socket in interface.items_tree if socket.name == f"Use {name}").default_value = True
            if name == "Normal":
                tree[layers.MERGED_NORMAL] = layers._normal_is_processed(incoming.node)
            mix = tree.nodes.new('ShaderNodeMix')
            mix.data_type = 'RGBA' if maximum is None else 'FLOAT'
            mix.location = (mix_x, -100 - index * 210)
            enabled = {socket.name: socket for socket in mix.inputs if socket.enabled}
            link(weight.outputs[0], enabled["Factor"])
            link(base, enabled["A"])
            link(result, enabled["B"])
            link(next(socket for socket in mix.outputs if socket.enabled), output.inputs[name])
    except Exception:
        bpy.data.node_groups.remove(tree)
        raise
    return tree


def merge_range(material, end_id, anchor_id=""):
    _, stack, conflict = layers.inspect(material)
    if conflict or stack is None:
        raise ValueError(conflict or "Create at least two adjacent layers.")
    tree = stack.node_tree
    order = layers.ordered(tree)
    anchor = (next((node for node in order if node[layers.LAYER_ID] == anchor_id), None)
              if anchor_id else layers.active(material, tree))
    end = next((node for node in endpoints(stack, anchor) if node[layers.LAYER_ID] == end_id), None)
    if end is None:
        raise ValueError("Choose an adjacent range within the same group or top-level stack.")
    first, last = sorted((order.index(anchor), order.index(end)))
    members = order[first:last + 1]
    for node in members:
        layers._validate_snapshot_source(node)
        settings = layers._setting_names(node)
        if any(socket.is_linked and socket.name not in settings and not socket.name.startswith("Under ")
               for socket in node.inputs):
            raise ValueError("A layer in the range has external channel controls.")

    template = _template(members, tree.get(layers.CHANNEL_ROUTING))
    result = layers._add_node(tree, template, "Merged Fill Layer")
    parent = layers.parent_id(anchor)
    if parent:
        result[layers.LAYER_PARENT] = parent
    try:
        for original in members:
            original[layers.MERGED_INTO] = result[layers.LAYER_ID]
        layers._sync(tree, [*order[:last + 1], result, *order[last + 1:]])
        if masks.preview_owner(material) in {node[layers.LAYER_ID] for node in members}:
            masks.clear_preview(material)
    except Exception:
        for original in members:
            if layers.MERGED_INTO in original:
                del original[layers.MERGED_INTO]
        tree.nodes.remove(result)
        bpy.data.node_groups.remove(template)
        layers._sync(tree, order)
        raise
    clear_selection(material)
    layers._select(material, tree, result)
    return result


def apply_merge(material):
    _, stack, conflict = layers.inspect(material)
    if conflict or stack is None:
        raise ValueError(conflict or "Select a merged layer.")
    tree = stack.node_tree
    result = layers.active(material, tree)
    if not layers.has_merge_originals(result):
        raise ValueError("Select a merged layer with originals.")
    originals = layers.merged_originals(tree, result)
    if len(originals) < 2:
        raise ValueError("The original layers are missing.")

    retired = set(originals)
    for original in originals:
        owner = original[layers.LAYER_ID]
        if mask := masks.attached(original, owner):
            retired.update(masks.stack_nodes(mask))
        if pattern := procedural.attached(original, owner):
            retired.add(pattern)
        if imported := pbr_maps.attached(original, owner):
            pbr_maps.validate(imported, original)
            retired.add(imported)
    preview = layers._stack_output(tree).inputs.get(masks.PREVIEW_SOCKET)
    if any(link.from_node in retired and link.to_node not in retired and link.to_socket != preview
           for link in tree.links):
        raise ValueError("An original layer still feeds an external node.")

    if masks.preview_owner(material) in {original[layers.LAYER_ID] for original in originals}:
        masks.clear_preview(material)
    order = layers.ordered(tree)
    remaining = [node for node in order if node not in retired]
    try:
        layers._sync(tree, remaining)
    except Exception:
        layers._sync(tree, order)
        raise
    for node in retired:
        tree.nodes.remove(node)
    result[layers.APPLIED_MERGE] = True
    if result.label == "Merged Fill Layer":
        result.label = "Fill Layer"
    clear_selection(material)
    layers._select(material, tree, result)
    return result


def restore_originals(material):
    _, stack, conflict = layers.inspect(material)
    if conflict or stack is None:
        raise ValueError(conflict or "Select a merged layer.")
    tree = stack.node_tree
    result = layers.active(material, tree)
    if not layers.has_merge_originals(result):
        raise ValueError("Select a merged layer with originals.")
    order = layers.ordered(tree)
    originals = layers.merged_originals(tree, result)
    if len(originals) < 2:
        raise ValueError("The original layers are missing.")
    for node in originals:
        del node[layers.MERGED_INTO]
    try:
        layers._sync(tree, [node for node in order if node != result])
    except Exception:
        for node in originals:
            node[layers.MERGED_INTO] = result[layers.LAYER_ID]
        layers._sync(tree, order)
        raise
    tree.nodes.remove(result)
    layers._select(material, tree, originals[-1])
    return originals
