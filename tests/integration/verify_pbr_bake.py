# SPDX-License-Identifier: GPL-3.0-or-later

"""Verify the packaged PBR bake with known colors, coverage and material persistence."""

from math import cos, tau
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from unittest.mock import patch

import bmesh
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_layers import sample


def pixel(image, x=256, y=256):
    assert tuple(image.size) == (512, 512)
    offset = (y * 512 + x) * 4
    return image.pixels[offset:offset + 4]


def close(actual, expected):
    assert all(abs(a - b) < 0.015 for a, b in zip(actual, expected, strict=True)), (actual, expected)


def maps(material):
    return {node.label: node.image for node in material.node_tree.nodes if node.type == 'TEX_IMAGE'}


def compare_renders(scene, obj, baked, directory, evidence=None):
    source = obj.active_material
    for other in scene.objects:
        if other != obj:
            other.hide_render = True
    camera = bpy.data.cameras.new("Bake comparison")
    camera.type = 'ORTHO'
    camera.ortho_scale = 2
    scene.camera = bpy.data.objects.new(camera.name, camera)
    scene.collection.objects.link(scene.camera)
    scene.camera.location.z = 4
    light = bpy.data.lights.new("Bake comparison", 'AREA')
    light.energy = 200
    light_object = bpy.data.objects.new(light.name, light)
    scene.collection.objects.link(light_object)
    light_object.location.z = 3
    scene.render.resolution_x = scene.render.resolution_y = 32
    scene.render.resolution_percentage = 100
    scene.cycles.samples = 8
    for engine in ('BLENDER_EEVEE', 'CYCLES'):
        scene.render.engine = engine
        original = sample(scene, directory)
        if evidence is not None:
            evidence.mkdir(parents=True, exist_ok=True)
            (evidence / f"{engine}-original.png").write_bytes((directory / "layer_pixel.png").read_bytes())
        try:
            obj.active_material = baked
            result = sample(scene, directory)
            if evidence is not None:
                (evidence / f"{engine}-reimportado.png").write_bytes((directory / "layer_pixel.png").read_bytes())
        finally:
            obj.active_material = source
        assert max(original[:3]) > 0.1
        close(result, original)
        print("PBR_BAKE_RENDER_MATCH", engine, original, result, flush=True)


def verify_paint_bake(addon, directory):
    bpy.ops.mesh.primitive_plane_add()
    obj = bpy.context.object
    source = addon.materials.create_material(obj)
    addon.layers.edit(source, 'ADD_PAINT', resolution=256, uv_name=obj.data.uv_layers.active.name)
    _, stack, conflict = addon.layers.inspect(source)
    assert not conflict
    layer = addon.layers.active(source, stack.node_tree)
    paint = addon.painting.image_node(layer).image
    paint.pixels[:] = (0, 1, 0, 0.5) * (256 * 256)
    paint.update()
    layer.inputs["Opacity"].default_value = 0.5
    images_before = set(bpy.data.images)
    assert bpy.ops.texture_studio.bake_pbr(source='LAYER', resolution='512', samples=1, directory=directory,
                                          channels={"Base Color", "Alpha"}) == {'FINISHED'}
    images = maps(source[addon.bake_pbr.LAST_MATERIAL])
    close(pixel(images["Base Color"])[:3], (0, 1, 0))
    close(pixel(images["Alpha"])[:3], (0.25,) * 3)
    assert paint.alpha_mode == 'STRAIGHT'
    close(paint.pixels[:4], (0, 1, 0, 0.5))
    assert set(bpy.data.images) - images_before == set(images.values())

    addon.layers.edit(source, 'ADD')
    _, stack, conflict = addon.layers.inspect(source)
    assert not conflict
    layer = addon.layers.active(source, stack.node_tree)
    addon.layers.set_channel_enabled(source, "Normal", True)
    layer.inputs["Normal"].default_value = (0.8, 0.5, 0.9, 1)
    assert bpy.ops.texture_studio.bake_pbr(source='LAYER', resolution='512', samples=1, directory=directory,
                                          channels={"Normal"}) == {'FINISHED'}
    images = maps(source[addon.bake_pbr.LAST_MATERIAL])
    close(pixel(images["Normal"])[:3], (0.8, 0.5, 0.9))
    print("PBR_BAKE_ISOLATED_PAINT_AND_TANGENT_NORMAL_OK", flush=True)


