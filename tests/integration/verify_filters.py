# SPDX-License-Identifier: GPL-3.0-or-later

"""Render native filters and exercise both Layers panels."""

import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_blends import diagnostic, near
from verify_extension import install
from verify_text import configure_view
from verify_workspace import capture, selection


def active(addon):
    return selection(addon, bpy.context.object.active_material)


def add(kind, channel="Base Color"):
    assert bpy.ops.texture_studio.add_filter(kind=kind, channel=channel) == {'FINISHED'}


def remove():
    assert bpy.ops.texture_studio.edit_layers(action='REMOVE') == {'FINISHED'}


def background(package):
    addon = install(package)
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    material = bpy.context.object.active_material
    shader, _, _ = addon.layers.inspect(material)
    shader.inputs["Base Color"].default_value = (.2, .4, .7, 1)
    shader.inputs["Roughness"].default_value = .45
    graph = material.node_tree
    surface = graph.get_output_node('ALL').inputs["Surface"]
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 2
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = 32
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    camera = scene.camera
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 2.4
    camera.location = (0, -6, 0)
    camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
    temp = Path(os.environ["TMP"])

    def measure(channel, expected):
        stack, _ = active(addon)
        actual, = diagnostic(scene, graph, surface, stack.outputs[channel], temp, (16,))
        near(actual, expected)

    add('TONE')
    stack, tone = active(addon)
    tone.inputs["Brightness"].default_value = .1
    measure("Base Color", (.3, .5, .8))
    tone.inputs["Contrast"].default_value = .4
    measure("Base Color", (.18, .46, .88))
    tone.inputs["Contrast"].default_value = 0
    add('INVERT')
    _, invert = active(addon)
    measure("Base Color", (.7, .5, .2))
    invert.inputs["Opacity"].default_value = .5
    measure("Base Color", (.5, .5, .5))
    invert.inputs["Visible"].default_value = False
    measure("Base Color", (.3, .5, .8))
    invert.inputs["Visible"].default_value = True
    invert.inputs["Opacity"].default_value = 1
    assert bpy.ops.texture_studio.edit_layers(action='DOWN') == {'FINISHED'}
    measure("Base Color", (.9, .7, .4))
    remove()
    remove()

    add('SATURATION')
    _, layer = active(addon)
    layer.inputs["Saturation"].default_value = 0
    luminance = .2 * .2126 + .4 * .7152 + .7 * .0722
    measure("Base Color", (.7,) * 3)
    remove()
    add('REMAP')
    _, layer = active(addon)
    layer.inputs["From Min"].default_value = .2
    layer.inputs["From Max"].default_value = .7
    measure("Base Color", (0, .4, 1))
    remove()

    add('RAMP')
    _, original = active(addon)
    ramp = original.node_tree.nodes[addon.filters.RAMP].color_ramp
    ramp.elements[0].color = (0, 0, 1, 1)
    ramp.elements[1].color = (1, 0, 0, 1)
    measure("Base Color", (luminance, 0, 1 - luminance))
    assert bpy.ops.texture_studio.edit_layers(action='DUPLICATE') == {'FINISHED'}
    _, duplicate = active(addon)
    assert duplicate.node_tree != original.node_tree
    duplicate.node_tree.nodes[addon.filters.RAMP].color_ramp.elements[0].color = (0, 1, 0, 1)
    assert ramp.elements[0].color[:] == (0, 0, 1, 1)
    remove()
    add('THRESHOLD', "Roughness")
    _, layer = active(addon)
    measure("Roughness", (0,) * 3)
    layer.inputs["Softness"].default_value = .2
    measure("Roughness", (.3164,) * 3)
    assert bpy.ops.texture_studio.bake_proof(resolution='128') == {'FINISHED'}
    proof = material[addon.bake_proof.LAST_PROOF]
    assert proof.packed_file
    pixels = proof.pixels[:]
    matches = sum(blue - red > .12 and blue - green > .25
                  for red, green, blue in zip(pixels[::4], pixels[1::4], pixels[2::4]))
    assert matches > 100, (matches, max(pixels[2::4]))
    scene.render.engine = 'BLENDER_EEVEE'
    measure("Roughness", (.3164,) * 3)
    measure("Base Color", (luminance, 0, 1 - luminance))

    saved = temp / "filters.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved)) == {'FINISHED'}
    _, layer = active(addon)
    assert addon.filters.kind(layer) == 'THRESHOLD'
    assert abs(layer.inputs["Softness"].default_value - .2) < .001
    print("FILTER_TONE_ORDER_RAMP_REMAP_THRESHOLD_CYCLES_EEVEE_BAKE_OK", flush=True)


