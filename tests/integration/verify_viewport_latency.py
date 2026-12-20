# SPDX-License-Identifier: GPL-3.0-or-later

"""Measure the first visibly updated Material Preview frame in an isolated Blender."""

import json
import os
from pathlib import Path
import sys
from time import perf_counter
import traceback

import bpy
import gpu
from mathutils import Quaternion

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import capture_viewport, install


def samples(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        width, height = image.size
        return tuple(
            tuple(image.pixels[offset:offset + 3])
            for x in (0.39, 0.44, 0.49, 0.54, 0.59)
            for y in (0.45, 0.5, 0.55)
            for offset in (4 * (int(y * height) * width + int(x * width)),)
        )
    finally:
        bpy.data.images.remove(image)


def changed(current, previous):
    return sum(max(abs(a - b) for a, b in zip(pixel, old)) > 0.06
               for pixel, old in zip(current, previous)) >= 5


def colored(current):
    return sum(max(pixel) - min(pixel) > 0.14 for pixel in current) >= 8


def run(package, evidence):
    print("VIEWPORT_GPU", gpu.platform.backend_type_get(), gpu.platform.renderer_get(), flush=True)
    addon = install(package)
    api = addon.layers
    window = bpy.context.window_manager.windows[0]
    area = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    region = next(region for region in area.regions if region.type == 'WINDOW')
    view = area.spaces.active
    view.show_region_ui = False
    view.overlay.show_overlays = False
    view.region_3d.view_rotation = Quaternion((1.0, 0.0, 0.0, 0.0))
    view.region_3d.view_location = (0, 0, 0)
    view.region_3d.view_distance = 5.0
    view.region_3d.view_perspective = 'ORTHO'
    scene = bpy.context.scene
    scene.render.engine = 'BLENDER_EEVEE'
    scene.view_settings.view_transform = 'Standard'
    cube = scene.objects["Cube"]
    bpy.context.view_layer.objects.active = cube
    bevel = cube.modifiers.new("Rounded corners", 'BEVEL')
    bevel.width, bevel.segments = 0.36, 6
    bpy.ops.object.shade_smooth()
    material = addon.materials.create_material(cube)

    def operator(name, **kwargs):
        with bpy.context.temp_override(window=window, area=area, region=region):
            assert getattr(bpy.ops.texture_studio, name)(**kwargs) == {'FINISHED'}

    def add_layer():
        operator("edit_layers", action='ADD')
        return api.active(material, api.inspect(material)[1].node_tree)

    for index, settings in enumerate((
        {"Roughness": 0.65},
        {"Height": 1.0},
        {"Height": -2.0, "AO": 0.2, "Roughness": 0.58},
        {"Height": -2.0, "Metallic": 0.25, "Roughness": 0.45},
        {},
        {"Height": 0.0, "AO": 1.0, "Metallic": 0.2, "Roughness": 0.5},
    )):
        layer = add_layer()
        layer.inputs["Base Color"].default_value = (0.015, 0.10 + index * 0.02, 0.7, 1)
        for name, value in settings.items():
            if hasattr(api, "set_channel_enabled"):
                api.set_channel_enabled(material, name, True)
            else:
                layer.inputs[f"Use {name}"].default_value = True
            layer.inputs[name].default_value = value
        if "Height" in settings:
            operator("edit_mask", action='ADD')
            mask = addon.masks.attached(layer, layer[api.LAYER_ID])
            addon.masks.source_nodes(mask, "A")[0].inputs["Scale"].default_value = 5 + index

    def add_colored_layer():
        top = add_layer()
        top.inputs["Base Color"].default_value = (0.85, 0.025, 0.008, 1)

    def change_color():
        top = api.active(material, api.inspect(material)[1].node_tree)
        top.inputs["Base Color"].default_value = (0.02, 0.75, 0.08, 1)

    operations = iter((
        ("01-initial", lambda: setattr(view.shading, "type", 'MATERIAL')),
        ("02-add-layer", add_colored_layer),
        ("03-add-mask", lambda: operator("edit_mask", action='ADD')),
        ("04-hide-mask", lambda: operator("edit_mask", action='SOURCE', source='NONE', slot='A')),
        ("05-color-value", change_color),
    ))
    screenshot = Path(os.environ["TMP"]) / "viewport.png"
    metrics = {}
    last_frame = None

    def steps():
        nonlocal last_frame
        for name, action in operations:
            started = perf_counter()
            action()
            print("VIEWPORT_ACTION", name, round(perf_counter() - started, 3), flush=True)
            area.tag_redraw()
            first = True
            while True:
                yield 0.20
                capture_at = perf_counter()
                capture_viewport(window, area, screenshot)
                current = samples(screenshot)
                if first:
                    if last_frame is not None and not colored(current):
                        evidence.joinpath(name + "-pending.png").write_bytes(screenshot.read_bytes())
                    print("VIEWPORT_FIRST_POLL", name, round(capture_at - started, 3),
                          round(perf_counter() - capture_at, 3), colored(current), flush=True)
                    first = False
                if colored(current) and (last_frame is None or changed(current, last_frame)):
                    metrics[name] = round(capture_at - started, 2)
                    print("VIEWPORT_FRAME", name, metrics[name], flush=True)
                    evidence.joinpath(name + ".png").write_bytes(screenshot.read_bytes())
                    last_frame = current
                    break
                if capture_at - started > 40:
                    raise AssertionError(f"No updated colored frame for {name}: {current!r}")
                area.tag_redraw()
            yield 0.65
        print("VIEWPORT_LATENCY", json.dumps(metrics), flush=True)
        bpy.ops.wm.quit_blender()

    timer = steps()

    def advance():
        try:
            return next(timer, None)
        except Exception:
            traceback.print_exc()
            os._exit(1)

    bpy.app.timers.register(advance, first_interval=1.0)


if __name__ == "__main__":
    package, evidence = (Path(arg).resolve() for arg in sys.argv[sys.argv.index("--") + 1:])
    evidence.mkdir(parents=True, exist_ok=True)
    run(package, evidence)
