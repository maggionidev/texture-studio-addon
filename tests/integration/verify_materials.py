# SPDX-License-Identifier: GPL-3.0-or-later

"""Check PBR channels, slot preservation, native rendering and .blend persistence."""

from math import isclose
import os
from pathlib import Path
import sys

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install, make_fixture


def assert_channels(group, values):
    for name, expected in values.items():
        value = group.inputs[name].default_value
        if isinstance(expected, tuple):
            assert all(isclose(a, b, abs_tol=1e-6) for a, b in zip(value, expected, strict=True)), name
        else:
            assert isclose(value, expected, abs_tol=1e-6), name


def set_active(obj):
    bpy.context.view_layer.objects.active = obj


def verify_graph(group):
    nodes = {node.type: node for node in group.node_tree.nodes}
    shader = nodes['BSDF_PRINCIPLED']
    assert shader.inputs["Base Color"].links[0].from_node.type == 'MIX_RGB'
    assert nodes['MIX_RGB'].inputs[2].links[0].from_socket.name == "AO"
    assert nodes['BUMP'].inputs["Height"].links[0].from_socket.name == "Height"
    assert nodes['BUMP'].inputs["Normal"].links[0].from_node.type == 'NORMAL_MAP'
    assert nodes['NORMAL_MAP'].inputs["Color"].links[0].from_socket.name == "Normal"
    assert shader.inputs["Normal"].links[0].from_node.type == 'BUMP'
    for name in ("Roughness", "Metallic", "Emission Strength", "Alpha"):
        assert shader.inputs[name].links[0].from_socket.name == name
    assert shader.inputs["Emission Color"].links[0].from_socket.name == "Emission"
    assert nodes['GROUP_OUTPUT'].inputs["Surface"].links[0].from_node == shader


def verify_renders(scene, group, output):
    values = {"Base Color": (0.0, 0.0, 0.0, 1.0), "Metallic": 0.0,
              "Emission": (0.02, 0.35, 0.95, 1.0), "Emission Strength": 1.0, "Alpha": 1.0}
    for name, value in values.items():
        group.inputs[name].default_value = value
    bpy.ops.object.camera_add(location=(0, 0, 5))
    scene.camera = bpy.context.object
    scene.camera.rotation_euler = (0, 0, 0)
    scene.camera.data.type = 'ORTHO'
    scene.camera.data.ortho_scale = 3
    scene.render.film_transparent = True
    scene.render.resolution_x = 32
    scene.render.resolution_y = 32
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 2
    scene.eevee.taa_render_samples = 8
    for engine in ('BLENDER_EEVEE', 'CYCLES'):
        scene.render.engine = engine
        scene.render.filepath = str(output / f"{engine}.png")
        for alpha in (1.0, 0.0):
            group.inputs["Alpha"].default_value = alpha
            assert bpy.ops.render.render(write_still=True) == {'FINISHED'}
            image = bpy.data.images.load(scene.render.filepath)
            center = 4 * (16 * 32 + 16)
            pixel = tuple(image.pixels[center:center + 4])
            bpy.data.images.remove(image)
            if alpha:
                assert pixel[3] > 0.95 and pixel[2] > pixel[0] + 0.4, (engine, pixel)
            else:
                assert pixel[3] < 0.05, (engine, pixel)
        print(f"PBR_RENDER_OK {engine}", flush=True)


