# SPDX-License-Identifier: GPL-3.0-or-later

"""Validate 06B2 with native shaders and a packed Cycles Base Color proof."""

import os
from pathlib import Path
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_blends import diagnostic
from verify_extension import install
from verify_layer_groups import create_group_scene
from verify_procedurals import difference, selected


def snapshot(scene, context):
    return (
        {item.name for item in bpy.data.scenes},
        {item.name for item in bpy.data.objects},
        {item.name for item in bpy.data.meshes},
        {item.name for item in bpy.data.materials},
        scene.render.engine,
        context.scene,
        context.object,
        tuple(context.selected_objects),
    )


def variation(samples):
    return max(color[0] for color in samples) - min(color[0] for color in samples)


def brick_fidelity(addon, scratch, evidence):
    context = bpy.context
    scene = context.scene
    cube = scene.objects["Cube"]
    scene.objects["Plane"].hide_render = True
    cube.hide_render = False
    context.view_layer.objects.active = cube
    material = cube.active_material
    edit = bpy.ops.texture_studio.edit_procedural
    assert edit(action='REMOVE_SECOND') == {'FINISHED'}
    assert edit(action='PATTERN', pattern='BRICK') == {'FINISHED'}
    _, _, source = selected(addon, material)
    tree = source.node_tree
    tree.nodes["Mapping"].inputs["Scale"].default_value = (1, 1, 1)
    tree.nodes["Mapping"].inputs["Location"].default_value = (0, 0, 0)
    brick = addon.procedural.triplanar.native(tree.nodes["Pattern"])
    assert brick.inputs["Scale"].default_value == 5
    ramp = tree.nodes["Color Ramp"].color_ramp
    ramp.elements[0].color = (0.17, 0.012, 0.09, 1)
    ramp.elements[1].color = (0.95, 0.72, 0.8, 1)
    scene.camera.location = (5, 0, 0)
    scene.camera.rotation_euler = Vector((-1, 0, 0)).to_track_quat('-Z', 'Y').to_euler()
    scene.render.resolution_x = scene.render.resolution_y = 240
    scene.eevee.taa_render_samples = 32
    light = scene.objects["Light"]
    light.location = (4, -1, 2)
    light.data.energy = 540

    def render(name):
        scene.render.filepath = str(scratch / "fidelity.exr")
        assert bpy.ops.render.render(write_still=True) == {'FINISHED'}
        image = bpy.data.images.load(scene.render.filepath, check_existing=False)
        try:
            samples = []
            for row in range(56, 184):
                start = 4 * (row * 240 + 56)
                samples.extend(image.pixels[start:start + 4 * 128])
        finally:
            bpy.data.images.remove(image)
        if evidence is not None:
            evidence.mkdir(parents=True, exist_ok=True)
            scene.render.image_settings.file_format = 'PNG'
            try:
                bpy.data.images["Render Result"].save_render(str(evidence / name), scene=scene)
            finally:
                scene.render.image_settings.file_format = 'OPEN_EXR'
                scene.render.image_settings.color_depth = '32'
        return samples

    reference = render("01-procedural.png")
    before = snapshot(scene, context)
    images = []
    for size in (256, 2048):
        assert bpy.ops.texture_studio.bake_proof(resolution=str(size)) == {'FINISHED'}
        image = material[addon.bake_proof.LAST_PROOF]
        assert tuple(image.size) == (size, size) and image.packed_file
        images.append(image)
    assert snapshot(scene, context) == before

    graph = material.node_tree
    color = addon.materials.editable_group(material).inputs["Base Color"]
    original = color.links[0].from_socket
    image_node = graph.nodes.new('ShaderNodeTexImage')
    graph.links.new(image_node.outputs["Color"], color)
    errors = []
    try:
        for image, name in zip(images, ("02-bake-256.png", "03-bake-2048.png"), strict=True):
            image_node.image = image
            pixels = render(name)
            errors.append(sum(abs(a - b) for i, (a, b) in enumerate(zip(pixels, reference, strict=True))
                              if i % 4 != 3) / (128 * 128 * 3))
    finally:
        graph.links.new(original, color)
        graph.nodes.remove(image_node)
    print(f"BRICK_BAKE_FIDELITY mean_abs_linear_rgb 256={errors[0]:.5f} 2048={errors[1]:.5f}", flush=True)
    assert errors[1] < 0.65 * errors[0] and errors[1] < 0.04, errors


