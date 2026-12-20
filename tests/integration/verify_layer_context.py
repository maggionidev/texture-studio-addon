# SPDX-License-Identifier: GPL-3.0-or-later

"""Verify contextual blend targets and English hover help in Blender."""

import os
from pathlib import Path
import sys
import traceback
from types import SimpleNamespace

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_workspace import capture, coordinates, selection


def mouse_click(window, x, y, button='LEFTMOUSE'):
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type=button, value='PRESS', x=x, y=y)
    yield
    window.event_simulate(type=button, value='RELEASE', x=x, y=y)
    for _ in range(4):
        yield


def workflow(package, screenshots):
    addon = install(package)
    mask_tooltip = addon.operators.TEXTURE_STUDIO_OT_edit_mask.description(
        bpy.context, SimpleNamespace(action='ADD'),
    )
    assert "noise mask" in mask_tooltip
    paint_tooltip = addon.operators.TEXTURE_STUDIO_OT_paint_layer.description(
        bpy.context, SimpleNamespace(action='PACK'),
    )
    assert "Blender file" in paint_tooltip
    wave_tooltip = addon.operators.TEXTURE_STUDIO_OT_edit_procedural.description(
        bpy.context, SimpleNamespace(action='PATTERN', pattern='WAVE'),
    )
    assert "bands or rings" in wave_tooltip
    window = bpy.context.window
    conventional = window.workspace
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    material = bpy.context.object.active_material
    for name in ("Base Coat", "Top Coat"):
        assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
        stack, layer = selection(addon, material)
        layer.label = name
    base, top = addon.layers.ordered(stack.node_tree)
    base_id = base[addon.layers.LAYER_ID]
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(8):
        yield
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    view.spaces.active.show_region_ui = True
    for _ in range(6):
        yield
    sidebar = next(region for region in view.regions if region.type == 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    inspector_region = next(region for region in inspector.regions if region.type == 'WINDOW')
    for _ in range(8):
        yield
    capture(window, screenshots / "01-layers.png")

    for name, point in (
        ("09-opacity-tooltip.png", (176, 225)),
        ("10-mask-tooltip.png", (72, 280)),
    ):
        origin = coordinates(sidebar, -30, 200)
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=origin[0], y=origin[1])
        yield
        x, y = coordinates(sidebar, *point)
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
        for _ in range(15):
            yield
        capture(window, screenshots / name)

    context_targets = []

    def record_context(self, context):
        layer = getattr(context, "texture_studio_layer_row", None)
        if layer is not None:
            context_targets.append(layer[addon.layers.LAYER_ID])

    bpy.types.UI_MT_button_context_menu.append(record_context)
    x, y = coordinates(sidebar, 115, 93)
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    for _ in range(8):
        yield
    capture(window, screenshots / "02-layer-tooltip.png")
    yield from mouse_click(window, x, y, 'RIGHTMOUSE')
    capture(window, screenshots / "03-layer-context.png")
    assert context_targets == [base_id]
    submenu_targets = []
    original = addon.ui._draw_blend_button

    def record_blend(layout, node, channel):
        submenu_targets.append((node[addon.layers.LAYER_ID], channel))
        original(layout, node, channel)

    addon.ui._draw_blend_button = record_blend
    scale = bpy.context.preferences.system.ui_scale
    mx, my = x - round(62 * scale), y - round(121 * scale)
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=mx, y=my)
    for _ in range(8):
        yield
    capture(window, screenshots / "04-blend-submenu.png")
    assert (base_id, "Base Color") in submenu_targets, submenu_targets
    cx = mx + round(178 * scale)
    yield from mouse_click(window, cx, my)
    capture(window, screenshots / "05-blend-dialog.png")
    dx, dy = cx + round(35 * scale), my + round(29 * scale)
    yield from mouse_click(window, dx, dy)
    capture(window, screenshots / "06-blend-choices.png")
    yield from mouse_click(window, dx, dy - round(44 * scale))
    window.event_simulate(type='RET', value='PRESS')
    yield
    window.event_simulate(type='RET', value='RELEASE')
    for _ in range(6):
        yield
    assert addon.blends.mode(base.node_tree, "Base Color") == 'MULTIPLY', addon.blends.mode(base.node_tree, "Base Color")
    assert addon.blends.mode(top.node_tree, "Base Color") == 'MIX'
    assert selection(addon, material)[1] == top

    x, y = coordinates(inspector_region, 145, 290)
    yield from mouse_click(window, x, y, 'RIGHTMOUSE')
    capture(window, screenshots / "07-inspector-context.png")
    assert context_targets[-1] == base_id and len(context_targets) >= 2
    window.event_simulate(type='ESC', value='PRESS')
    yield
    window.event_simulate(type='ESC', value='RELEASE')
    yield

    window.workspace = conventional
    for _ in range(8):
        yield
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    view.spaces.active.show_region_ui = True
    for _ in range(6):
        yield
    sidebar = next(region for region in view.regions if region.type == 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    for _ in range(6):
        yield
    x, y = coordinates(sidebar, 115, 143)
    previous = len(context_targets)
    yield from mouse_click(window, x, y, 'RIGHTMOUSE')
    capture(window, screenshots / "08-layout-context.png")
    assert len(context_targets) > previous and context_targets[-1] == base_id
    print("LAYER_CONTEXT_INACTIVE_LAYER_BLEND_AND_UI_SURFACES_OK", flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    package, screenshots = map(Path, sys.argv[sys.argv.index("--") + 1:])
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
        return .2

    bpy.app.timers.register(advance, first_interval=1., persistent=True)
