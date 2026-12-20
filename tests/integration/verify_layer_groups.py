# SPDX-License-Identifier: GPL-3.0-or-later

"""Exercise grouped composition and independent transfer between native materials."""

import os
from pathlib import Path
import sys

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_layers import sample, verify_layer_chain


def select(material, api, node):
    setattr(material, api.ACTIVE_INDEX, node.id_data.nodes.find(node.name))


def create_group_scene():
    scene = bpy.context.scene
    cube = bpy.context.object
    cube.hide_render = True
    bpy.ops.mesh.primitive_plane_add(size=2)
    plane = bpy.context.object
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
    next(node for node in scene.world.node_tree.nodes if node.type == 'BACKGROUND').inputs["Strength"].default_value = 0
    return scene, cube, plane


def add_fill(api, material, label, emission):
    fill = api.edit(material, 'ADD')
    fill.label = label
    api.set_channel_enabled(material, "Base Color", False)
    api.set_channel_enabled(material, "Emission", True)
    fill.inputs["Emission"].default_value = emission
    return fill


def run(package, temp):
    addon = install(package)
    api = addon.layers
    scene, cube, plane = create_group_scene()
    source = addon.materials.create_material(plane)
    target = addon.materials.create_material(cube)
    shader = addon.materials.editable_group(source)
    shader.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    shader.inputs["Emission"].default_value = (0.0, 0.0, 0.8, 1.0)
    target_shader = addon.materials.editable_group(target)
    target_shader.inputs["Roughness"].default_value = 0.125
    existing = add_fill(api, target, "Target native layer", (0.1, 0.0, 0.0, 1.0))

    group = api.edit(source, 'ADD_GROUP')
    group.label = "Paint"
    group.inputs["Opacity"].default_value = 0.5
    red = add_fill(api, source, "Red underneath", (0.8, 0.0, 0.0, 1.0))
    green = add_fill(api, source, "Green on top", (0.0, 0.8, 0.0, 1.0))
    assert api.parent_id(red) == api.parent_id(green) == group[api.LAYER_ID]
    _, stack, conflict = api.inspect(source)
    assert not conflict
    assert verify_layer_chain(api, stack) == [red, green, group]

    mixed = sample(scene, temp)
    assert min(mixed[1:3]) > 0.55 and min(mixed[1:3]) - mixed[0] > 0.45, mixed
    assert abs(mixed[1] - mixed[2]) < 0.08, mixed
    group.inputs["Visible"].default_value = False
    hidden = sample(scene, temp)
    assert hidden[2] > 0.75 and hidden[2] - max(hidden[:2]) > 0.55, hidden
    group.inputs["Visible"].default_value = True
    assert green.inputs["Visible"].default_value and red.inputs["Visible"].default_value

    select(source, api, green)
    bpy.context.view_layer.objects.active = plane
    assert bpy.ops.texture_studio.edit_layers(action='REPARENT', destination="") == {'FINISHED'}
    assert not api.parent_id(green)
    assert verify_layer_chain(api, stack) == [red, group, green]
    assert bpy.ops.texture_studio.edit_layers(action='REPARENT', destination=group[api.LAYER_ID]) == {'FINISHED'}
    assert verify_layer_chain(api, stack) == [red, green, group]

    select(source, api, group)
    duplicate = api.edit(source, 'DUPLICATE')
    copies = [node for node in api.ordered(stack.node_tree) if api.parent_id(node) == duplicate[api.LAYER_ID]]
    assert len(copies) == 2
    assert {entry[api.LAYER_ID] for entry in copies}.isdisjoint({red[api.LAYER_ID], green[api.LAYER_ID]})
    assert duplicate.inputs["Opacity"].default_value == 0.5
    api.edit(source, 'DOWN')
    assert api.ordered(stack.node_tree) == [*copies, duplicate, red, green, group]
    api.edit(source, 'REMOVE')
    assert api.ordered(stack.node_tree) == [*copies, red, green, group]
    for entry in copies:
        assert not api.parent_id(entry)
        select(source, api, entry)
        api.edit(source, 'REMOVE')

    output = stack.node_tree.nodes.new('ShaderNodeRGB')
    stack.node_tree.links.new(output.outputs[0], green.inputs["Emission"])
    select(source, api, group)
    _, target_stack, _ = api.inspect(target)
    assert bpy.ops.texture_studio.copy_layer_to_material(target=target.name) == {'CANCELLED'}
    assert green.inputs["Emission"].links[0].from_node == output
    assert api.ordered(target_stack.node_tree) == [existing]
    stack.node_tree.links.remove(green.inputs["Emission"].links[0])
    assert bpy.ops.texture_studio.copy_layer_to_material(target=target.name) == {'FINISHED'}
    appended = api.ordered(target_stack.node_tree)
    copy = appended[-1]
    assert appended[0] == existing and len(appended) == 4 and api.is_group(copy)
    assert target_stack.inputs["Roughness"].default_value == 0.125
    assert copy.inputs["Opacity"].default_value == 0.5
    assert [entry.label for entry in appended[1:3]] == [red.label, green.label]
    assert all(api.parent_id(entry) == copy[api.LAYER_ID] for entry in appended[1:3])
    assert {entry[api.LAYER_ID] for entry in appended}.isdisjoint(
        {entry[api.LAYER_ID] for entry in api.ordered(stack.node_tree)}
    )
    appended[2].inputs["Emission"].default_value = (0.0, 0.0, 0.9, 1.0)
    assert green.inputs["Emission"].default_value[1] > 0.79
    select(source, api, green)
    single = api.copy_to_material(source, target)
    assert not api.parent_id(single) and not api.is_group(single)
    assert verify_layer_chain(api, target_stack)[-1] == single

    expected = [(node[api.LAYER_ID], api.parent_id(node)) for node in api.ordered(stack.node_tree)]
    names = source.name, target.name
    path = temp / "groups.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False) == {'FINISHED'}
    _, reopened, conflict = api.inspect(bpy.data.materials[names[0]])
    assert not conflict
    assert [(node[api.LAYER_ID], api.parent_id(node))
            for node in verify_layer_chain(api, reopened)] == expected
    _, copied, conflict = api.inspect(bpy.data.materials[names[1]])
    assert not conflict and len(verify_layer_chain(api, copied)) == 5

    addon_utils.disable(addon.__name__, default_set=True)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 2
    reopened_color = sample(scene, temp)
    assert min(reopened_color[1:3]) - reopened_color[0] > 0.45, reopened_color
    assert abs(reopened_color[1] - reopened_color[2]) < 0.08, reopened_color
    print("LAYER_GROUP_COMPOSITION_AND_COPY_OK", flush=True)


if __name__ == "__main__":
    run(Path(sys.argv[sys.argv.index("--") + 1]), Path(os.environ["TMP"]))