def run(package, temp):
    make_fixture()
    module = install(package)
    api = module.materials
    scene = bpy.context.scene
    cube, sphere, plane, cylinder = (scene.objects[name] for name in ("Cube", "Sphere", "Plane", "Cylinder"))
    old = cube.active_material
    old_name = old.name
    old_mesh = cube.data
    old_links = tuple((link.from_node.type, link.to_node.type) for link in old.node_tree.links)
    second = bpy.data.materials.new("Second slot")
    cube.data.materials.append(second)
    secondary_index = len(cube.material_slots) - 1
    cube.data.polygons[0].material_index = secondary_index

    other = cube.copy()
    scene.collection.objects.link(other)
    other.hide_render = True
    set_active(cube)
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    assert not bpy.ops.texture_studio.create_material.poll()
    mat = cube.active_material
    graph = api.editable_group(mat)
    verify_graph(graph)
    assert cube.data == other.data == old_mesh and other.active_material == old
    assert cube.data.materials[0] == old and cube.material_slots[0].link == 'OBJECT'
    assert cube.material_slots[secondary_index].material == second
    assert cube.data.polygons[0].material_index == secondary_index
    assert tuple((link.from_node.type, link.to_node.type) for link in old.node_tree.links) == old_links

    values = {"Base Color": (0.15, 0.45, 0.75, 1.0), "Roughness": 0.32, "Metallic": 0.53,
              "Normal": (0.65, 0.43, 0.94, 1.0), "Height": 0.24, "AO": 0.66,
              "Emission": (0.03, 0.02, 0.01, 1.0), "Emission Strength": 1.6, "Alpha": 0.72}
    external = mat.node_tree.nodes.new('ShaderNodeValue')
    output = mat.node_tree.get_output_node('ALL')
    surface = output.inputs["Surface"]
    mat.node_tree.links.remove(surface.links[0])
    assert api.editable_group(mat) is None
    mat.node_tree.links.new(graph.outputs["Surface"], surface)
    for name, value in values.items():
        graph.inputs[name].default_value = value
    assert api.editable_group(mat) == graph and external in list(mat.node_tree.nodes)
    assert_channels(graph, values)

    previous_override = bpy.data.materials.new("Original object override")
    cylinder.material_slots[0].link = 'OBJECT'
    cylinder.material_slots[0].material = previous_override
    set_active(cylinder)
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}

    assert not sphere.material_slots
    empty_peer = sphere.copy()
    scene.collection.objects.link(empty_peer)
    empty_peer.hide_render = True
    set_active(sphere)
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    assert sphere.data != empty_peer.data and not empty_peer.material_slots
    assert not bpy.ops.texture_studio.create_material.poll()
    assert sphere.active_material[api.ID_KEY] != mat[api.ID_KEY]

    ids = mat[api.ID_KEY], graph.node_tree[api.ID_KEY]
    mat.name = "Renamed PBR"
    graph.node_tree.name = "Renamed shader group"
    saved = temp / "pbr-persistence.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=False) == {'FINISHED'}
    scene = bpy.context.scene
    cube, sphere, plane, cylinder = (scene.objects[name] for name in ("Cube", "Sphere", "Plane", "Cylinder"))
    reopened = cube.active_material
    graph = api.editable_group(reopened)
    assert (reopened[api.ID_KEY], graph.node_tree[api.ID_KEY]) == ids
    assert_channels(graph, values)
    verify_graph(graph)
    assert any(node.type == 'VALUE' for node in reopened.node_tree.nodes)
    set_active(cylinder)
    assert bpy.ops.texture_studio.restore_material() == {'FINISHED'}
    assert cylinder.active_material.name == "Original object override"
    assert cylinder.material_slots[0].link == 'OBJECT'
    set_active(cube)
    assert bpy.ops.texture_studio.restore_material() == {'FINISHED'}
    assert cube.material_slots[0].link == 'DATA' and cube.active_material.name == old_name
    assert cube.active_material == cube.data.materials[0]
    set_active(sphere)
    assert bpy.ops.texture_studio.restore_material() == {'FINISHED'}
    assert not sphere.material_slots
    print("PBR_PERSISTENCE_AND_RESTORE_OK", flush=True)

    # Render only the managed plane, with the add-on disabled.
    for obj in scene.objects:
        obj.hide_render = obj != plane
    plane.location = (0, 0, 0)
    set_active(plane)
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    graph = api.editable_group(plane.active_material)
    addon_utils.disable(module.__name__, default_set=True)
    verify_renders(scene, graph, temp)


if __name__ == "__main__":
    package = Path(sys.argv[sys.argv.index("--") + 1])
    run(package, Path(os.environ["TMP"]))
