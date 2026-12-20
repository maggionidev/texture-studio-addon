# SPDX-License-Identifier: GPL-3.0-or-later

"""Measure the merged channel outputs and exercise restoration and persistence."""

import os
from pathlib import Path
import sys

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_layer_groups import create_group_scene
from verify_masks import sample_row, write_gray_png


def samples(scene, material, stack, temp):
    tree = material.node_tree
    surface = tree.get_output_node('ALL').inputs["Surface"]
    original = surface.links[0].from_socket
    emission = tree.nodes.new('ShaderNodeEmission')
    tree.links.new(emission.outputs[0], surface)
    try:
        result = {}
        for channel in stack.outputs.keys():
            tree.links.new(stack.outputs[channel], emission.inputs["Color"])
            result[channel] = sample_row(scene, temp, range(6, 26))
        return result
    finally:
        tree.links.new(original, surface)
        tree.nodes.remove(emission)


def run(package, temp):
    addon = install(package)
    api = addon.layers
    scene, _, plane = create_group_scene()
    material = addon.materials.create_material(plane)
    bpy.context.view_layer.objects.active = plane
    group = api.edit(material, 'ADD_GROUP')
    base = api.edit(material, 'ADD')
    base.label = "Base coat"
    base.inputs["Base Color"].default_value = (.13, .27, .62, 1)
    base.inputs["Roughness"].default_value = .24
    api.set_channel_enabled(material, "Roughness", True)

    first = api.edit(material, 'ADD')
    first.label = "Masked fill"
    first.inputs["Base Color"].default_value = (.8, .22, .19, 1)
    first.inputs["Roughness"].default_value = .81
    first.inputs["Normal"].default_value = (.68, .48, .91, 1)
    first.inputs["Opacity"].default_value = .67
    first.inputs["Height"].default_value = .46
    first.inputs["AO"].default_value = .66
    first.inputs["Emission"].default_value = (.3, .57, .11, 1)
    first.inputs["Emission Strength"].default_value = .72
    for channel in ("Roughness", "Normal", "Height", "AO", "Emission", "Emission Strength"):
        api.set_channel_enabled(material, channel, True)
    api.set_blend(material, "Base Color", 'OVERLAY')
    api.set_blend(material, "Normal", 'DETAIL')
    mask = addon.masks.add(first, first[api.LAYER_ID])
    path = temp / "layer-mask.png"
    write_gray_png(path, [0] * 5 + [120] * 6 + [255] * 5)
    addon.masks.load_image(mask, 'A', str(path))
    assert bpy.ops.texture_studio.edit_mask(action='APPLY') == {'FINISHED'}

    second = api.edit(material, 'ADD')
    second.label = "Partial procedural fill"
    assert bpy.ops.texture_studio.edit_procedural(action='PATTERN', pattern='CHECKER') == {'FINISHED'}
    second.inputs["Opacity"].default_value = .35
    second.inputs["Metallic"].default_value = .74
    second.inputs["Alpha"].default_value = .55
    for channel in ("Metallic", "Alpha"):
        api.set_channel_enabled(material, channel, True)
    api.set_blend(material, "Base Color", 'MULTIPLY')

    _, stack, conflict = api.inspect(material)
    assert not conflict
    tree = stack.node_tree
    assert api.parent_id(second) == group[api.LAYER_ID]
    group.inputs["Opacity"].default_value = .82
    base_pixels = samples(scene, material, stack, temp)
    assert len(set(base_pixels["Base Color"])) > 2
    assert api.optimize_preview(material) >= 0

    before = samples(scene, material, stack, temp)
    assert addon.merge.endpoints(stack, second) == [first, base]
    keys = [node[api.LAYER_ID] for node in (base, first, second, group)]
    assert bpy.ops.texture_studio.merge_layers(end=keys[1]) == {'FINISHED'}
    merged = api.active(material, tree)
    assert api.is_merged(merged) and api.parent_id(merged) == group[api.LAYER_ID]
    assert first[api.MERGED_INTO] == second[api.MERGED_INTO] == merged[api.LAYER_ID]
    assert api.inspect(material)[2] is None
    assert samples(scene, material, stack, temp) == before

    merged.inputs["Opacity"].default_value = 0.0
    assert samples(scene, material, stack, temp)["Base Color"] != before["Base Color"]
    merged.inputs["Opacity"].default_value = 1.0
    first.inputs["Base Color"].default_value = (.02, .9, .25, 1)
    assert samples(scene, material, stack, temp) == before
    assert bpy.ops.texture_studio.edit_layers(action='DOWN') == {'CANCELLED'}

    filename = temp / "merged-layer.blend"
    plane_name = plane.name
    assert bpy.ops.wm.save_as_mainfile(filepath=str(filename)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(filename), load_ui=False) == {'FINISHED'}
    scene = bpy.context.scene
    plane = scene.objects[plane_name]
    material = plane.active_material
    bpy.context.view_layer.objects.active = plane
    _, stack, conflict = api.inspect(material)
    assert not conflict and samples(scene, material, stack, temp) == before
    assert bpy.ops.texture_studio.restore_merged_layers() == {'FINISHED'}
    restored = api.ordered(stack.node_tree)
    assert [node[api.LAYER_ID] for node in restored] == keys
    assert not any(node.get(api.MERGED_INTO) for node in restored)
    assert restored[1].inputs["Base Color"].default_value[1] > .89
    edited = samples(scene, material, stack, temp)
    assert edited["Base Color"] != before["Base Color"]
    assert bpy.ops.texture_studio.merge_layers(end=keys[0]) == {'FINISHED'}
    merged = api.active(material, stack.node_tree)
    assert all(node.get(api.MERGED_INTO) == merged[api.LAYER_ID] for node in restored[:3])
    assert samples(scene, material, stack, temp) == edited
    print("MERGED_LAYER_CHANNELS_SNAPSHOT_REOPEN_RESTORE_OK", flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[sys.argv.index("--") + 1]), Path(os.environ["TMP"]))
