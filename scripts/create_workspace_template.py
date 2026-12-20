# SPDX-License-Identifier: GPL-3.0-or-later

"""Generate the distributable workspace from a clean graphical Blender session.

Run through scripts.test.run_blender with a disposable profile, offline mode,
and --enable-event-simulate. The output contains the Workspace and its screen.
"""

import os
from pathlib import Path
import sys
import traceback

import bpy


def build(output, experimental=False):
    window = bpy.context.window
    screen = window.screen
    workspace = window.workspace
    assert window and workspace.name == "Layout", "Start with Blender's factory Layout."
    viewport = next(area for area in screen.areas if area.type == 'VIEW_3D')
    assets = next(area for area in screen.areas if area.type == 'DOPESHEET_EDITOR')
    inspector = next(area for area in screen.areas if area.type == 'PROPERTIES')
    outliner = next(area for area in screen.areas if area.type == 'OUTLINER')

    def center(area):
        return area.x + area.width // 2, area.y + area.height // 2

    assert bpy.ops.screen.area_join(source_xy=center(inspector), target_xy=center(outliner)) == {'FINISHED'}
    yield
    yield
    assert len(screen.areas) == 3, [(area.type, area.width, area.height) for area in screen.areas]
    inspector = next(area for area in screen.areas if area.type == 'PROPERTIES')

    x = assets.x + assets.width // 2
    y = viewport.y - 2
    height = assets.height
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
    yield
    y += round(viewport.height * 0.19)
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
    yield
    assert assets.height > height + 60, (height, assets.height)

    if experimental:
        with bpy.context.temp_override(window=window, area=viewport):
            assert bpy.ops.screen.area_split(direction='VERTICAL', factor=0.70) == {'FINISHED'}
        yield
        yield
        views = sorted((area for area in screen.areas if area.type == 'VIEW_3D'), key=lambda area: area.x)
        assert len(views) == 2
        viewport, image = views
        image.type = 'IMAGE_EDITOR'
        space = viewport.spaces.active
        space.show_region_tool_header = True
        space.overlay.show_floor = False
        space.overlay.show_axis_x = False
        space.overlay.show_axis_y = False
        space.overlay.show_extras = False
        space.shading.background_type = 'VIEWPORT'
        space.shading.background_color = (0.025, 0.025, 0.025)

    assets.ui_type = 'ASSETS'
    inspector.spaces.active.context = 'TOOL'
    inspector.spaces.active.outliner_sync = 'NEVER'
    viewport.spaces.active.show_region_toolbar = True
    viewport.spaces.active.show_region_ui = False
    viewport.spaces.active.shading.type = 'MATERIAL'
    yield
    yield
    params = assets.spaces.active.params
    params.asset_library_reference = 'LOCAL'
    params.display_size = 80
    assets.spaces.active.show_region_tool_props = False

    workspace.name = "Maggioni Texture Studio Lab" if experimental else "Maggioni Texture Studio"
    workspace["texture_studio_workspace"] = True
    if experimental:
        workspace["texture_studio_workspace_lab"] = True
    workspace.use_pin_scene = False
    workspace.use_filter_by_owner = False
    output.parent.mkdir(parents=True, exist_ok=True)
    bpy.data.libraries.write(str(output), {workspace}, compress=True)
    print(f"WORKSPACE_TEMPLATE_OK {output}", flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    output = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    workflow = build(output, experimental='--experimental' in sys.argv[sys.argv.index('--') + 2:])

    def advance():
        try:
            next(workflow)
        except StopIteration:
            return None
        except Exception:
            traceback.print_exc()
            sys.stderr.flush()
            os._exit(1)
        return 0.35

    bpy.app.timers.register(advance, first_interval=1)