def verify_baked_relief(addon, evidence):
    bpy.ops.mesh.primitive_plane_add()
    obj = bpy.context.object
    source = addon.materials.create_material(obj)
    layer = addon.layers.edit(source, 'ADD')
    height = bpy.data.images.new("Wave height", 512, 1, float_buffer=True, is_data=True)
    row = [0.5 + 0.5 * cos(tau * 4 * (x + 0.5) / 512) for x in range(512)]
    height.pixels[:] = [component for value in row for component in (value, value, value, 1)]
    height.update()
    addon.pbr_maps.add(layer, layer[addon.layers.LAYER_ID], {"Height": (height, 'NONE')})
    addon.layers.set_channel_enabled(source, "Height", True)

    with TemporaryDirectory() as directory:
        assert bpy.ops.texture_studio.bake_pbr(
            source='STACK', resolution='512', samples=1, directory=directory,
            channels={"Base Color", "Normal", "Height"},
        ) == {'FINISHED'}
        baked = source[addon.bake_pbr.LAST_MATERIAL]
        images = maps(baked)
        xs = range(48, 464, 16)
        heights = [pixel(images["Height"], x)[0] for x in xs]
        normals = [pixel(images["Normal"], x)[0] for x in xs]
        close(heights, [row[x] for x in xs])
        assert max(normals) - min(normals) > 0.1, normals
        baked_shader = next(node for node in baked.node_tree.nodes if node.type == 'GROUP')
        bump = next(node for node in baked_shader.node_tree.nodes if node.type == 'BUMP')
        assert bump.inputs["Strength"].default_value == 0
        scan = addon.pbr_files.scan(Path(directory))
        assert set(scan.channels) == {"Base Color", "Normal", "Height"} and not scan.review
        assert bpy.ops.texture_studio.import_pbr(
            filepath=directory, destination='MATERIAL', name="Relief round trip",
        ) == {'FINISHED'}
        imported = obj.active_material
        _, stack, conflict = addon.layers.inspect(imported)
        assert not conflict
        layer = addon.layers.active(imported, stack.node_tree)
        maps_node = addon.pbr_maps.attached(layer, layer[addon.layers.LAYER_ID])
        assert maps_node.inputs["Height Strength"].default_value == 0
        for name, values in (("Height", heights), ("Normal", normals)):
            file_name = scan.channels[name].entry.name
            reloaded = next(node.image for node in maps_node.node_tree.nodes
                            if node.type == 'TEX_IMAGE' and node.image.name == file_name)
            close([pixel(reloaded, x)[0] for x in xs], values)
        obj.active_material = source
        with TemporaryDirectory() as renders:
            compare_renders(bpy.context.scene, obj, imported, Path(renders), evidence)
        assert bpy.ops.texture_studio.import_pbr(
            filepath=directory, destination='LAYER', name="Relief overlay",
        ) == {'FINISHED'}
        assert obj.active_material == source
        _, stack, conflict = addon.layers.inspect(source)
        assert not conflict and len(addon.layers.ordered(stack.node_tree)) == 2
        layer = addon.layers.active(source, stack.node_tree)
        maps_node = addon.pbr_maps.attached(layer, layer[addon.layers.LAYER_ID])
        assert maps_node.inputs["Height Strength"].default_value == 0
        saved = Path(directory) / "relief.blend"
        assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
        assert bpy.ops.wm.open_mainfile(filepath=str(saved)) == {'FINISHED'}
        reopened = bpy.context.object.active_material
        _, stack, conflict = addon.layers.inspect(reopened)
        assert not conflict
        layer = addon.layers.active(reopened, stack.node_tree)
        maps_node = addon.pbr_maps.attached(layer, layer[addon.layers.LAYER_ID])
        assert maps_node.inputs["Height Strength"].default_value == 0
        textures = [node.image for node in maps_node.node_tree.nodes if node.type == 'TEX_IMAGE']
        assert len(textures) == 3 and all(image.packed_file for image in textures)
        print("PBR_BAKE_RELIEF_ROUND_TRIP_OK", flush=True)


