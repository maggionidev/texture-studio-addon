# SPDX-License-Identifier: GPL-3.0-or-later

"""Check automatic lower-layer caching and native rendering fallback."""

from array import array
import math
import os
from pathlib import Path
import sys
import time
import traceback

import bpy
from mathutils import Quaternion, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_blends import diagnostic
from verify_extension import capture_viewport, install
from verify_layer_groups import create_group_scene


def material_with_paths(extension, obj, count):
    api = extension.layers
    material = extension.materials.create_material(obj)
    base = api.edit(material, 'ADD')
    base.inputs["Base Color"].default_value = (.1, .25, .5, 1)
    api.set_channel_enabled(material, "Roughness", True)
    base.inputs["Roughness"].default_value = .37
    for index in range(count):
        assert bpy.ops.texture_studio.add_path() == {'FINISHED'}
        stack = api.inspect(material)[1]
        path = api.active(material, stack.node_tree)
        path.inputs["Width"].default_value = .48
        path.inputs["Base Color"].default_value = (.85, .14, .07, 1)
        points = [[-.8 + i * 1.6 / 40, index * .17 + .045 * math.sin(i * .36),
                   0, 0, 0, 1, False] for i in range(41)]
        extension.paths.update(path, points, [(Vector(p[:3]), Vector(p[3:6])) for p in points])
    active = api.edit(material, 'ADD')
    active.inputs["Opacity"].default_value = .19
    active.inputs["Base Color"].default_value = (.4, .9, .3, 1)
    return material, base, active


def background(package, temporary):
    extension = install(package)
    cache = extension.stack_cache
    api = extension.layers
    scene, _, obj = create_group_scene()
    bpy.context.view_layer.objects.active = obj
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    material, base, _ = material_with_paths(extension, obj, 1)
    paint = api.edit(material, 'ADD_PAINT', resolution=256, uv_name="UVMap", channel="Base Color")
    image = extension.painting.image_node(paint).image
    pixels = array('f', (.1, .65, .3, .45)) * (image.size[0] * image.size[1])
    image.pixels.foreach_set(pixels)
    image.update()
    assert image.is_dirty
    packed_before = bool(image.packed_file)
    active = api.edit(material, 'ADD')
    active.inputs["Opacity"].default_value = .19
    active.inputs["Base Color"].default_value = (.4, .9, .3, 1)
    _, stack, conflict = api.inspect(material)
    assert not conflict

    def render(channel):
        graph = material.node_tree
        surface = graph.get_output_node('ALL').inputs["Surface"]
        return diagnostic(scene, graph, surface, stack.outputs[channel], temporary, columns=(12, 16, 18))

    reference = {channel: render(channel) for channel in ("Base Color", "Roughness", "Normal")}
    prefix = cache.prefix_for(obj)
    assert prefix and len(prefix.ids.split("|")) == 4
    job = cache._start(prefix)
    try:
        assert job.process.wait(timeout=50) == 0, (Path(job.directory.name) / "worker.log").read_text()
        group = cache._finish(job, prefix)
    finally:
        job.directory.cleanup()
    assert image.is_dirty and bool(image.packed_file) == packed_before
    assert abs(image.pixels[1] - .65) < .01
    cache._attach(prefix, group)
    assert cache.status(material) and not api.inspect(material)[2]
    for channel, initial in reference.items():
        cached = render(channel)
        assert max(abs(x - y) for a, b in zip(initial, cached, strict=True)
                   for x, y in zip(a, b, strict=True)) < .025, (channel, initial, cached)
    active.inputs["Opacity"].default_value = .25
    assert cache.prefix_for(obj).key == prefix.key
    base.inputs["Roughness"].default_value = .6
    assert cache.prefix_for(obj).key != prefix.key
    api._select(material, stack.node_tree, base)
    assert not cache.status(material)
    assert cache.prefix_for(obj) is None
    api._select(material, stack.node_tree, active)
    base.inputs["Roughness"].default_value = .37
    assert cache.prefix_for(obj).key == prefix.key
    cache._attach(prefix, group)
    bpy.app.handlers.render_init.append(cache._render_begin)
    try:
        base.inputs["Roughness"].default_value = .61
        live = render("Roughness")
        assert all(abs(pixel[0] - .61) < .03 for pixel in live), live
        assert not cache.status(material)
    finally:
        bpy.app.handlers.render_init.remove(cache._render_begin)
        cache._render_end(None)
        base.inputs["Roughness"].default_value = .37
    cache._attach(prefix, group)

    bpy.app.handlers.save_pre.append(cache._save)
    try:
        path = temporary / "stack-live.blend"
        assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
        assert not cache.status(material)
        cache._release(group)
        assert bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False) == {'FINISHED'}
    finally:
        if cache._save in bpy.app.handlers.save_pre:
            bpy.app.handlers.save_pre.remove(cache._save)
    material = bpy.context.object.active_material
    _, stack, conflict = api.inspect(material)
    assert not conflict and len(api.ordered(stack.node_tree)) == 5
    assert not any(api.PREVIEW_PREFIX in node for node in stack.node_tree.nodes)
    tree = stack.node_tree
    selected = api.active(material, tree)
    assert selected is not None
    previous_id = selected[api.LAYER_ID]
    del material[api.ACTIVE_ID]
    assert api.active(material, tree)[api.LAYER_ID] == previous_id
    auxiliary = tree.nodes.new('ShaderNodeValue')
    new_layer = api.edit(material, 'ADD')
    index_before = getattr(material, api.ACTIVE_INDEX)
    assert api.active(material, tree) == new_layer
    tree.nodes.remove(auxiliary)
    assert getattr(material, api.ACTIVE_INDEX) == index_before - 1
    assert api.active(material, tree) == new_layer
    api._select(material, tree, api.ordered(tree)[0])
    assert api.active(material, tree) == api.ordered(tree)[0]
    print("STACK_CACHE_CHANNELS_INVALIDATION_AND_NATIVE_SAVE_OK", flush=True)
    print("LAYER_ID_SELECTION_SURVIVES_NODE_INDEX_SHIFT_OK", flush=True)


