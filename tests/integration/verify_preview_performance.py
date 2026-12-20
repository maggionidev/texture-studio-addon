# SPDX-License-Identifier: GPL-3.0-or-later

"""Verify stable preview edits and time an equivalent render workload across versions."""

import json
import os
from pathlib import Path
import sys
from time import perf_counter

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_layer_groups import create_group_scene
from verify_masks import sample_row


def topology(tree):
    return (
        {node.as_pointer() for node in tree.nodes},
        {(link.as_pointer(), link.from_socket.as_pointer(), link.to_socket.as_pointer()) for link in tree.links},
    )


def run(package, temporary, benchmark):
    studio = install(package)
    scene, _, plane = create_group_scene()
    material = studio.materials.create_material(plane)
    shader = studio.materials.editable_group(material)
    shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
    shader.inputs["Emission"].default_value = (0.05, 0.15, 0.65, 1)
    bpy.context.view_layer.objects.active = plane
    api, masks = studio.layers, studio.masks
    for index in range(4):
        layer = api.edit(material, 'ADD')
        layer.label = f"Fixture {index}"
        if hasattr(api, "set_channel_enabled"):
            api.set_channel_enabled(material, "Base Color", False)
            api.set_channel_enabled(material, "Emission", True)
        else:
            layer.inputs["Use Base Color"].default_value = False
            layer.inputs["Use Emission"].default_value = True
        layer.inputs["Emission"].default_value = (0.72, 0.06, 0.02, 1) if index == 3 else (0.02, 0.3, 0.52, 1)
        masks.add(layer, layer[api.LAYER_ID])
    _, stack, conflict = api.inspect(material)
    assert not conflict
    mask = masks.attached(layer, layer[api.LAYER_ID])
    masks.set_source(mask, "B", 'NOISE')
    masks.source_nodes(mask, "B")[0].inputs["Scale"].default_value = 14
    bpy.context.scene.eevee.taa_render_samples = 1
    scene.render.filepath = str(temporary / "perf.png")
    metrics = {}

    def render(operation, action=lambda: None):
        start = perf_counter()
        action()
        result = sample_row(scene, temporary, (8, 11, 16, 21, 24))
        metrics[operation] = round(perf_counter() - start, 4)
        return result

    before = render("initial")
    mask_topology = topology(mask.node_tree)
    off = render("hide_source", lambda: masks.set_source(mask, "B", 'NONE'))
    restored = render("show_source", lambda: masks.set_source(mask, "B", 'NOISE'))
    if not benchmark:
        assert topology(mask.node_tree) == mask_topology
        assert off != before and restored == before
        assert not any(node.get(studio.blends.RNM_VECTOR) for node in layer.node_tree.nodes)
    preview = render("first_preview", lambda: masks.show_preview(material, stack, mask))
    preview_topology = topology(material.node_tree), topology(stack.node_tree)
    composed = render("leave_preview", lambda: masks.clear_preview(material))
    next_preview = render("repeat_preview", lambda: masks.show_preview(material, stack, mask))
    if not benchmark:
        assert (topology(material.node_tree), topology(stack.node_tree)) == preview_topology
        assert not any(max(pixel) - min(pixel) > 0.015 for pixel in preview)
        assert composed == before and next_preview == preview
    masks.clear_preview(material)

    _, old_links = topology(stack.node_tree)
    render("add_layer", lambda: api.edit(material, 'ADD'))
    if not benchmark:
        _, new_links = topology(stack.node_tree)
        assert len(old_links - new_links) == 1
    added = api.active(material, stack.node_tree)
    render("add_mask", lambda: masks.add(added, added[api.LAYER_ID]))
    if not benchmark:
        assert not api.needs_preview_optimization(stack.node_tree)
        assert api.optimize_preview(material) == 0
        tree = stack.node_tree
        output = next(node for node in tree.nodes if node.type == 'GROUP_OUTPUT')
        assert output.inputs["Base Color"].links[0].from_node == added
        assert output.inputs["Emission"].links[0].from_node == layer
        assert output.inputs["Height"].links[0].from_node.type == 'GROUP_INPUT'
        api.set_channel_enabled(material, "Height", True)
        assert output.inputs["Height"].links[0].from_node == added
        api.set_channel_enabled(material, "Height", False)
        assert output.inputs["Height"].links[0].from_node.type == 'GROUP_INPUT'
        expected = render("before_migration")
        del tree[api.CHANNEL_ROUTING]
        api._sync(tree, api.ordered(tree))
        for slot in masks.SLOTS:
            name = f"Use {slot}"
            mask_tree = mask.node_tree
            control = masks._nodes(mask)["Controls"].outputs[name]
            source = masks.source_type(mask, slot)
            gate = mask_tree.nodes.new('ShaderNodeValue')
            gate[masks.ROLE] = name
            gate.outputs[0].default_value = float(source != 'NONE')
            for target in [link.to_socket for link in control.links]:
                mask_tree.links.new(gate.outputs[0], target)
            interface = next(item for item in mask_tree.interface.items_tree if item.name == name)
            mask_tree.interface.remove(interface)
            mask_tree[f"{masks.SOURCE}_{slot}"] = source
        mask.node_tree[masks.STABLE_ROUTES] = True
        assert api.needs_preview_optimization(tree)
        assert render("legacy_routing") == expected
        assert api.optimize_preview(material) == 2
        assert render("after_migration") == expected
        assert masks.source_type(mask, "A") == masks.source_type(mask, "B") == 'NOISE'
        assert not api.inspect(material)[2]
    print("PREVIEW_RENDER_TIMINGS", json.dumps(metrics), flush=True)
    print("PREVIEW_PERFORMANCE_OK", flush=True)


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1:]
    run(Path(arguments[0]), Path(os.environ["TMP"]), "--benchmark" in arguments)
