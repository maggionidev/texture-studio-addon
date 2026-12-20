# SPDX-License-Identifier: GPL-3.0-or-later

"""Measure painted PBR channels and exercise native paint targets in Blender."""

from array import array
import os
from pathlib import Path
import sys
import traceback

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_blends import diagnostic, near
from verify_extension import install
from verify_layer_groups import create_group_scene
from verify_painting import coverage, region, stroke
from verify_workspace import capture


def targets(addon, material):
    _, stack, conflict = addon.layers.inspect(material)
    assert stack and not conflict, conflict
    layer = addon.layers.active(material, stack.node_tree)
    image = addon.painting.image_node(layer).image
    return stack, layer, image


def split_image(image, color):
    width, height = image.size
    # Leave RGB in erased pixels to test that alpha gates the whole contribution.
    row = array('f', (*color, 0.0)) * (width // 2) + array('f', (*color, 1.0)) * (width // 2)
    image.pixels.foreach_set(row * height)
    image.update()


def channels(package, tmp):
    addon = install(package)
    scene, cube, plane = create_group_scene()
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_mode = 'RGBA'
    scene.render.image_settings.color_depth = '32'
    material = addon.materials.create_material(plane)
    bpy.context.view_layer.objects.active = plane
    graph = material.node_tree
    surface = graph.get_output_node('ALL').inputs["Surface"]
    normal = (0.5, 0.5, 1.0)
    inputs = (
        ("Roughness", .5, (.25,) * 3, (.25,) * 3),
        ("Metallic", 0., (.75,) * 3, (.75,) * 3),
        ("Height", 0., (.6,) * 3, (.6,) * 3),
        ("AO", 1., (.25,) * 3, (.25,) * 3),
        ("Emission", (0., 0., 0.), (1., 0., 0.), (1., 0., 0.)),
        ("Emission Strength", 1., (.5,) * 3, (2.,) * 3),
        ("Alpha", 1., (.25,) * 3, (.25,) * 3),
        ("Normal", normal, (.8, .5, .9), (.8, .5, .9)),
    )
    render_uv = next(uv for uv in plane.data.uv_layers if uv.active_render)
    alternate = plane.data.uv_layers.new(name="Alternate")
    plane.data.uv_layers.active = alternate
    for name, default, color, expected in inputs:
        assert bpy.ops.texture_studio.add_paint_layer(channel=name, resolution='256') == {'FINISHED'}
        stack, layer, image = targets(addon, material)
        assert addon.painting.channel(layer) == name
        assert [channel for channel in addon.layers.CHANNEL_NAMES if layer.inputs[f"Use {channel}"].default_value] == [name]
        assert material.texture_paint_images[material.paint_active_slot] == image
        uv = material.texture_paint_slots[material.paint_active_slot].uv_layer
        assert uv == (render_uv.name if name == "Normal" else alternate.name)
        assert image.colorspace_settings.name == ('sRGB' if name == "Emission" else 'Non-Color')
        assert coverage(image) == 0
        assert bpy.ops.texture_studio.paint_layer(action='EXIT') == {'FINISHED'}
        if name == "Emission Strength":
            layer.inputs[name].default_value = 4
        split_image(image, color)
        off, on = diagnostic(scene, graph, surface, stack.outputs[name], tmp)
        near(off, (default,) * 3 if isinstance(default, float) else default)
        near(on, expected)
        if name == "Roughness":
            for mode, number in (('ADD', .75), ('MULTIPLY', .125), ('SUBTRACT', .25), ('MIX', .25)):
                assert bpy.ops.texture_studio.set_layer_blend(channel=name, mode=mode) == {'FINISHED'}
                near(diagnostic(scene, graph, surface, stack.outputs[name], tmp)[1], (number,) * 3)
        elif name == "Normal":
            assert bpy.ops.texture_studio.set_layer_blend(channel=name, mode='DETAIL') == {'FINISHED'}
            near(diagnostic(scene, graph, surface, stack.outputs[name], tmp)[1], expected)
        print(f"PAINT_CHANNEL_MEASURED {name}", flush=True)
    untouched = diagnostic(scene, graph, surface, stack.outputs["Base Color"], tmp)
    assert all(max(abs(value - .8) for value in pixel) < .03 for pixel in untouched), untouched

    layer_count = len(addon.layers.ordered(stack.node_tree))
    path = tmp / "pbr-paint.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path)) == {'FINISHED'}
    material = bpy.context.object.active_material
    stack, _, _ = targets(addon, material)
    order = addon.layers.ordered(stack.node_tree)
    assert len(order) == layer_count
    for paint_layer in order:
        image = addon.painting.image_node(paint_layer).image
        assert image.packed_file and coverage(image) > 0
    assert bpy.ops.texture_studio.edit_layers(action='DUPLICATE') == {'FINISHED'}
    _, copy, image = targets(addon, material)
    assert addon.painting.channel(copy) == "Normal"
    assert image != addon.painting.image_node(order[-1]).image
    for primitive in (bpy.ops.mesh.primitive_uv_sphere_add, bpy.ops.mesh.primitive_cylinder_add):
        assert primitive() == {'FINISHED'}
        assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
        assert bpy.ops.texture_studio.add_paint_layer(channel="Roughness", resolution='256') == {'FINISHED'}
        assert bpy.ops.texture_studio.paint_layer(action='EXIT') == {'FINISHED'}
    print("PAINT_PBR_CHANNELS_NUMERIC_COPY_AND_REOPEN_OK", flush=True)


def pixel_color_at_stroke(image):
    pixels = array('f', [0]) * len(image.pixels)
    image.pixels.foreach_get(pixels)
    index = max(range(3, len(pixels), 4), key=pixels.__getitem__)
    assert pixels[index] > .85
    return tuple(pixels[index - 3:index])


def workflow(package, screenshots):
    addon = install(package)
    window = bpy.context.window
    conventional = window.workspace
    cube = bpy.context.object
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    material = cube.active_material
    shader = addon.materials.editable_group(material)
    shader.inputs["Base Color"].default_value = (.05, .25, .75, 1)
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(5):
        yield
    studio = window.workspace
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    view.spaces.active.show_region_ui = True
    view.spaces.active.overlay.show_overlays = False
    with bpy.context.temp_override(window=window, area=view, region=region(view)):
        assert bpy.ops.view3d.view_axis(type='FRONT') == {'FINISHED'}
        assert bpy.ops.view3d.view_selected(use_all_regions=False) == {'FINISHED'}
    yield
    sidebar = region(view, 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    for _ in range(6):
        yield
    capture(window, screenshots / "01-before-channel.png")
    with bpy.context.temp_override(window=window, area=inspector, region=region(inspector)):
        assert bpy.ops.texture_studio.add_paint_layer(channel="AO", resolution='256') == {'FINISHED'}
    stack, ao, image = targets(addon, material)
    paint = bpy.context.tool_settings.image_paint
    brush = paint.brush
    brush.blend = 'MIX'
    for name, value in (("color", (0., 0., 0.)), ("size", 45), ("strength", 1.)):
        settings = paint.unified_paint_settings if getattr(brush, f"use_unified_{name}") else brush
        setattr(settings, name, value)
    for _ in range(8):
        yield
    yield from stroke(window, view)
    black_alpha = coverage(image)
    assert black_alpha > 10 and material.texture_paint_images[material.paint_active_slot] == image
    near(pixel_color_at_stroke(image), (0., 0., 0.))
    capture(window, screenshots / "02-ao-painted.png")
    brush.blend = 'ERASE_ALPHA'
    yield from stroke(window, view)
    erased = coverage(image)
    assert erased < black_alpha * .9
    capture(window, screenshots / "03-ao-erased.png")

    with bpy.context.temp_override(window=window, area=view, region=sidebar):
        assert bpy.ops.texture_studio.add_paint_layer(channel="Normal", resolution='256') == {'FINISHED'}
        assert bpy.ops.texture_studio.paint_layer(action='FLAT_NORMAL') == {'FINISHED'}
    _, normal_layer, normal = targets(addon, material)
    assert normal != image
    for _ in range(5):
        yield
    yield from stroke(window, view, x_offset=25)
    near(pixel_color_at_stroke(normal), (.5, .5, 1.), tolerance=.014)
    assert coverage(image) == erased
    capture(window, screenshots / "04-normal-target.png")

    with bpy.context.temp_override(window=window, area=inspector, region=region(inspector)):
        setattr(material, addon.layers.ACTIVE_INDEX, stack.node_tree.nodes.find(ao.name))
    for _ in range(5):
        yield
    assert material.texture_paint_images[material.paint_active_slot] == image
    with bpy.context.temp_override(window=window, area=view, region=sidebar):
        setattr(material, addon.layers.ACTIVE_INDEX, stack.node_tree.nodes.find(normal_layer.name))
        assert bpy.ops.texture_studio.paint_layer(action='IMAGE') == {'FINISHED'}
    editor = next(area for area in window.screen.areas if area.type == 'IMAGE_EDITOR')
    assert editor.spaces.active.image == normal
    with bpy.context.temp_override(window=window, area=editor, region=region(editor)):
        assert bpy.ops.image.view_all(fit_view=True) == {'FINISHED'}
    for _ in range(6):
        yield
    before = coverage(normal)
    yield from stroke(window, editor, x_offset=-24)
    assert coverage(normal) > before and coverage(image) == erased
    capture(window, screenshots / "05-normal-2d.png")

    window.workspace = conventional
    for _ in range(5):
        yield
    assert window.workspace == conventional and targets(addon, material)[2] == normal
    window.workspace = studio
    for _ in range(5):
        yield
    assert window.workspace == studio and editor.spaces.active.image == normal
    path = Path(os.environ["TMP"]) / "channel-workspace.blend"
    paint_amount = coverage(normal)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True) == {'FINISHED'}
    yield
    material = bpy.context.object.active_material
    _, layer, reopened = targets(addon, material)
    assert addon.painting.channel(layer) == "Normal" and reopened.packed_file
    assert abs(coverage(reopened) - paint_amount) < .03
    assert addon.workspace.is_texture_studio(bpy.context.workspace)
    print("PAINT_PBR_NATIVE_AO_NORMAL_SWITCH_AND_REOPEN_OK", flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    package, *arguments = map(Path, sys.argv[sys.argv.index("--") + 1:])
    if bpy.app.background:
        channels(package, Path(os.environ["TMP"]))
    else:
        screenshots, = arguments
        screenshots.mkdir(parents=True, exist_ok=True)
        steps = workflow(package, screenshots)

        def advance():
            try:
                next(steps)
            except StopIteration:
                return None
            except Exception:
                traceback.print_exc()
                sys.stderr.flush()
                os._exit(1)
            return 0.20

        bpy.app.timers.register(advance, first_interval=1.0, persistent=True)
