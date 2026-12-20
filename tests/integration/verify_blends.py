# SPDX-License-Identifier: GPL-3.0-or-later

"""Measure blend operations, masked tangent normals and native bump in Blender."""

from math import sqrt
import os
from pathlib import Path
import sys

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_layer_groups import create_group_scene
from verify_masks import write_gray_png


def pixels(scene, temp, columns):
    scene.render.filepath = str(temp / "blend-result.exr")
    assert bpy.ops.render.render(write_still=True) == {'FINISHED'}
    image = bpy.data.images.load(scene.render.filepath, check_existing=False)
    row = [4 * (16 * 32 + x) for x in columns]
    values = [tuple(image.pixels[index:index + 3]) for index in row]
    bpy.data.images.remove(image)
    return values


def diagnostic(scene, graph, surface, source, temp, columns=(9, 22)):
    original = surface.links[0].from_socket
    emission = graph.nodes.new('ShaderNodeEmission')
    graph.links.new(source, emission.inputs["Color"])
    graph.links.new(emission.outputs[0], surface)
    try:
        return pixels(scene, temp, columns)
    finally:
        graph.links.new(original, surface)
        graph.nodes.remove(emission)


def near(actual, expected, tolerance=0.025):
    assert len(actual) == len(expected)
    assert all(abs(a - b) < tolerance for a, b in zip(actual, expected)), (actual, expected)


def midpoint(base, result):
    return tuple((a + b) / 2 for a, b in zip(base, result, strict=True))


def unit(vector):
    length = sqrt(sum(value * value for value in vector))
    return tuple(value / length for value in vector)


def encode(vector):
    return tuple(value * 0.5 + 0.5 for value in vector)