def verify(package, evidence=None):
    addon = install(package)
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    bpy.ops.mesh.primitive_plane_add()
    obj = bpy.context.object
    source = addon.materials.create_material(obj)
    # A second material overlaps the UV island but occupies a separate set of faces.
    other = bpy.data.materials.new("Unrelated slot")
    obj.data.materials.append(other)
    mesh = bmesh.new()
    try:
        mesh.from_mesh(obj.data)
        copies = bmesh.ops.duplicate(mesh, geom=[*mesh.verts, *mesh.edges, *mesh.faces])["geom"]
        for element in copies:
            if isinstance(element, bmesh.types.BMFace):
                element.material_index = 1
            if isinstance(element, bmesh.types.BMVert):
                element.co.x += 3
        mesh.to_mesh(obj.data)
    finally:
        mesh.free()
    addon.layers.edit(source, 'ADD')
    _, stack, _ = addon.layers.inspect(source)
    bottom = addon.layers.active(source, stack.node_tree)
    bottom.inputs["Base Color"].default_value = (1, 0, 0, 1)
    addon.layers.edit(source, 'ADD')
    top = addon.layers.active(source, stack.node_tree)
    top.inputs["Base Color"].default_value = (0, 0, 1, 1)
    top.inputs["Opacity"].default_value = 0.5
    mask = addon.masks.add(top, top[addon.layers.LAYER_ID])
    pattern = bpy.data.images.new("Three coverage levels", 16, 16, alpha=False, float_buffer=True, is_data=True)
    row = [(0, 0, 0, 1)] * 5 + [(0.5, 0.5, 0.5, 1)] * 6 + [(1, 1, 1, 1)] * 5
    pattern.pixels[:] = [component for pixel_value in row * 16 for component in pixel_value]
    texture = next(node for node in mask.node_tree.nodes if node.get(addon.masks.ROLE) == "Image A")
    pattern.update()
    pattern.pack()
    texture.image = pattern
    addon.masks.set_source(mask, "A", 'IMAGE')
    texture.interpolation = 'Closest'

    with TemporaryDirectory() as directory:
        settings = dict(resolution='512', samples=1, margin=4, directory=directory)
        assert bpy.ops.texture_studio.bake_pbr(source='LAYER', prefix="layer", **settings) == {'FINISHED'}
        isolated = maps(source[addon.bake_pbr.LAST_MATERIAL])
        assert set(isolated) == set(addon.bake_pbr.CHANNELS)
        assert len(list(Path(directory).glob("layer_*.png"))) == 8
        for channel, image in isolated.items():
            assert image.packed_file and tuple(image.size) == (512, 512)
            assert (image.colorspace_settings.name == "Non-Color") == (channel not in {"Base Color", "Emission"})
        for x, coverage in [(64, 0), (256, 0.25), (448, 0.5)]:
            close(pixel(isolated["Base Color"], x)[:3], (0, 0, 1))
            close(pixel(isolated["Alpha"], x)[:3], (coverage,) * 3)
        close(pixel(isolated["Normal"])[:3], (0.5, 0.5, 1))

        assert bpy.ops.texture_studio.bake_pbr(source='STACK', prefix="stack", format='OPEN_EXR',
                                               exr_depth='32', **settings) == {'FINISHED'}
        result = source[addon.bake_pbr.LAST_MATERIAL]
        composed = maps(result)
        for x, weight in [(64, 0), (256, 0.25), (448, 0.5)]:
            close(pixel(composed["Base Color"], x)[:3], (1 - weight, 0, weight))
        close(pixel(composed["Roughness"])[:3], (0.5,) * 3)
        assert obj.active_material == source and bpy.context.scene == scene
        assert addon.layers.inspect(source)[2] is None
        assert len(bpy.data.scenes) == 1
        engine = scene.render.engine
        uv = obj.data.uv_layers.active
        previous = uv.uv[0].vector.copy()
        uv.uv[0].vector = (2, 2)
        try:
            bpy.ops.texture_studio.bake_pbr(source='STACK', prefix="invalid", **settings)
        except RuntimeError as error:
            assert "0–1 tile" in str(error), error
        else:
            raise AssertionError("invalid UV accepted")
        uv.uv[0].vector = previous
        assert not list(Path(directory).glob("invalid_*"))
        assert obj.active_material == source and source[addon.bake_pbr.LAST_MATERIAL] == result
        assert len(bpy.data.scenes) == 1 and scene.render.engine == engine
        route = addon.bake_pbr._route

        def fail_second_map(tree, shader, emission, channel):
            if channel == "Alpha":
                raise RuntimeError("Injected failure after the first map")
            route(tree, shader, emission, channel)

        collections = (bpy.data.images, bpy.data.materials, bpy.data.node_groups, bpy.data.meshes, bpy.data.scenes)
        before = tuple(len(collection) for collection in collections)
        with patch.object(addon.bake_pbr, "_route", fail_second_map):
            try:
                bpy.ops.texture_studio.bake_pbr(source='LAYER', prefix="rollback",
                                                channels={"Base Color", "Alpha"}, **settings)
            except RuntimeError as error:
                assert "Injected failure" in str(error), error
            else:
                raise AssertionError("the injected failure did not stop the bake")
        assert tuple(len(collection) for collection in collections) == before
        assert not list(Path(directory).glob("rollback_*"))
        assert source[addon.bake_pbr.LAST_MATERIAL] == result and obj.active_material == source
        compare_renders(scene, obj, result, Path(directory))

        path = Path(directory) / "bake.blend"
        assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
        assert bpy.ops.wm.open_mainfile(filepath=str(path)) == {'FINISHED'}
        reopened = bpy.context.object.active_material[addon.bake_pbr.LAST_MATERIAL]
        assert all(image.packed_file for image in maps(reopened).values())
        close(pixel(maps(reopened)["Base Color"])[:3], (0.75, 0, 0.25))
    with TemporaryDirectory() as directory:
        verify_paint_bake(addon, directory)
    verify_baked_relief(addon, evidence)
    print("PBR_BAKE_OK", flush=True)


if __name__ == "__main__":
    package, *evidence = map(Path, sys.argv[sys.argv.index("--") + 1:])
    verify(package, *evidence)
