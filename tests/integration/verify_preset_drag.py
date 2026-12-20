# SPDX-License-Identifier: GPL-3.0-or-later

"""Drive the native Asset Browser thumbnail with mouse events."""

import os
from pathlib import Path
import sys
import traceback

import bpy
from bpy_extras import view3d_utils

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_filters import active
from verify_library import TITLE, prepare, preset, target
from verify_text import configure_view
from verify_workspace import capture


def layers_on(addon, obj):
    material = obj.active_material
    _, stack, conflict = addon.layers.inspect(material)
    assert stack is not None and conflict is None, (obj.name, material.name, conflict)
    return addon.layers.ordered(stack.node_tree)


def drag(window, start, end, *, cancel=False, direct=False):
    x, y = start
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
    yield
    if not direct:
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x + 20, y=y + 16)
        yield
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=end[0], y=end[1])
    yield
    if cancel:
        window.event_simulate(type='ESC', value='PRESS', x=end[0], y=end[1])
        window.event_simulate(type='ESC', value='RELEASE', x=end[0], y=end[1])
        yield
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=end[0], y=end[1])
    for _ in range(9):
        yield


def gui(package, screenshots):
    addon = install(package)
    prepare(addon)
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(12):
        yield
    window = bpy.context.window
    assert bpy.ops.texture_studio.save_preset(title=TITLE) == {'RUNNING_MODAL'}
    for _ in range(160):
        yield
        if list(addon.library._entries(include_factory=False)):
            break
    key, path = preset(addon)
    asset_bytes = path.read_bytes()

    # Create the target file after saving the preset, then reopen it before loading the asset.
    source = bpy.context.object
    source.location.x = -1.45
    source.name = "Selected source"
    target(addon)
    obj = bpy.context.object
    obj.name = "Drop target"
    obj.location.x = 1.45
    bpy.ops.object.shade_smooth()
    obj.select_set(False)
    source.select_set(True)
    bpy.context.view_layer.objects.active = source
    saved = Path(os.environ["TMP"]) / "preset-target.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=True) == {'FINISHED'}
    for _ in range(12):
        yield
    window = bpy.context.window
    assert addon.workspace.is_texture_studio(window.workspace)
    view = configure_view(window)
    view_region = next(region for region in view.regions if region.type == 'WINDOW')
    browser, = addon.library._browser_areas(bpy.context)
    browser_region = next(region for region in browser.regions if region.type == 'WINDOW')
    browser.spaces.active.params.filter_search = TITLE
    for _ in range(15):
        yield
    obj = bpy.data.objects["Drop target"]
    source = bpy.data.objects["Selected source"]
    orig_material = obj.active_material
    orig_layer, = layers_on(addon, obj)
    source_material = source.active_material
    source_layer, = layers_on(addon, source)
    point = view3d_utils.location_3d_to_region_2d(view_region, view.spaces.active.region_3d, obj.location)
    end = (view_region.x + round(point.x), view_region.y + round(point.y))
    start = (browser_region.x + 48, browser_region.y + browser_region.height - 48)
    capture(window, screenshots / "01-before.png")

    yield from drag(window, start, end, direct=True)
    print("DROP_MATERIAL", obj.active_material.name, "orig", orig_material.name, flush=True)
    assert obj.active_material == orig_material
    assert source.active_material == source_material and layers_on(addon, source) == [source_layer]
    assert bpy.context.view_layer.objects.active == source
    assert not obj.select_get()
    base, new = layers_on(addon, obj)
    assert base == orig_layer and new.label == TITLE
    assert abs(new.inputs["Base Color"].default_value[2] - .5) < .001
    assert abs(base.inputs["Base Color"].default_value[0] - .48) < .001
    assert path.read_bytes() == asset_bytes
    capture(window, screenshots / "02-drop.png")

    with bpy.context.temp_override(area=view, region=view_region):
        assert bpy.ops.ed.undo() == {'FINISHED'}
    for _ in range(3):
        yield
    obj = bpy.data.objects["Drop target"]
    assert len(layers_on(addon, obj)) == 1
    with bpy.context.temp_override(area=view, region=view_region):
        assert bpy.ops.ed.redo() == {'FINISHED'}
    for _ in range(3):
        yield
    obj = bpy.data.objects["Drop target"]
    source = bpy.data.objects["Selected source"]
    base, new = layers_on(addon, obj)
    assert new.label == TITLE

    # Reproduce the material assignment left by Blender's native link drop.
    material_before_recovery = obj.active_material
    with bpy.data.libraries.load(str(path), link=True, assets_only=True) as (src, dst):
        dst.materials = src.materials
    linked, = dst.materials
    assert linked.library is not None and not linked.is_editable
    obj.material_slots[obj.active_material_index].material = linked
    yield from drag(window, start, end)
    assert obj.active_material == material_before_recovery
    restored = layers_on(addon, obj)
    assert restored[:2] == [base, new] and len(restored) == 3
    assert restored[-1].label == TITLE
    capture(window, screenshots / "03-recovered.png")

    yield from drag(window, start, end, cancel=True)
    assert layers_on(addon, obj) == restored
    yield from drag(window, start, (view_region.x + view_region.width // 2, view_region.y + 28))
    assert layers_on(addon, obj) == restored


    # Select the dropped object and exercise the original sidebar entry point.
    source.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(region for region in view.regions if region.type == 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    with bpy.context.temp_override(area=view, region=sidebar):
        assert bpy.ops.texture_studio.apply_preset(preset=key) == {'FINISHED'}
    new.inputs["Base Color"].default_value = (.5, .1, .4, 1)
    base, edited, recovered, reapplied = layers_on(addon, obj)
    assert new == edited
    assert abs(reapplied.inputs["Base Color"].default_value[2] - .5) < .001
    assert path.read_bytes() == asset_bytes
    for _ in range(8):
        yield
    capture(window, screenshots / "04-sidebar.png")
    persisted = Path(os.environ["TMP"]) / "preset-dropped.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(persisted)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(persisted), load_ui=True) == {'FINISHED'}
    for _ in range(8):
        yield
    obj = bpy.data.objects["Drop target"]
    base, edited, recovered, reapplied = layers_on(addon, obj)
    assert abs(base.inputs["Base Color"].default_value[0] - .48) < .001
    assert abs(edited.inputs["Base Color"].default_value[0] - .5) < .001
    assert abs(reapplied.inputs["Base Color"].default_value[2] - .5) < .001
    print("PRESET_DRAG_TARGET_DIRECT_RECOVERY_CANCEL_MISS_UNDO_REDO_SIDEBAR_REOPEN_OK", flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    package, screenshots = map(Path, sys.argv[sys.argv.index("--") + 1:])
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