def run(package, scratch, evidence=None):
    previous = package.with_name("texture_studio-0.7.2.zip")
    addon = install(previous if previous.is_file() else package)
    context = bpy.context
    scene, cube, plane = create_group_scene()
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    material = addon.materials.create_material(plane)
    context.view_layer.objects.active = plane
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    edit = bpy.ops.texture_studio.edit_procedural
    assert edit(action='PATTERN', pattern='GRADIENT') == {'FINISHED'}
    assert edit(action='SECOND_PATTERN', pattern='NOISE') == {'FINISHED'}
    assert edit(action='COMBINE', combination='MIX') == {'FINISHED'}
    stack, layer, source = selected(addon, material)
    key = layer[addon.layers.LAYER_ID]
    tree = source.node_tree
    addon.procedural.mix_inputs(tree)["Factor"].default_value = 0.2
    tree.nodes["Mapping"].inputs["Scale"].default_value = (0.5, 0.5, 0.5)
    tree.nodes["Mapping"].inputs["Location"].default_value = (0.5, 0.5, 0.5)

    if previous.is_file():
        file = scratch / "from-0.7.2.blend"
        assert bpy.ops.wm.save_as_mainfile(filepath=str(file)) == {'FINISHED'}
        addon = install(package)
        assert bpy.ops.wm.open_mainfile(filepath=str(file)) == {'FINISHED'}
        scene = bpy.context.scene
        cube, plane = scene.objects["Cube"], scene.objects["Plane"]
        material = plane.active_material
        stack, layer, source = selected(addon, material)
        tree = source.node_tree
        assert layer[addon.layers.LAYER_ID] == key
        assert tree.nodes[addon.procedural.SECOND_PATTERN]["pattern"] == 'NOISE'
        assert abs(addon.procedural.mix_inputs(tree)["Factor"].default_value - 0.2) < 0.001
        print("TRIPLANAR_UPGRADE_0_7_2_OK", flush=True)

    graph = material.node_tree
    surface = next(node for node in graph.nodes if node.type == 'OUTPUT_MATERIAL').inputs["Surface"]

    def render(output=None):
        return diagnostic(scene, graph, surface, output if output is not None else stack.outputs["Base Color"],
                          scratch, columns=(9, 12, 16, 19, 22))

    def camera_at(point):
        scene.camera.location = point
        scene.camera.rotation_euler = (-Vector(point)).to_track_quat('-Z', 'Y').to_euler()

    api = addon.procedural
    amount = api.mix_inputs(tree)["Factor"]
    amount.default_value = 0
    assert edit(action='PROJECTION', projection='Object') == {'FINISHED'}
    plane.hide_render = True
    cube.hide_render = False
    cube.data.materials.clear()
    cube.data.materials.append(material)
    camera_at((5, 0, 0))
    flat_side = render()
    camera_at((0, 0, 5))
    flat_top = render()
    assert variation(flat_side) < 0.015 and variation(flat_top) > 0.3
    assert edit(action='PROJECTION', projection='Triplanar') == {'FINISHED'}
    assert api.projection(tree) == "Triplanar"
    assert difference(render(), flat_top) < 0.02
    for axis in ((5, 0, 0), (0, 5, 0), (0, 0, 5)):
        camera_at(axis)
        assert variation(render()) > 0.3, axis

    second = tree.nodes[api.SECOND_PATTERN]
    samplers = [second.node_tree.nodes[name].node_tree for name in api.triplanar.SAMPLERS]
    assert len(set(samplers)) == 1
    external = samplers[0].nodes.new('ShaderNodeValue')
    assert edit(action='PROJECTION', projection='UV') == {'CANCELLED'}
    assert samplers[0].nodes.get(external.name) == external
    samplers[0].nodes.remove(external)
    inputs = api.triplanar.native(second).inputs
    assert inputs["Scale"].default_value == 5
    links = {link.as_pointer() for link in tree.links}
    inputs["Scale"].default_value = 7
    assert {link.as_pointer() for link in tree.links} == links
    assert edit(action='PROJECTION', projection='UV') == {'FINISHED'}
    assert tree.nodes[api.SECOND_PATTERN].inputs["Scale"].default_value == 7
    assert edit(action='PROJECTION', projection='Triplanar') == {'FINISHED'}
    for pattern in api.PATTERNS:
        assert edit(action='SECOND_PATTERN', pattern=pattern) == {'FINISHED'}
        assert api.triplanar.native(tree.nodes[api.SECOND_PATTERN]).bl_idname == api.PATTERNS[pattern][1]
    assert edit(action='SECOND_PATTERN', pattern='NOISE') == {'FINISHED'}
    addon.layers.edit(material, 'DUPLICATE')
    _, _, cloned = selected(addon, material)
    native = api.triplanar.native(cloned.node_tree.nodes[api.SECOND_PATTERN])
    native.inputs["Scale"].default_value = 20
    assert api.triplanar.native(tree.nodes[api.SECOND_PATTERN]).inputs["Scale"].default_value == 5
    addon.layers.edit(material, 'REMOVE')
    print("TRIPLANAR_AXIS_SAMPLING_COPY_AND_EDITS_OK", flush=True)

    # Bake the same triplanar material on the plane with its non-overlapping UV map.
    cube.hide_render = True
    plane.hide_render = False
    camera_at((0, 0, 5))
    amount.default_value = 0.25
    before = snapshot(scene, bpy.context)
    expected = render()
    links = {link.as_pointer() for link in graph.links}
    assert bpy.ops.texture_studio.bake_proof(resolution='128') == {'FINISHED'}
    assert snapshot(scene, bpy.context) == before
    assert {link.as_pointer() for link in graph.links} == links
    image = material[addon.bake_proof.LAST_PROOF]
    assert image.packed_file and tuple(image.size) == (128, 128)
    assert variance_across(image) > 0.15
    image_node = graph.nodes.new('ShaderNodeTexImage')
    image_node.image = image
    assert difference(render(image_node.outputs["Color"]), expected) < 0.04
    graph.nodes.remove(image_node)
    file = scratch / "baked-proof.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(file)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(file)) == {'FINISHED'}
    plane = bpy.context.scene.objects["Plane"]
    material = plane.active_material
    image = material[addon.bake_proof.LAST_PROOF]
    assert image.packed_file and variance_across(image) > 0.15
    assert api.projection(selected(addon, material)[2].node_tree) == "Triplanar"

    for uv in tuple(plane.data.uv_layers):
        plane.data.uv_layers.remove(uv)
    assert not plane.data.uv_layers
    before = snapshot(bpy.context.scene, bpy.context)
    assert bpy.ops.texture_studio.bake_proof(resolution='64') == {'CANCELLED'}
    assert snapshot(bpy.context.scene, bpy.context) == before
    assert material[addon.bake_proof.LAST_PROOF] == image
    print("BAKE_PROOF_COLOR_MATCH_PACK_REOPEN_AND_RESTORE_OK", flush=True)
    brick_fidelity(addon, scratch, evidence)


def variance_across(image):
    width, height = image.size
    start = 4 * width * (height // 2)
    row = image.pixels[start:start + 4 * width:4]
    return max(row) - min(row)


if __name__ == "__main__":
    paths = [Path(item) for item in sys.argv[sys.argv.index("--") + 1:]]
    run(paths[0], Path(os.environ["TMP"]), paths[1] if len(paths) > 1 else None)
