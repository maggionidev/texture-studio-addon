# SPDX-License-Identifier: GPL-3.0-or-later

"""Validate Flood Fill 2D connectivity, tolerance and editor interaction."""

from pathlib import Path
import os
import sys
import traceback

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_bucket import current, model, pixel
from verify_extension import install
from verify_painting import region
from verify_workspace import capture


PROBES = ((.12, .40), (.30, .40), (.60, .40), (.86, .40))


def bands(image):
    width, height = image.size
    channel = np.zeros((height, width, 4), dtype=np.float32)
    channel[:, :, 3] = 1
    for start, stop, value in ((0, .22, .25), (.22, .43, .31), (.43, .76, .55), (.76, 1, .25)):
        channel[:, int(start * width):int(stop * width), :3] = value
    image.pixels.foreach_set(channel.reshape(-1))
    image.update()


def red_probes(image):
    return tuple(pixel(image, location)[0] > .9 for location in PROBES)


def fill(*args, **kwargs):
    return bpy.ops.texture_studio.bucket_fill(*args, mode='FLOOD', color=(1, 0, 0), **kwargs)


def connectivity(bucket):
    pixels = np.zeros((3, 7, 4), dtype=np.float32)
    pixels[:, :, 3] = 1
    pixels[0, :, :3] = np.asarray([.2, .27, .34, 1, .2, 1, 1])[:, None]
    pixels[1:, :, :3] = 1
    pixels[1, 2, :3] = .2
    assert bucket.flood_region(pixels, (0, 0), 0).sum() == 1
    result = bucket.flood_region(pixels, (0, 0), 10)
    assert result.sum() == 2 and result[0,1] and not result[0,2]
    result = bucket.flood_region(pixels, (0, 0), 100)
    assert result.all()
    pixels[0, :2, 3] = 0
    pixels[0, 0, :3] = 1
    pixels[0, 1, :3] = .3
    result = bucket.flood_region(pixels, (0, 0), 0)
    assert result.sum() == 2 and result[0,1]
    pixels[1,1,3] = .5
    assert not bucket.flood_region(pixels, (0, 0), 0)[1,1]
    large = np.zeros((2048, 2048, 4), dtype=np.float32)
    assert bucket.flood_region(large, (2047, 2047), 0).all()


def background(package):
    addon = install(package)
    connectivity(addon.bucket)
    obj = model()
    image = current(addon)
    bands(image)
    assert fill(pixel=(28,80), tolerance=0) == {'FINISHED'}
    assert red_probes(current(addon)) == (True,False,False,False)
    image = current(addon)
    bands(image)
    assert fill(pixel=(28,80), tolerance=10) == {'FINISHED'}
    assert red_probes(current(addon)) == (True,True,False,False)
    assert fill(pixel=(400,80), tolerance=100) == {'CANCELLED'}
    assert red_probes(current(addon)) == (True,True,False,False)
    assert fill(pixel=(28,80), tolerance=0, action='REMOVE') == {'FINISHED'}
    assert [pixel(current(addon), point)[3] for point in PROBES] == [0,0,1,1]

    uv = obj.data.uv_layers.active
    uv.uv[0].vector = (2,0)
    assert fill(pixel=(154,80), tolerance=0) == {'FINISHED'}
    assert red_probes(current(addon)) == (False,False,True,False)

    assert bpy.ops.texture_studio.add_paint_mask(resolution='256') == {'FINISHED'}
    assert bpy.ops.texture_studio.paint_layer(action='EXIT') == {'FINISHED'}
    bands(current(addon, 'A'))
    assert bpy.ops.texture_studio.bucket_fill(mode='FLOOD', target='A', pixel=(28,80),
                                              tolerance=10, value=.75) == {'FINISHED'}
    after = [pixel(current(addon, 'A'), point) for point in PROBES]
    assert all(abs(sample[0] - expected) < .005 for sample,expected in zip(after, (.75,.75,.55,.25)))
    assert red_probes(current(addon)) == (False,False,True,False)
    path = Path(os.environ["TMP"]) / "flood.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path)) == {'FINISHED'}
    assert current(addon, 'A').packed_file and [pixel(current(addon, 'A'), p) for p in PROBES] == after
    print("FLOOD_TOLERANCE_CONNECTIVITY_ALPHA_MASK_AND_REOPEN_OK", flush=True)


def editor_click(window, area, u, v):
    surface = region(area)
    x, y = surface.view2d.view_to_region(u, v, clip=False)
    assert 0 <= x < surface.width and 0 <= y < surface.height, (x,y)
    coords = {"x": x + surface.x, "y": y + surface.y}
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', **coords)
    yield
    window.event_simulate(type='LEFTMOUSE', value='PRESS', **coords)
    yield
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', **coords)
    yield