def painted_metal(addon):
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    material = bpy.context.object.active_material
    shader, _, _ = addon.layers.inspect(material)
    shader.inputs["Base Color"].default_value = (.28, .29, .31, 1)
    shader.inputs["Roughness"].default_value = .42
    shader.inputs["Metallic"].default_value = .9
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    _, paint = active(addon)
    paint.inputs["Base Color"].default_value = (.035, .16, .32, 1)
    assert bpy.ops.texture_studio.set_layer_channel(channel="Metallic", enabled=True) == {'FINISHED'}
    paint.inputs["Metallic"].default_value = .06
    assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
    mask = addon.masks.attached(paint, paint[addon.layers.LAYER_ID])
    addon.masks.set_source(mask, "A", 'NOISE')
    noise, _ = addon.masks.source_nodes(mask, "A")
    noise.inputs["Scale"].default_value = 11


def gui(package, screenshots):
    addon = install(package)
    window = bpy.context.window
    painted_metal(addon)
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(8):
        yield
    view = configure_view(window)
    view.spaces.active.region_3d.view_rotation = Vector((2, 5, -2)).to_track_quat('-Z', 'Y')
    for _ in range(18):
        yield
    capture(window, screenshots / "01-painted-metal.png")
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    region = next(region for region in inspector.regions if region.type == 'WINDOW')
    with bpy.context.temp_override(area=inspector, region=region):
        assert bpy.ops.texture_studio.add_filter('INVOKE_DEFAULT', kind='SATURATION') == {'RUNNING_MODAL'}
    for _ in range(6):
        yield
    capture(window, screenshots / "02-add-filter.png")
    window.event_simulate(type='RET', value='PRESS')
    window.event_simulate(type='RET', value='RELEASE')
    for _ in range(7):
        yield
    _, layer = active(addon)
    assert addon.filters.kind(layer) == 'SATURATION'
    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(item for item in view.regions if item.type == 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    panels = (addon.ui.TEXTURE_STUDIO_PT_workspace_layers, addon.ui.TEXTURE_STUDIO_PT_layers)
    drawn = {}

    def observer(panel):
        def draw(self, context):
            drawn[panel] = active(addon)[1].inputs["Saturation"].default_value
        return draw

    callbacks = {panel: observer(panel) for panel in panels}
    for panel, callback in callbacks.items():
        panel.append(callback)
    for area, target, value in ((inspector, region, .45), (view, sidebar, .1)):
        drawn.clear()
        with bpy.context.temp_override(area=area, region=target):
            layer.inputs["Saturation"].default_value = value
        for editor in (inspector, view):
            editor.tag_redraw()
        for _ in range(12):
            yield
            if all(abs(drawn.get(panel, -1) - value) < .001 for panel in panels):
                break
        assert all(abs(drawn.get(panel, -1) - value) < .001 for panel in panels), drawn
    for panel, callback in callbacks.items():
        panel.remove(callback)
    for _ in range(8):
        yield
    capture(window, screenshots / "03-filter-workspace.png")
    window.workspace = bpy.data.workspaces["Layout"]
    for _ in range(7):
        yield
    view = configure_view(window)
    view.spaces.active.region_3d.view_rotation = Vector((2, 5, -2)).to_track_quat('-Z', 'Y')
    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(item for item in view.regions if item.type == 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    for _ in range(16):
        yield
    capture(window, screenshots / "04-filter-sidebar.png")
    saved = Path(os.environ["TMP"]) / "filter-layout.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=True) == {'FINISHED'}
    for _ in range(5):
        yield
    assert bpy.context.workspace.name == "Layout"
    assert abs(active(addon)[1].inputs["Saturation"].default_value - .1) < .001
    print("FILTER_BIDIRECTIONAL_DRAW_LAYOUT_REOPEN_OK", flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    package, *args = map(Path, sys.argv[sys.argv.index("--") + 1:])
    if bpy.app.background:
        background(package)
    else:
        screenshots, = args
        screenshots.mkdir(parents=True, exist_ok=True)
        steps = gui(package, screenshots)

        def advance():
            try:
                next(steps)
            except StopIteration:
                return None
            except Exception:
                traceback.print_exc()
                sys.stderr.flush()
                os._exit(1)
            return .2

        bpy.app.timers.register(advance, first_interval=1, persistent=True)