def graphical(package, screens):
    extension = install(package)
    cache = extension.stack_cache
    _, cube, obj = create_group_scene()
    cube.hide_set(True)
    bpy.context.view_layer.objects.active = obj
    window = bpy.context.window
    area = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    region = next(region for region in area.regions if region.type == 'WINDOW')
    space = area.spaces.active
    view = space.region_3d
    view.view_location = (0, 0, 0)
    view.view_rotation = Quaternion((1, 0, 0, 0))
    view.view_perspective = 'ORTHO'
    view.view_distance = 3.4
    space.show_region_ui = True
    space.overlay.show_overlays = False
    space.shading.type = 'MATERIAL'
    sidebar = next(region for region in area.regions if region.type == 'UI')
    material, base, active = material_with_paths(extension, obj, 4)
    material[cache.LIVE] = True
    deadline = time.monotonic() + 85

    def redraw():
        with bpy.context.temp_override(window=window, area=area, region=region):
            begin = time.perf_counter()
            bpy.ops.wm.redraw_timer(type='DRAW_WIN_SWAP', iterations=3)
            return time.perf_counter() - begin

    def steps():
        yield
        sidebar.active_panel_category = "Maggioni Texture Studio"
        for _ in range(30):
            yield
        redraw()
        active.inputs["Opacity"].default_value = .24
        before = redraw()
        for _ in range(8):
            yield
        capture_viewport(window, area, screens / "01-stack-live.png")
        assert bpy.ops.texture_studio.stack_cache_live() == {'FINISHED'}
        while not cache.status(material):
            assert time.monotonic() < deadline, "Automatic lower-layer cache did not complete"
            yield
        _, stack, _ = extension.layers.inspect(material)
        node = next(node for node in stack.node_tree.nodes if extension.layers.PREVIEW_PREFIX in node)
        first = node.node_tree
        for _ in range(25):
            yield
        active.inputs["Opacity"].default_value = .21
        after = redraw()
        active.inputs["Opacity"].default_value = .24
        for _ in range(8):
            yield
        assert node.node_tree == first
        assert cache._job is None
        print("STACK_CACHE_VIEWPORT_REDRAWS", round(before, 4), round(after, 4), flush=True)
        capture_viewport(window, area, screens / "02-stack-cached.png")
        base.inputs["Roughness"].default_value = .68
        while not cache.status(material) or cache._attached[2] != cache.prefix_for(obj).key:
            assert time.monotonic() < deadline, "Edited lower layer did not regenerate its cache"
            yield
        assert next(node for node in stack.node_tree.nodes if extension.layers.PREVIEW_PREFIX in node).node_tree != first
        assert bpy.ops.texture_studio.stack_cache_live() == {'FINISHED'}
        assert not cache.status(material)
        assert bpy.ops.texture_studio.stack_cache_live() == {'FINISHED'}
        for _ in range(12):
            yield
        assert cache.status(material) and cache._job is None
        count = len(extension.layers.ordered(stack.node_tree))
        assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
        order = extension.layers.ordered(stack.node_tree)
        assert len(order) == count + 1
        assert extension.layers.active(material, stack.node_tree) == order[-1]
        print("STACK_CACHE_AUTOMATIC_REBUILD_AND_REUSE_OK", flush=True)
        print("STACK_CACHE_LAYER_ADD_SELECTS_NEW_LAYER_OK", flush=True)
        bpy.ops.wm.quit_blender()

    trial = steps()

    def advance():
        try:
            next(trial)
            return .2
        except StopIteration:
            return None
        except Exception:
            traceback.print_exc()
            sys.stderr.flush()
            os._exit(1)

    bpy.app.timers.register(advance, first_interval=.25)


if __name__ == "__main__":
    args = [Path(arg) for arg in sys.argv[sys.argv.index("--") + 1:]]
    if bpy.app.background:
        background(args[0], Path(os.environ["TMP"]))
    else:
        args[1].mkdir(parents=True, exist_ok=True)
        graphical(*args)
