# SPDX-License-Identifier: GPL-3.0-or-later

"""Check the shipped assets from an installed extension in an isolated profile."""

from pathlib import Path
import os
import sys
import traceback
from zipfile import ZipFile

import bpy
from bpy_extras import view3d_utils

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_library import active, target
from verify_extension import install
from verify_preset_drag import drag
from verify_text import configure_view
from verify_workspace import capture

MATERIALS = {
    "Walnut", "Cast Concrete", "Molded Plastic", "Textured Rubber", "Brushed Metal",
    "Painted Metal", "Polished Metal", "Rust", "Granite", "Woven Fabric",
}
EFFECTS = {"Dust": 'DUST', "Dirt": 'DIRT', "Scratches": 'SCRATCHES'}


def background(package):
    addon = install(package)
    library = addon.library
    with ZipFile(package) as zip_file:
        packed = {name for name in zip_file.namelist()
                  if name.startswith("factory_presets/") and name.endswith(".blend")}
        assert len(packed) == len(MATERIALS) + len(EFFECTS)
    material_presets = list(library._entries())
    mask_presets = list(library._entries('MASK'))
    assert {name for _, name, _ in material_presets} == MATERIALS
    assert {name for _, name, _ in mask_presets} == EFFECTS.keys()

    previews = set()
    for key, name, path in material_presets + mask_presets:
        assert library._factory_path(path)
        bundled = next(library.FACTORY_SOURCE.rglob(path.name))
        assert path.read_bytes() == bundled.read_bytes()
        stable = path.stat()
        with library._load(path) as (asset, layer, kind, title):
            assert asset.name == title == name
            assert asset.get(library.CATEGORY_KEY)
            assert asset.asset_data.tags.get(library.FACTORY_TAG)
            assert min(asset.preview.image_size) >= 64
            previews.add(tuple(asset.preview.image_pixels[:]))
            assert kind == ('MASK' if name in EFFECTS else 'MATERIAL')
            if kind == 'MATERIAL':
                source = addon.procedural.attached(layer, layer[addon.layers.LAYER_ID])
                assert source and addon.procedural.inspect(source, layer) is None
        original = target(addon)
        assert bpy.ops.texture_studio.apply_preset(kind=kind, preset=key) == {'FINISHED'}
        stack, applied = active(addon)
        if kind == 'MATERIAL':
            assert addon.layers.ordered(stack.node_tree) == [original, applied]
            assert applied.label == name
            source = addon.procedural.attached(applied, applied[addon.layers.LAYER_ID])
            assert addon.procedural.inspect(source, applied) is None
            source.node_tree.nodes["Pattern"].inputs["Scale"].default_value = 1.25
            assert bpy.ops.texture_studio.apply_preset(preset=key) == {'FINISHED'}
            _, second = active(addon)
            second_source = addon.procedural.attached(second, second[addon.layers.LAYER_ID])
            assert second_source.node_tree.nodes["Pattern"].inputs["Scale"].default_value != 1.25
        else:
            assert applied == original and addon.layers.ordered(stack.node_tree) == [original]
            mask = addon.masks.attached(applied, applied[addon.layers.LAYER_ID])
            assert addon.masks.source_type(mask, "A") == EFFECTS[name]
        assert path.stat().st_mtime_ns == stable.st_mtime_ns
        assert path.read_bytes() == bundled.read_bytes()
    assert len(previews) == len(MATERIALS) + len(EFFECTS)

    key, _, source = material_presets[0]
    assert bpy.ops.texture_studio.delete_preset(key=key) == {'CANCELLED'}
    assert bpy.ops.texture_studio.preset_manage(action='CATEGORY', key=key, category="Other") == {'CANCELLED'}
    assert bpy.ops.texture_studio.preset_manage(key=key, title="Personal starter copy") == {'FINISHED'}
    personal_key, _, personal = next(library._entries(include_factory=False))
    assert bpy.ops.texture_studio.preset_manage(action='CATEGORY', key=personal_key, category="Personal") == {'FINISHED'}
    assert bpy.ops.texture_studio.delete_preset(key=personal_key) == {'FINISHED'}
    assert source.is_file() and not personal.exists()
    path = Path(os.environ["TMP"]) / "collection-applied.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path)) == {'FINISHED'}
    _, layer = active(addon)
    assert addon.masks.attached(layer, layer[addon.layers.LAYER_ID]) is not None
    print("STARTER_ASSETS_PACKAGED_PREVIEWS_REPEATABLE_APPLY_PROTECTED_REOPEN_OK", flush=True)