def run(package, temp):
    addon = install(package)
    api = addon.layers
    scene, cube, plane = create_group_scene()
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '32'
    material = addon.materials.create_material(plane)
    target = addon.materials.create_material(cube)
    bpy.context.view_layer.objects.active = plane
    shader = addon.materials.editable_group(material)
    graph = material.node_tree
    surface = graph.get_output_node('ALL').inputs["Surface"]
    base_color = (0.25, 0.55, 0.8)
    upper_color = (0.2, 0.3, 0.5)
    shader.inputs["Base Color"].default_value = (*base_color, 1)
    shader.inputs["Roughness"].default_value = 0.4
    shader.inputs["Height"].default_value = 0.2
    tilt = (0.6, 0.0, 0.8)
    detail = (0.0, 0.6, 0.8)
    shader.inputs["Normal"].default_value = (*encode(tilt), 1)
    layer = api.edit(material, 'ADD')
    layer.label = "Masked finish"
    layer.inputs["Base Color"].default_value = (*upper_color, 1)
    api.set_channel_enabled(material, "Roughness", True)
    layer.inputs["Roughness"].default_value = 0.7
    api.set_channel_enabled(material, "Height", True)
    layer.inputs["Height"].default_value = 0.3
    api.set_channel_enabled(material, "Normal", True)
    layer.inputs["Normal"].default_value = (*encode(detail), 1)
    layer.inputs["Opacity"].default_value = 0.5
    assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
    mask = addon.masks.attached(layer, layer[api.LAYER_ID])
    image = temp / "blend-split.png"
    write_gray_png(image, [0] * 8 + [255] * 8)
    addon.masks.load_image(mask, "A", str(image))
    _, stack, error = api.inspect(material)
    assert not error
    layer_id = layer[api.LAYER_ID]

    expected_colors = {
        'MIX': upper_color,
        'MULTIPLY': (0.05, 0.165, 0.4),
        'ADD': (0.45, 0.85, 1.3),
        'SUBTRACT': (0.05, 0.25, 0.3),
        'SCREEN': (0.4, 0.685, 0.9),
        'OVERLAY': (0.10, 0.37, 0.8),
    }
    for selected, expected in expected_colors.items():
        assert bpy.ops.texture_studio.set_layer_blend(channel="Base Color", mode=selected) == {'FINISHED'}
        assert addon.masks.owns_opacity(mask, layer.inputs["Opacity"])
        assert layer[api.LAYER_ID] == layer_id and not api.inspect(material)[2]
        protected, coated = diagnostic(scene, graph, surface, stack.outputs["Base Color"], temp)
        near(protected, base_color)
        near(coated, midpoint(base_color, expected))
    try:
        api.set_blend(material, "Roughness", 'SCREEN')
    except ValueError:
        assert addon.blends.mode(layer.node_tree, "Roughness") == 'MIX'
    else:
        raise AssertionError("A color-only mode was accepted for Roughness")
    for selected, expected in (('MIX', 0.55), ('MULTIPLY', 0.34), ('ADD', 0.7), ('SUBTRACT', 0.2)):
        assert bpy.ops.texture_studio.set_layer_blend(channel="Roughness", mode=selected) == {'FINISHED'}
        protected, coated = diagnostic(scene, graph, surface, stack.outputs["Roughness"], temp)
        near(protected, (0.4,) * 3)
        near(coated, (expected,) * 3)

    protected, replaced = diagnostic(scene, graph, surface, stack.outputs["Normal"], temp)
    near(protected, encode(tilt))
    near(replaced, encode(unit(midpoint(tilt, detail))))
    assert bpy.ops.texture_studio.set_layer_blend(channel="Normal", mode='DETAIL') == {'FINISHED'}
    protected, combined = diagnostic(scene, graph, surface, stack.outputs["Normal"], temp)
    near(protected, encode(tilt))
    # Rotate detail with the same 3-4-5 rotation that takes neutral to tilt.
    reoriented = (0.48, 0.6, 0.64)
    near(combined, encode(unit(midpoint(tilt, reoriented))))
    assert bpy.ops.texture_studio.set_layer_blend(channel="Height", mode='ADD') == {'FINISHED'}
    protected, coated = diagnostic(scene, graph, surface, stack.outputs["Height"], temp)
    near(protected, (0.2,) * 3)
    near(coated, (0.35,) * 3)

    addon.masks.set_source(mask, "A", 'NOISE')
    addon.masks.source_nodes(mask, "A")[0].inputs["Scale"].default_value = 12.0
    mask.inputs["Opacity"].default_value = 1.0
    layer.inputs["Height"].default_value = 0.65
    pbr = shader.node_tree
    bump = next(node for node in pbr.nodes if node.type == 'BUMP')
    pbr_surface = next(node for node in pbr.nodes if node.type == 'GROUP_OUTPUT').inputs["Surface"]
    assert bump.inputs["Normal"].links[0].from_node.type == 'NORMAL_MAP'
    assert bump.inputs["Height"].links[0].from_socket.name == "Height"
    encoded = pbr.nodes.new('ShaderNodeVectorMath')
    encoded.operation = 'MULTIPLY_ADD'
    encoded.inputs[1].default_value = (0.5,) * 3
    encoded.inputs[2].default_value = (0.5,) * 3
    pbr.links.new(bump.outputs["Normal"], encoded.inputs[0])
    columns = tuple(range(8, 24))
    api.set_channel_enabled(material, "Height", False)
    flat = diagnostic(scene, pbr, pbr_surface, encoded.outputs["Vector"], temp, columns)
    api.set_channel_enabled(material, "Height", True)
    embossed = diagnostic(scene, pbr, pbr_surface, encoded.outputs["Vector"], temp, columns)

    def deviation(values):
        return max(abs(a - b) for one, two in zip(flat, values) for a, b in zip(one, two))

    # The production distance produces a subtle nudge. A stronger diagnostic
    # distance must accentuate it, independently of EXR quantization or sampling.
    distance = bump.inputs["Distance"]
    default_distance = distance.default_value
    distance.default_value = default_distance * 5
    stronger = diagnostic(scene, pbr, pbr_surface, encoded.outputs["Vector"], temp, columns)
    distance.default_value = default_distance
    assert deviation(embossed) > 0.004 and deviation(stronger) > 2 * deviation(embossed), (
        deviation(embossed), deviation(stronger),
    )
    pbr.nodes.remove(encoded)
    addon.masks.set_source(mask, "A", 'IMAGE')
    mask.inputs["Opacity"].default_value = 0.5
    layer.inputs["Height"].default_value = 0.3

    copied = api.copy_to_material(material, target)
    assert addon.blends.mode(copied.node_tree, "Normal") == 'DETAIL'
    assert addon.blends.mode(copied.node_tree, "Base Color") == 'OVERLAY'
    api.set_blend(target, "Base Color", 'SCREEN')
    assert addon.blends.mode(layer.node_tree, "Base Color") == 'OVERLAY'
    assert addon.blends.mode(copied.node_tree, "Base Color") == 'SCREEN'
    blend_file = temp / "channel-blends.blend"
    material_name = material.name
    assert bpy.ops.wm.save_as_mainfile(filepath=str(blend_file)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(blend_file), load_ui=False) == {'FINISHED'}
    scene = bpy.context.scene
    material = bpy.data.materials[material_name]
    _, stack, error = api.inspect(material)
    assert not error
    layer, = api.ordered(stack.node_tree)
    assert addon.blends.mode(layer.node_tree, "Normal") == 'DETAIL'
    assert addon.blends.mode(layer.node_tree, "Height") == 'ADD'
    addon_utils.disable(addon.__name__, default_set=True)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 2
    out = material.node_tree.get_output_node('ALL').inputs["Surface"]
    protected, combined = diagnostic(scene, material.node_tree, out, stack.outputs["Normal"], temp)
    near(protected, encode(tilt))
    near(combined, encode(unit(midpoint(tilt, reoriented))))
    print("COLOR_SCALAR_RNM_BUMP_MASK_COPY_REOPEN_OK", flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[sys.argv.index("--") + 1]), Path(os.environ["TMP"]))
