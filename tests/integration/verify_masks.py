# SPDX-License-Identifier: GPL-3.0-or-later

"""Render masked channels and verify image, graph, and copy persistence."""

import os
from pathlib import Path
import struct
import sys
import zlib

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_layer_groups import create_group_scene


def write_gray_png(path, values):
    def chunk(kind, data):
        return (struct.pack(">I", len(data)) + kind + data
                + struct.pack(">I", zlib.crc32(kind + data)))

    header = struct.pack(">IIBBBBB", len(values), 4, 8, 0, 0, 0, 0)
    rows = (b"\0" + bytes(values)) * 4
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
                     + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def sample_row(scene, temp, columns=(10, 22)):
    scene.render.filepath = str(temp / "mask_sample.png")
    assert bpy.ops.render.render(write_still=True) == {'FINISHED'}
    image = bpy.data.images.load(scene.render.filepath, check_existing=False)
    row = [(4 * (16 * 32 + x)) for x in columns]
    pixels = [tuple(image.pixels[index:index + 3]) for index in row]
    bpy.data.images.remove(image)
    return pixels


def assert_contrast(pixels):
    left, right = pixels
    assert left[2] - left[0] > 0.55, left
    assert right[0] - right[2] > 0.45, right


def run(package, temp):
    extension = install(package)
    api, masks = extension.layers, extension.masks
    scene, cube, plane = create_group_scene()
    material = extension.materials.create_material(plane)
    target = extension.materials.create_material(cube)
    bpy.context.view_layer.objects.active = plane
    shader = extension.materials.editable_group(material)
    shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
    shader.inputs["Emission"].default_value = (0, 0, 0.85, 1)
    shader.inputs["Roughness"].default_value = 0.2
    layer = api.edit(material, 'ADD')
    layer.label = "Rust highlights"
    api.set_channel_enabled(material, "Base Color", False)
    api.set_channel_enabled(material, "Emission", True)
    layer.inputs["Emission"].default_value = (0.85, 0.08, 0.0, 1.0)
    api.set_channel_enabled(material, "Roughness", True)
    layer.inputs["Roughness"].default_value = 0.8
    assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
    mask = masks.attached(layer, layer[api.LAYER_ID])
    assert masks.owns_opacity(mask, layer.inputs["Opacity"])
    assert masks.source_type(mask, "A") == "NOISE"

    image_a = temp / "split_mask.png"
    image_b = temp / "quarter_mask.png"
    write_gray_png(image_a, [0] * 8 + [255] * 8)
    write_gray_png(image_b, [64] * 16)
    existing = bpy.data.images.load(str(image_a))
    old_color_space = existing.colorspace_settings.name
    assert bpy.ops.texture_studio.load_mask_image(slot='A', filepath=str(image_a)) == {'FINISHED'}
    image = masks.source_nodes(mask, "A")[1].image
    assert image != existing and existing.colorspace_settings.name == old_color_space
    assert image.colorspace_settings.name == "Non-Color" and image.packed_file
    assert_contrast(sample_row(scene, temp))

    assert bpy.ops.texture_studio.edit_mask(action='PREVIEW') == {'FINISHED'}
    assert api.inspect(material)[2] is None and masks.preview_owner(material) == layer[api.LAYER_ID]
    low, high = sample_row(scene, temp)
    assert max(low) < 0.18 and min(high) > 0.85, (low, high)
    mask.inputs["Invert A"].default_value = True
    high, low = sample_row(scene, temp)
    assert max(low) < 0.18 and min(high) > 0.85, (low, high)
    eraser = masks.add_eraser(mask, "A", 32, plane.data.uv_layers.active.name).image
    assert masks.source_type(mask, "A") == 'IMAGE'
    assert masks.source_nodes(mask, "A")[1].image == image
    assert sample_row(scene, temp) == [high, low]
    eraser.pixels.foreach_set([1, 1, 1, 0] * (32 * 32))
    eraser.update()
    assert all(max(pixel) < 0.18 for pixel in sample_row(scene, temp))
    eraser.pixels.foreach_set([1, 1, 1, 1] * (32 * 32))
    eraser.update()
    assert sample_row(scene, temp) == [high, low]

    mask.inputs["Invert A"].default_value = False
    assert bpy.ops.texture_studio.load_mask_image(slot='B', filepath=str(image_b)) == {'FINISHED'}
    exported = temp / "combined-mask.png"
    assert bpy.ops.texture_studio.export_mask(filepath=str(exported), resolution='512',
                                              png_depth='16') == {'FINISHED'}
    assert struct.unpack(">IIBB", exported.read_bytes()[16:26]) == (512, 512, 16, 0)
    pixels = bpy.data.images.load(str(exported), check_existing=False)
    pixels.colorspace_settings.name = "Non-Color"
    for x, expected in ((128, 0), (384, 64 / 255)):
        offset = 4 * (256 * 512 + x)
        assert abs(pixels.pixels[offset] - expected) < 0.005, (x, pixels.pixels[offset])
    bpy.data.images.remove(pixels)
    assert sorted(temp.glob("combined-mask*")) == [exported]
    assert masks.preview_owner(material) == layer[api.LAYER_ID]
    assert bpy.ops.texture_studio.load_mask_image(slot='B', filepath=str(exported)) == {'FINISHED'}
    imported = masks.source_nodes(mask, "B")[1].image
    assert tuple(imported.size) == (512, 512) and imported.packed_file
    assert bpy.ops.texture_studio.load_mask_image(slot='B', filepath=str(image_b)) == {'FINISHED'}
    multiply = sample_row(scene, temp)
    assert max(multiply[0]) < 0.18 and 0.43 < multiply[1][0] < 0.62, multiply
    eraser_b = masks.add_eraser(mask, "B", 32, plane.data.uv_layers.active.name).image
    masks.set_source(mask, "B", 'CAVITY')
    effect = masks.effect_node(mask, "B", 'CAVITY')
    assert effect is not None and api.paint_target(layer, "B").image == eraser_b
    masks.set_source(mask, "B", 'IMAGE')
    assert sample_row(scene, temp) == multiply
    eraser_b.pixels.foreach_set([1, 1, 1, 0] * (32 * 32))
    eraser_b.update()
    assert all(max(pixel) < 0.18 for pixel in sample_row(scene, temp))
    eraser_b.pixels.foreach_set([1, 1, 1, 1] * (32 * 32))
    eraser_b.update()
    assert bpy.ops.texture_studio.edit_mask(action='COMBINE', operation='ADD') == {'FINISHED'}
    added = sample_row(scene, temp)
    assert 0.43 < added[0][0] < 0.62 and min(added[1]) > 0.85, added
    assert bpy.ops.texture_studio.edit_mask(action='COMBINE', operation='SUBTRACT') == {'FINISHED'}
    difference = sample_row(scene, temp)
    assert max(difference[0]) < 0.18 and 0.8 < difference[1][0] < 0.94, difference
    assert bpy.ops.texture_studio.edit_mask(action='COMBINE', operation='MAXIMUM') == {'FINISHED'}
    maximum = sample_row(scene, temp)
    assert 0.43 < maximum[0][0] < 0.62 and min(maximum[1]) > 0.85, maximum

    masks.set_source(mask, "B", 'NONE')
    masks.set_source(mask, "A", 'NOISE')
    noise = [pixel[0] for pixel in sample_row(scene, temp, range(8, 25))]
    assert max(noise) - min(noise) > 0.08, noise
    masks.set_source(mask, "A", 'IMAGE')
    assert bpy.ops.texture_studio.edit_mask(action='RETURN') == {'FINISHED'}
    assert not masks.preview_owner(material) and extension.materials.editable_group(material) == shader

    copy = api.copy_to_material(material, target)
    copied_mask = masks.attached(copy, copy[api.LAYER_ID])
    assert copied_mask and copied_mask.node_tree != mask.node_tree
    assert masks.source_nodes(copied_mask, "A")[1].image == image
    assert masks.eraser_node(copied_mask, "A").image != eraser
    copied_mask.inputs["Invert A"].default_value = True
    assert not mask.inputs["Invert A"].default_value
    copied_mask.inputs["Opacity"].default_value = 0.3125
    masks.remove(target, copy, copied_mask)
    assert masks.attached(copy, copy[api.LAYER_ID]) is None
    assert copy.inputs["Opacity"].default_value == 0.3125 and not copy.inputs["Opacity"].is_linked
    mask.inputs["Opacity"].default_value = 0.75
    partial = sample_row(scene, temp)
    assert partial[1][2] > 0.25 and partial[1][0] > 0.65, partial
    mask.inputs["Opacity"].default_value = 1.0

    before_apply = sample_row(scene, temp, range(8, 25))
    assert bpy.ops.texture_studio.edit_mask(action='APPLY') == {'FINISHED'}
    applied = masks.attached(layer, layer[api.LAYER_ID])
    assert masks.is_applied(applied) and masks.archived(applied) == mask
    assert masks.owns_opacity(applied, layer.inputs["Opacity"])
    assert not masks.owns_opacity(mask, layer.inputs["Opacity"])
    assert applied.node_tree != mask.node_tree
    assert sample_row(scene, temp, range(8, 25)) == before_apply
    assert bpy.ops.texture_studio.edit_mask(action='SOURCE', source='NOISE', slot='A') == {'CANCELLED'}

    assert bpy.ops.texture_studio.mask_to_fill_layer() == {'FINISHED'}
    fill = api.active(material, layer.id_data)
    assert api.ordered(layer.id_data)[-1] == fill and not api.parent_id(fill)
    fill_mask = masks.attached(fill, fill[api.LAYER_ID])
    assert not masks.is_applied(fill_mask) and fill_mask.node_tree != mask.node_tree
    assert masks.combination_node(fill_mask).operation == masks.combination_node(mask).operation
    fill_mask.inputs["Invert A"].default_value = True
    assert not mask.inputs["Invert A"].default_value
    assert masks.is_applied(masks.attached(layer, layer[api.LAYER_ID]))
    fill_id = fill[api.LAYER_ID]
    assert bpy.ops.texture_studio.import_layer_image(filepath=str(image_a), layer_id=fill_id) == {'FINISHED'}
    assert bpy.ops.texture_studio.set_layer_blend(channel="Base Color", mode='MULTIPLY') == {'FINISHED'}
    source = extension.pbr_maps.attached(fill, fill_id)
    source.inputs["Base Color Strength"].default_value = 0.35
    assert bpy.ops.texture_studio.import_layer_image(filepath=str(image_b), layer_id=fill_id) == {'FINISHED'}
    assert extension.blends.mode(fill.node_tree, "Base Color") == 'MULTIPLY'
    assert abs(source.inputs["Base Color Strength"].default_value - 0.35) < 1e-5
    texture, = (node for node in source.node_tree.nodes if node.type == 'TEX_IMAGE')
    assert texture.image.packed_file and texture.image.name.startswith(image_b.name)
    assert masks.attached(fill, fill_id) == fill_mask
    assert bpy.ops.texture_studio.edit_layers(action='REMOVE') == {'FINISHED'}
    assert api.active(material, layer.id_data) == layer

    copied_layer = api.copy_to_material(material, target)
    copied_applied = masks.attached(copied_layer, copied_layer[api.LAYER_ID])
    copied_archive = masks.archived(copied_applied)
    assert masks.is_applied(copied_applied) and copied_archive.node_tree != mask.node_tree
    masks.restore(target, copied_layer, copied_applied)
    assert masks.attached(copied_layer, copied_layer[api.LAYER_ID]) == copied_archive
    assert masks.is_applied(applied) and masks.archived(applied) == mask

    painted = masks.add_paint_source(copied_archive, "B", 64, cube.data.uv_layers.active.name)
    painted.image.pixels[0:4] = (0.25, 0.25, 0.25, 1.0)
    applied_paint = masks.apply(target, copied_layer, copied_archive)
    snapshot = masks.paint_node(applied_paint, "B").image
    assert snapshot != painted.image and snapshot.packed_file
    assert abs(snapshot.pixels[0] - 0.25) < 1 / 255
    painted.image.pixels[0] = 0.75
    assert abs(snapshot.pixels[0] - 0.25) < 1 / 255
    assert api.paint_target(copied_layer, "B") is None
    masks.restore(target, copied_layer, applied_paint)
    assert api.paint_target(copied_layer, "B").image == painted.image

    assert bpy.ops.texture_studio.edit_mask(action='RESTORE') == {'FINISHED'}
    assert masks.attached(layer, layer[api.LAYER_ID]) == mask
    assert sample_row(scene, temp, range(8, 25)) == before_apply
    assert bpy.ops.texture_studio.edit_mask(action='APPLY') == {'FINISHED'}

    plane_name = plane.name
    saved = temp / "masked.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    image_a.unlink()
    image_b.unlink()
    assert bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=False) == {'FINISHED'}
    scene = bpy.context.scene
    material = scene.objects[plane_name].active_material
    _, stack, conflict = api.inspect(material)
    assert not conflict
    layer, = api.ordered(stack.node_tree)
    mask = masks.attached(layer, layer[api.LAYER_ID])
    assert masks.source_nodes(mask, "A")[1].image.packed_file
    assert masks.is_applied(mask) and masks.archived(mask) is not None
    assert sample_row(scene, temp, range(8, 25)) == before_apply
    addon_utils.disable(extension.__name__, default_set=True)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 2
    assert_contrast(sample_row(scene, temp))
    print("MASK_IMAGE_NOISE_COMBINE_PREVIEW_COPY_REOPEN_OK", flush=True)
    addon_utils.enable(extension.__name__, default_set=True)
    verify_stacked_masks(extension, scene, material, layer, temp)