def graphical(package, screenshots):
    addon = install(package)
    cube = bpy.context.object
    cube.data.materials.clear()
    assert cube.active_material is None
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(16):
        yield
    window = bpy.context.window
    browser, = addon.library._browser_areas(bpy.context)
    region = next(item for item in browser.regions if item.type == 'WINDOW')
    if not hasattr(addon.library, "FACTORY_TAG"):
        with bpy.context.temp_override(area=browser, region=region):
            bpy.ops.file.select_all(action='SELECT')
            assert not bpy.context.selected_assets
        capture(window, screenshots / "before-library.png")
        bpy.ops.wm.quit_blender()
        return

    def visible_assets():
        with bpy.context.temp_override(area=browser, region=region):
            bpy.ops.file.select_all(action='SELECT')
            names = {asset.name for asset in (bpy.context.selected_assets or ())}
            bpy.ops.file.select_all(action='DESELECT')
            return names

    browser.spaces.active.params.filter_search = addon.library.FACTORY_TAG
    expected = MATERIALS | EFFECTS.keys()
    for _ in range(45):
        if visible_assets() == expected:
            break
        yield
    assert visible_assets() == expected, visible_assets()
    assert cube.active_material is None
    capture(window, screenshots / "after-starter-collection.png")

    browser.spaces.active.params.filter_search = "Walnut"
    for _ in range(12):
        yield
    assert visible_assets() == {"Walnut"}
    view = configure_view(window)
    view_region = next(item for item in view.regions if item.type == 'WINDOW')
    with bpy.context.temp_override(area=view, region=view_region):
        assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
        assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    _, original = active(addon)
    point = view3d_utils.location_3d_to_region_2d(view_region, view.spaces.active.region_3d, cube.location)
    end = (view_region.x + round(point.x), view_region.y + round(point.y))
    start = (region.x + 48, region.y + region.height - 48)
    yield from drag(window, start, end)
    stack, walnut = active(addon)
    assert addon.layers.ordered(stack.node_tree) == [original, walnut]
    assert walnut.label == "Walnut"
    capture(window, screenshots / "after-walnut-drag.png")

    window.workspace = bpy.data.workspaces["Layout"]
    for _ in range(10):
        yield
    view = configure_view(window)
    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(item for item in view.regions if item.type == 'UI')
    sidebar.active_panel_category = "Maggioni Texture Studio"
    dust = next(key for key, name, _ in addon.library._entries('MASK') if name == "Dust")
    with bpy.context.temp_override(area=view, region=sidebar):
        assert bpy.ops.texture_studio.apply_preset(kind='MASK', preset=dust) == {'FINISHED'}
    _, walnut = active(addon)
    mask = addon.masks.attached(walnut, walnut[addon.layers.LAYER_ID])
    assert addon.masks.source_type(mask, "A") == 'DUST'
    for _ in range(12):
        yield
    capture(window, screenshots / "after-dust-sidebar.png")
    print("STARTER_ASSET_BROWSER_FILTER_DRAG_AND_SIDEBAR_OK", flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    package, *rest = map(Path, sys.argv[sys.argv.index("--") + 1:])
    if bpy.app.background:
        background(package)
    else:
        screenshots, = rest
        screenshots.mkdir(parents=True, exist_ok=True)
        steps = graphical(package, screenshots)

        def advance():
            try:
                next(steps)
            except StopIteration:
                return None
            except Exception:
                traceback.print_exc()
                os._exit(1)
            return .2

        bpy.app.timers.register(advance, first_interval=1)