def gui(package, screenshots):
    addon = install(package)
    window = bpy.context.window
    model()
    bands(current(addon))
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(6):
        yield
    studio = window.workspace
    assert addon.workspace.is_texture_studio(studio)
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    view.spaces.active.show_region_ui = True
    view.spaces.active.overlay.show_overlays = False
    with bpy.context.temp_override(area=view, region=region(view)):
        assert bpy.ops.view3d.view_axis(type='TOP') == {'FINISHED'}
        assert bpy.ops.view3d.view_selected(use_all_regions=False) == {'FINISHED'}
    yield
    sidebar = region(view, 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    with bpy.context.temp_override(area=inspector, region=region(inspector)):
        assert fill('INVOKE_DEFAULT') == {'RUNNING_MODAL'}
    for _ in range(5):
        yield
    capture(window, screenshots / "01-flood-settings.png")
    window.event_simulate(type='RET', value='PRESS')
    yield
    window.event_simulate(type='RET', value='RELEASE')
    for _ in range(7):
        yield
    editor = next(area for area in window.screen.areas if area.type == 'IMAGE_EDITOR')
    assert editor.spaces.active.image == current(addon)
    assert editor.spaces.active.mode == 'VIEW'
    capture(window, screenshots / "02-before-flood.png")
    yield from editor_click(window, editor, .12, .40)
    for _ in range(5):
        yield
    assert red_probes(current(addon)) == (True,True,False,False)
    assert editor.spaces.active.image == current(addon)
    assert addon.bucket_tool.active_fill(window).mode == 'FLOOD'
    yield from editor_click(window, editor, .60, .40)
    assert red_probes(current(addon)) == (True,True,True,False)
    assert editor.spaces.active.image == current(addon)
    window.event_simulate(type='ESC', value='PRESS')
    yield
    window.event_simulate(type='ESC', value='RELEASE')
    yield
    assert addon.bucket_tool.active_fill(window) is None
    capture(window, screenshots / "03-after-flood.png")

    with bpy.context.temp_override(area=editor, region=region(editor)):
        assert bpy.ops.ed.undo() == {'FINISHED'}
    for _ in range(5):
        yield
    editor = next(area for area in window.screen.areas if area.type == 'IMAGE_EDITOR')
    assert red_probes(current(addon)) == (True,True,False,False)
    assert editor.spaces.active.image == current(addon)
    with bpy.context.temp_override(area=editor, region=region(editor)):
        assert bpy.ops.ed.undo() == {'FINISHED'}
    for _ in range(5):
        yield
    editor = next(area for area in window.screen.areas if area.type == 'IMAGE_EDITOR')
    assert red_probes(current(addon)) == (False,) * 4
    assert editor.spaces.active.image == current(addon)
    with bpy.context.temp_override(area=editor, region=region(editor)):
        assert bpy.ops.ed.redo() == {'FINISHED'}
    for _ in range(5):
        yield
    assert red_probes(current(addon)) == (True,True,False,False)

    editor = next(area for area in window.screen.areas if area.type == 'IMAGE_EDITOR')
    assert editor.spaces.active.image == current(addon)
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    with bpy.context.temp_override(area=view, region=region(view, 'UI')):
        assert bpy.ops.texture_studio.bucket_fill(mode='FLOOD', tolerance=0, action='REMOVE') == {'RUNNING_MODAL'}
    for _ in range(4):
        yield
    yield from editor_click(window, editor, .12, .40)
    assert tuple(pixel(current(addon), p)[3] for p in PROBES) == (0,0,1,1)
    capture(window, screenshots / "04-flood-removed.png")
    path = Path(os.environ["TMP"]) / "flood-workspace.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=True) == {'FINISHED'}
    yield
    assert current(addon).packed_file and pixel(current(addon), PROBES[0])[3] == 0
    assert addon.workspace.is_texture_studio(bpy.context.workspace)

    window = bpy.context.window
    window.workspace = bpy.data.workspaces["Layout"]
    for _ in range(5):
        yield
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    editor = next(area for area in window.screen.areas if area.type == 'DOPESHEET_EDITOR')
    editor.type = 'IMAGE_EDITOR'
    view.spaces.active.show_region_ui = True
    yield
    sidebar = region(view, 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    with bpy.context.temp_override(area=view, region=sidebar):
        assert fill(tolerance=0) == {'RUNNING_MODAL'}
    for _ in range(5):
        yield
    assert editor.spaces.active.image == current(addon)
    yield from editor_click(window, editor, .12, .46)
    assert red_probes(current(addon)) == (True, True, False, False)
    print("FLOOD_IMAGE_CLICK_UNDO_REDO_SIDEBAR_AND_REOPEN_OK", flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    package,*args = map(Path,sys.argv[sys.argv.index("--")+1:])
    if bpy.app.background:
        background(package)
    else:
        screenshots, = args
        screenshots.mkdir(parents=True,exist_ok=True)
        steps = gui(package,screenshots)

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

        bpy.app.timers.register(advance,first_interval=1.,persistent=True)