def verify_stacked_masks(extension, scene, material, layer, temp):
    api, masks = extension.layers, extension.masks
    edit = bpy.ops.texture_studio.edit_mask
    owner = layer[api.LAYER_ID]
    first = masks.attached(layer, owner)
    first.inputs["Opacity"].default_value = 0.7
    quarter = temp / "stack-quarter.png"
    write_gray_png(quarter, [128] * 16)

    for count in (2, 3):
        assert edit(action='PREVIEW') == {'FINISHED'}
        assert edit(action='ADD') == {'FINISHED'}
        head = masks.attached(layer, owner)
        assert len(masks.stack(head)) == count
        assert abs(head.inputs["Opacity"].default_value - 0.7) < 0.001
        assert bpy.ops.texture_studio.load_mask_image(slot='A', filepath=str(quarter)) == {'FINISHED'}
        assert edit(action='APPLY') == {'FINISHED'}
        assert all(masks.is_applied(member) for member in masks.stack(masks.attached(layer, owner)))

    exported = temp / "stacked-mask.png"
    assert bpy.ops.texture_studio.export_mask(filepath=str(exported), resolution='512') == {'FINISHED'}
    image = bpy.data.images.load(str(exported), check_existing=False)
    image.colorspace_settings.name = "Non-Color"
    for x, expected in ((128, 0), (384, (128 / 255) ** 2)):
        assert abs(image.pixels[4 * (256 * 512 + x)] - expected) < 0.005
    bpy.data.images.remove(image)

    duplicate = api.edit(material, 'DUPLICATE')
    duplicate_mask = masks.attached(duplicate, duplicate[api.LAYER_ID])
    original_stack = masks.stack(masks.attached(layer, owner))
    assert len(masks.stack(duplicate_mask)) == 3
    assert all(copy.node_tree != original.node_tree
               for copy, original in zip(masks.stack(duplicate_mask), original_stack, strict=True))
    assert edit(action='RESTORE') == {'FINISHED'}
    assert edit(action='REMOVE') == {'FINISHED'}
    duplicate_mask = masks.attached(duplicate, duplicate[api.LAYER_ID])
    assert len(masks.stack(duplicate_mask)) == 2
    assert abs(duplicate_mask.inputs["Opacity"].default_value - 0.7) < 0.001
    retired = {member.name for member in masks.stack_nodes(duplicate_mask)}
    graph = duplicate.id_data
    assert bpy.ops.texture_studio.edit_layers(action='REMOVE') == {'FINISHED'}
    assert retired.isdisjoint(graph.nodes.keys())

    saved = temp / "stacked-masks.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=False) == {'FINISHED'}
    material = bpy.context.object.active_material
    _, stack, conflict = api.inspect(material)
    assert not conflict
    layer = api.active(material, stack.node_tree)
    assert len(masks.stack(masks.attached(layer, owner))) == 3
    assert edit(action='RESTORE') == {'FINISHED'}
    assert edit(action='REMOVE') == {'FINISHED'}
    assert len(masks.stack(masks.attached(layer, owner))) == 2
    print("MASK_STACK_MULTIPLY_EXPORT_COPY_RESTORE_REOPEN_OK", flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[sys.argv.index("--") + 1]), Path(os.environ["TMP"]))
