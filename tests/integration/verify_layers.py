# SPDX-License-Identifier: GPL-3.0-or-later

"""Check the saved layer graph and render observable changes through the actual shader."""

from math import isclose
import os
from pathlib import Path
import sys

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install


def verify_layer_chain(layers, stack):
    tree = stack.node_tree
    nodes = layers.ordered(tree)
    for source, target in layers._connections(tree, nodes):
        assert target.is_linked and target.links[0].from_socket == source
    return nodes


def sample(scene, output):
    scene.render.filepath = str(output / "layer_pixel.png")
    assert bpy.ops.render.render(write_still=True) == {'FINISHED'}
    image = bpy.data.images.load(scene.render.filepath)
    index = 4 * (16 * 32 + 16)
    pixel = tuple(image.pixels[index:index + 4])
    bpy.data.images.remove(image)
    return pixel


def run(package, temp):
    addon = install(package)
    layers = addon.layers
    scene = bpy.context.scene
    cube = bpy.context.object
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_layers(action='REMOVE') == {'FINISHED'}
    _, empty_stack, conflict = layers.inspect(cube.active_material)
    assert not conflict and not verify_layer_chain(layers, empty_stack)
    assert layers.active(cube.active_material, empty_stack.node_tree) is None

    for obj in scene.objects:
        obj.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=2)
    plane_name = bpy.context.object.name
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    material = bpy.context.object.active_material
    shader = addon.materials.editable_group(material)
    shader.inputs["Base Color"].default_value = (0, 0, 0, 1)
    shader.inputs["Roughness"].default_value = 0.23

    # A stage 03 material's input links take precedence over adding a stack.
    external = material.node_tree.nodes.new('ShaderNodeValue')
    material.node_tree.links.new(external.outputs[0], shader.inputs["AO"])
    assert layers.inspect(material)[2]
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'CANCELLED'}
    material.node_tree.links.remove(shader.inputs["AO"].links[0])

    for label, channel, value, opacity in (
        ("Red", "Emission", (0.85, 0, 0, 1), 1.0),
        ("Matte", "Roughness", 0.8, 1.0),
        ("Green", "Emission", (0, 0.85, 0, 1), 0.75),
    ):
        assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
        _, stack, conflict = layers.inspect(material)
        assert not conflict
        node = layers.active(material, stack.node_tree)
        node.label = label
        layers.set_channel_enabled(material, "Base Color", False)
        layers.set_channel_enabled(material, channel, True)
        node.inputs[channel].default_value = value
        node.inputs["Opacity"].default_value = opacity

    assert isclose(stack.inputs["Roughness"].default_value, 0.23, abs_tol=1e-6)
    assert tuple(stack.inputs["Base Color"].default_value) == (0, 0, 0, 1)
    nodes = verify_layer_chain(layers, stack)
    assert [node.label for node in nodes] == ["Red", "Matte", "Green"]
    links = [(link.as_pointer(), link.from_socket, link.to_socket) for link in stack.node_tree.links]
    nodes[-1].inputs["Opacity"].default_value = 0.7
    assert [(link.as_pointer(), link.from_socket, link.to_socket) for link in stack.node_tree.links] == links
    assert external in list(material.node_tree.nodes)

    # Reordering a manually rewired stack must leave the artist's links in place.
    target = nodes[-1].inputs["Under AO"]
    tree = stack.node_tree
    expected = target.links[0].from_socket
    tree.links.new(nodes[0].outputs["AO"], target)
    assert layers.inspect(material)[2]
    assert bpy.ops.texture_studio.edit_layers(action='DOWN') == {'CANCELLED'}
    assert target.links[0].from_socket == nodes[0].outputs["AO"]
    tree.links.new(expected, target)

    # A linked channel toggle contributes even when its fallback value is off.
    gate = nodes[-1].inputs["Use Metallic"]
    metallic = layers._stack_output(tree).inputs["Metallic"]
    assert not gate.default_value and metallic.links[0].from_node.type == 'GROUP_INPUT'
    driver = tree.nodes.new('ShaderNodeValue')
    driver.outputs[0].default_value = 1.0
    tree.links.new(driver.outputs[0], gate)
    assert layers.inspect(material)[2] == "Layer stack wiring changed."
    layers._sync(tree, nodes)
    assert layers.inspect(material)[2] is None
    assert metallic.links[0].from_node == nodes[-1] and gate.links[0].from_node == driver
    tree.nodes.remove(driver)
    assert layers.inspect(material)[2] == "Layer stack wiring changed."
    layers._sync(tree, nodes)
    assert layers.inspect(material)[2] is None
    assert metallic.links[0].from_node.type == 'GROUP_INPUT'

    bpy.ops.object.camera_add(location=(0, 0, 5))
    scene.camera = bpy.context.object
    scene.camera.rotation_euler = (0, 0, 0)
    scene.camera.data.type = 'ORTHO'
    scene.camera.data.ortho_scale = 3
    scene.render.resolution_x = 32
    scene.render.resolution_y = 32
    scene.render.resolution_percentage = 100
    scene.render.engine = 'BLENDER_EEVEE'
    scene.eevee.taa_render_samples = 4
    scene.view_settings.view_transform = 'Standard'
    bpy.context.view_layer.objects.active = scene.objects[plane_name]
    green = sample(scene, temp)
    assert green[1] > green[0] + 0.15, green
    assert bpy.ops.texture_studio.edit_layers(action='DOWN') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_layers(action='DOWN') == {'FINISHED'}
    nodes = verify_layer_chain(layers, stack)
    assert [node.label for node in nodes] == ["Green", "Red", "Matte"]
    red = sample(scene, temp)
    assert red[0] > red[1] + 0.5, red
    nodes[1].inputs["Visible"].default_value = False
    green_again = sample(scene, temp)
    assert green_again[1] > green_again[0] + 0.5, green_again

    source = nodes[0]
    assert bpy.ops.texture_studio.edit_layers(action='DUPLICATE') == {'FINISHED'}
    duplicate = layers.active(material, stack.node_tree)
    assert duplicate[layers.LAYER_ID] != source[layers.LAYER_ID]
    assert duplicate.inputs["Use Emission"].default_value
    assert duplicate.inputs["Opacity"].default_value == source.inputs["Opacity"].default_value
    assert bpy.ops.texture_studio.edit_layers(action='REMOVE') == {'FINISHED'}
    assert len(verify_layer_chain(layers, stack)) == 3

    ids = [node[layers.LAYER_ID] for node in layers.ordered(stack.node_tree)]
    baseline = [node.label for node in layers.ordered(stack.node_tree)]
    path = temp / "layers.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False) == {'FINISHED'}
    scene = bpy.context.scene
    shader, stack, conflict = layers.inspect(scene.objects[plane_name].active_material)
    assert shader and not conflict
    reopened = verify_layer_chain(layers, stack)
    assert [node[layers.LAYER_ID] for node in reopened] == ids
    assert [node.label for node in reopened] == baseline
    assert not reopened[1].inputs["Visible"].default_value
    addon_utils.disable(addon.__name__, default_set=True)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 2
    saved_color = sample(scene, temp)
    assert saved_color[1] > saved_color[0] + 0.5, saved_color
    print("FILL_LAYERS_RENDER_AND_PERSISTENCE_OK", flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[sys.argv.index("--") + 1]), Path(os.environ["TMP"]))
