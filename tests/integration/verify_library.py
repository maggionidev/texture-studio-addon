# SPDX-License-Identifier: GPL-3.0-or-later

"""Exercise a material preset from save to an independently editable layer."""

import os
from pathlib import Path
import sys
import traceback

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_filters import active
from verify_text import configure_view
from verify_workspace import capture


TITLE = "Blue enamel"


def prepare(addon):
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    _, layer = active(addon)
    layer.inputs["Base Color"].default_value = (.025, .16, .5, 1)
    assert bpy.ops.texture_studio.set_layer_channel(channel="Metallic", enabled=True) == {'FINISHED'}
    layer.inputs["Metallic"].default_value = .7
    assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_mask(action='SOURCE', source='HEIGHT') == {'FINISHED'}
    mask = addon.masks.attached(layer, layer[addon.layers.LAYER_ID])
    addon.masks.effect_node(mask, "A", 'HEIGHT').inputs["Coverage"].default_value = .61
    return layer


def preset(addon):
    key, name, path = next(iter(addon.library._entries(include_factory=False)))
    assert name == TITLE
    assert path.is_file()
    return key, path


def target(addon):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1)
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    _, layer = active(addon)
    layer.inputs["Base Color"].default_value = (.48, .1, .024, 1)
    return layer


def apply(addon, key, original):
    assert bpy.ops.texture_studio.apply_preset(preset=key) == {'FINISHED'}
    stack, layer = active(addon)
    assert addon.layers.ordered(stack.node_tree) == [original, layer]
    assert layer.label == TITLE
    assert abs(layer.inputs["Base Color"].default_value[2] - .5) < .001
    assert abs(layer.inputs["Metallic"].default_value - .7) < .001
    mask = addon.masks.attached(layer, layer[addon.layers.LAYER_ID])
    assert addon.masks.source_type(mask, "A") == 'HEIGHT'
    coverage = addon.masks.effect_node(mask, "A", 'HEIGHT').inputs["Coverage"]
    assert abs(coverage.default_value - .61) < .001
    coverage.default_value = .2
    assert abs(original.inputs["Base Color"].default_value[0] - .48) < .001
    return layer


def typed_presets(addon):
    base = target(addon)
    assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_mask(action='SOURCE', source='HEIGHT') == {'FINISHED'}
    mask = addon.masks.attached(base, base[addon.layers.LAYER_ID])
    coverage = addon.masks.effect_node(mask, "A", 'HEIGHT').inputs["Coverage"]
    coverage.default_value = .42
    assert bpy.ops.texture_studio.add_paint_mask(slot='B', resolution='256') == {'FINISHED'}
    source_image = addon.masks.paint_node(mask, 'B').image
    source_image.pixels[:4] = (.25, .25, .25, 1)
    source_image.update()
    assert bpy.ops.object.mode_set(mode='OBJECT') == {'FINISHED'}
    assert bpy.ops.texture_studio.save_preset(kind='MASK', title="Edge wear", category="Wear") == {'FINISHED'}
    key, _, original = next(addon.library._entries('MASK', include_factory=False))
    before = original.read_bytes()
    assert bpy.ops.texture_studio.preset_manage(key=key, title="Edge wear copy") == {'FINISHED'}
    copy_key, _, copy_path = next(entry for entry in addon.library._entries('MASK', include_factory=False) if entry[0] != key)
    assert bpy.ops.texture_studio.preset_manage(action='CATEGORY', key=copy_key, category="Stone") == {'FINISHED'}
    assert original.read_bytes() == before
    with addon.library._load(copy_path) as (asset, _, kind, title):
        assert kind == 'MASK' and title == "Edge wear copy"
        assert asset.get(addon.library.CATEGORY_KEY) == "Stone"
        assert "Category: Stone" in [tag.name for tag in asset.asset_data.tags]
    temporary = Path(os.environ["TMP"])
    exported = temporary / "exported.blend"
    assert bpy.ops.texture_studio.preset_transfer(key=copy_key, filepath=str(exported)) == {'FINISHED'}
    assert bpy.ops.texture_studio.preset_transfer(key=copy_key, filepath=str(exported)) == {'CANCELLED'}
    assert exported.read_bytes() == copy_path.read_bytes()
    assert bpy.ops.texture_studio.delete_preset(key=copy_key) == {'FINISHED'}
    assert bpy.ops.texture_studio.preset_transfer(action='IMPORT', filepath=str(exported)) == {'FINISHED'}
    imported_key, _, imported_path = next(entry for entry in addon.library._entries('MASK', include_factory=False) if entry[0] != key)
    with addon.library._load(imported_path) as (asset, _, kind, _):
        assert kind == 'MASK' and asset.get(addon.library.CATEGORY_KEY) == "Stone"
    assert bpy.ops.texture_studio.apply_preset(kind='MASK', preset=imported_key) == {'CANCELLED'}
    assert addon.masks.attached(base, base[addon.layers.LAYER_ID]) == mask
    existing = target(addon)
    dest = bpy.context.object.active_material
    assert bpy.ops.texture_studio.apply_preset(kind='MASK', preset=imported_key) == {'FINISHED'}
    stack, receiving = active(addon)
    assert receiving == existing and addon.layers.ordered(stack.node_tree) == [existing]
    applied = addon.masks.attached(existing, existing[addon.layers.LAYER_ID])
    assert applied.node_tree != mask.node_tree
    image = addon.masks.paint_node(applied, 'B').image
    assert image != source_image and image.packed_file
    assert abs(image.pixels[0] - .25) < .01
    value = addon.masks.effect_node(applied, "A", 'HEIGHT').inputs["Coverage"]
    assert abs(value.default_value - .42) < .001
    value.default_value = .7
    assert abs(coverage.default_value - .42) < .001
    assert bpy.ops.texture_studio.edit_layers(action='ADD_GROUP') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    stack, child = active(addon)
    group = next(node for node in addon.layers.ordered(stack.node_tree) if addon.layers.is_group(node))
    addon.layers._select(dest, stack.node_tree, group)
    assert bpy.ops.texture_studio.save_preset(kind='LAYER', title="Layer collection") == {'FINISHED'}
    group_key, _, _ = next(addon.library._entries('LAYER'))
    target(addon)
    assert bpy.ops.texture_studio.apply_preset(kind='LAYER', preset=group_key) == {'FINISHED'}
    stack, result = active(addon)
    lower, member, header = addon.layers.ordered(stack.node_tree)
    assert result == header and addon.layers.is_group(header)
    assert addon.layers.parent_id(member) == header[addon.layers.LAYER_ID]
    assert header[addon.layers.LAYER_ID] != group[addon.layers.LAYER_ID]
    assert member[addon.layers.LAYER_ID] != child[addon.layers.LAYER_ID]
    assert addon.layers.parent_id(lower) == ""
    saved = temporary / "typed-presets.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.texture_studio.preset_transfer(
        action='IMPORT', filepath=str(temporary / "before-preset.blend")) == {'CANCELLED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved)) == {'FINISHED'}
    stack, result = active(addon)
    assert addon.layers.is_group(result) and len(addon.layers.ordered(stack.node_tree)) == 3
    print("MASK_LAYER_CATEGORY_DUPLICATE_TRANSFER_DELETE_REOPEN_OK", flush=True)


def background(package):
    addon = install(package)
    prepare(addon)
    initial_ids = addon.library._datablocks()
    assert bpy.ops.texture_studio.save_preset(title=TITLE) == {'FINISHED'}
    assert addon.library._datablocks() == initial_ids
    key, path = preset(addon)
    contents = path.read_bytes()
    startup = Path(os.environ["TMP"]) / "before-preset.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(startup)) == {'FINISHED'}
    assert bpy.ops.wm.read_homefile(use_factory_startup=True) == {'FINISHED'}
    assert not bpy.data.materials.get(TITLE)
    existing = target(addon)
    layer = apply(addon, key, existing)
    layer.inputs["Base Color"].default_value = (.1, .7, .1, 1)
    assert bpy.ops.texture_studio.apply_preset(preset=key) == {'FINISHED'}
    stack, second = active(addon)
    assert addon.layers.ordered(stack.node_tree) == [existing, layer, second]
    assert abs(second.inputs["Base Color"].default_value[2] - .5) < .001
    assert path.read_bytes() == contents
    saved = Path(os.environ["TMP"]) / "applied-preset.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved)) == {'FINISHED'}
    stack, layer = active(addon)
    assert len(addon.layers.ordered(stack.node_tree)) == 3
    assert abs(layer.inputs["Metallic"].default_value - .7) < .001
    initial, first, last = addon.layers.ordered(stack.node_tree)
    assert bpy.ops.texture_studio.merge_layers(end=first[addon.layers.LAYER_ID]) == {'FINISHED'}
    merged = addon.layers.active(bpy.context.object.active_material, stack.node_tree)
    merged.inputs["Opacity"].default_value = .61
    title = "Merged enamel"
    assert bpy.ops.texture_studio.save_preset(title=title) == {'FINISHED'}
    merged_key, merged_path = next((key, path) for key, name, path in addon.library._entries(include_factory=False) if name == title)
    merged_bytes = merged_path.read_bytes()
    assert addon.layers.merged_originals(stack.node_tree, merged) == [first, last]
    original = target(addon)
    assert bpy.ops.texture_studio.apply_preset(preset=merged_key) == {'FINISHED'}
    destination, applied = active(addon)
    a, b = addon.layers.merged_originals(destination.node_tree, applied)
    assert addon.layers.ordered(destination.node_tree) == [original, a, b, applied]
    assert addon.layers.is_merged(applied) and applied.label == title
    assert abs(applied.inputs["Opacity"].default_value - .61) < .001
    assert a[addon.layers.LAYER_ID] != first[addon.layers.LAYER_ID]
    assert b[addon.layers.LAYER_ID] != last[addon.layers.LAYER_ID]
    assert bpy.ops.texture_studio.restore_merged_layers() == {'FINISHED'}
    assert addon.layers.ordered(destination.node_tree) == [original, a, b]
    assert merged_path.read_bytes() == merged_bytes
    assert addon.layers.is_merged(merged)
    print("LIBRARY_SAVE_CROSS_FILE_COPY_EDIT_REAPPLY_OK", flush=True)
    print("MERGED_PRESET_SAVE_APPLY_RESTORE_ORIGINALS_OK", flush=True)
    typed_presets(addon)


def gui(package, screenshots):
    addon = install(package)
    prepare(addon).label = TITLE
    obj = bpy.context.object
    material = obj.active_material
    before = addon.library._datablocks()
    try:
        addon.library._write(addon.library._snapshot(material, "Startup preset"), "Startup preset")
    finally:
        addon.library._discard_unused(addon.library._datablocks() - before)
    obj.active_material = None
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(10):
        yield
    window = bpy.context.window
    browser, = addon.library._browser_areas(bpy.context)
    asset_region = next(region for region in browser.regions if region.type == 'WINDOW')
    startup_key, _, startup_path = next(addon.library._entries(include_factory=False))
    browser.spaces.active.params.filter_search = "Startup preset"
    for _ in range(5):
        yield
    assert obj.active_material is None
    with bpy.context.temp_override(area=browser, region=asset_region):
        assert bpy.ops.file.select_all(action='SELECT') == {'FINISHED'}
        assert [asset.name for asset in bpy.context.selected_assets] == ["Startup preset"]
        bpy.ops.file.select_all(action='DESELECT')
    capture(window, screenshots / "00-presets-without-material.png")
    x, y = asset_region.x + 48, asset_region.y + asset_region.height - 48
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='RIGHTMOUSE', value='PRESS', x=x, y=y)
    window.event_simulate(type='RIGHTMOUSE', value='RELEASE', x=x, y=y)
    for _ in range(3):
        yield
    capture(window, screenshots / "00-delete-context-menu.png")
    window.event_simulate(type='ESC', value='PRESS')
    window.event_simulate(type='ESC', value='RELEASE')
    yield
    with bpy.context.temp_override(area=browser, region=asset_region):
        assert bpy.ops.texture_studio.delete_preset('INVOKE_DEFAULT', key=startup_key) == {'RUNNING_MODAL'}
    for _ in range(3):
        yield
    capture(window, screenshots / "00-delete-confirmation.png")
    window.event_simulate(type='RET', value='PRESS')
    window.event_simulate(type='RET', value='RELEASE')
    for _ in range(5):
        yield
    with bpy.context.temp_override(area=browser, region=asset_region):
        bpy.ops.file.select_all(action='SELECT')
        assert not bpy.context.selected_assets
    assert not startup_path.exists() and obj.active_material is None
    browser.spaces.active.params.filter_search = ""
    print("PRESETS_BEFORE_MATERIAL_AND_DELETE_REFRESH_OK", flush=True)
    obj.active_material = material
    view = configure_view(window)
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    region = next(region for region in inspector.regions if region.type == 'WINDOW')
    capture(window, screenshots / "01-before.png")
    with bpy.context.temp_override(area=inspector, region=region):
        assert bpy.ops.texture_studio.save_preset('INVOKE_DEFAULT') == {'RUNNING_MODAL'}
    for _ in range(5):
        yield
    capture(window, screenshots / "02-save-dialog.png")
    window.event_simulate(type='RET', value='PRESS')
    window.event_simulate(type='RET', value='RELEASE')
    for _ in range(160):
        yield
        if list(addon.library._entries(include_factory=False)):
            break
    key, path = preset(addon)
    browser, = addon.library._browser_areas(bpy.context)
    asset_ref = browser.spaces.active.params.asset_library_reference
    print("ASSET_LIBRARY_REFERENCE", asset_ref, flush=True)
    assert asset_ref not in {'LOCAL', 'ALL'}
    browser_region = next(region for region in browser.regions if region.type == 'WINDOW')

    def visible_assets():
        with bpy.context.temp_override(area=browser, region=browser_region):
            assert bpy.ops.file.select_all(action='SELECT') == {'FINISHED'}
            names = sorted(asset.name for asset in (bpy.context.selected_assets or ())
                           if not Path(asset.full_library_path).is_relative_to(addon.library.directory() / "factory"))
            bpy.ops.file.select_all(action='DESELECT')
            return names

    for _ in range(15):
        yield
    assert visible_assets() == [TITLE], visible_assets()
    _, source_layer = active(addon)
    source_layer.inputs["Base Color"].default_value = (.2, .68, .05, 1)
    with bpy.context.temp_override(area=inspector, region=region):
        assert bpy.ops.texture_studio.save_preset(title="Green enamel") == {'RUNNING_MODAL'}
    for _ in range(60):
        yield
        if "Green enamel" in visible_assets():
            break
    assert visible_assets() == [TITLE, "Green enamel"], visible_assets()
    capture(window, screenshots / "06-second-preset.png")

    existing = target(addon)
    bpy.context.object.location.x = -1.15
    bpy.data.objects["Cube"].hide_set(True)
    for _ in range(16):
        yield
    with bpy.context.temp_override(area=inspector, region=region):
        apply(addon, key, existing)
    for _ in range(12):
        yield
    capture(window, screenshots / "03-workspace.png")
    # Inspect the preview stored on disk, not a preview from the active file.
    with bpy.data.libraries.load(str(path), assets_only=True) as (available, loaded):
        loaded.materials = available.materials
    saved, = loaded.materials
    assert saved.preview is not None
    assert min(saved.preview.image_size) >= 64, saved.preview.image_size[:]
    pixels = saved.preview.image_pixels_float[:]
    assert max(pixels[2::4]) - min(pixels[2::4]) > .12

    title = "Merged enamel"
    with bpy.context.temp_override(area=inspector, region=region):
        assert bpy.ops.texture_studio.merge_layers(end=existing[addon.layers.LAYER_ID]) == {'FINISHED'}
        assert bpy.ops.texture_studio.save_preset(title=title) == {'RUNNING_MODAL'}
    for _ in range(100):
        yield
        if title in visible_assets():
            break
    assert title in visible_assets()
    merged_path = next(path for _, name, path in addon.library._entries(include_factory=False) if name == title)
    with bpy.data.libraries.load(str(merged_path), assets_only=True) as (available, loaded):
        loaded.materials = available.materials
    merged_asset, = loaded.materials
    assert merged_asset.preview and min(merged_asset.preview.image_size) >= 64
    merged_pixels = merged_asset.preview.image_pixels_float[:]
    assert max(merged_pixels[2::4]) - min(merged_pixels[2::4]) > .12
    capture(window, screenshots / "07-merged-preset.png")
    assert bpy.ops.texture_studio.restore_merged_layers() == {'FINISHED'}
    print("MERGED_PRESET_SPHERE_AND_BROWSER_REFRESH_OK", flush=True)

    with bpy.context.temp_override(area=inspector, region=region):
        assert bpy.ops.texture_studio.save_preset(kind='MASK', title="Demo wear", category="Weathered") == {'RUNNING_MODAL'}
    for _ in range(100):
        yield
        if "Demo wear" in visible_assets():
            break
    assert "Demo wear" in visible_assets(), visible_assets()
    browser.spaces.active.params.filter_search = "Weathered"
    for _ in range(12):
        yield
    assert visible_assets() == ["Demo wear"], visible_assets()
    capture(window, screenshots / "08-category-search.png")
    browser.spaces.active.params.filter_search = ""
    print("MASK_PRESET_CATEGORY_ASSET_BROWSER_SEARCH_OK", flush=True)

    window.workspace = bpy.data.workspaces["Layout"]
    for _ in range(10):
        yield
    view = configure_view(window)
    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(item for item in view.regions if item.type == 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    with bpy.context.temp_override(area=view, region=sidebar):
        assert bpy.ops.texture_studio.apply_preset('INVOKE_DEFAULT') == {'RUNNING_MODAL'}
    for _ in range(5):
        yield
    capture(window, screenshots / "04-apply-popup.png")
    window.event_simulate(type='RET', value='PRESS')
    window.event_simulate(type='RET', value='RELEASE')
    for _ in range(8):
        yield
    stack, _ = active(addon)
    assert len(addon.layers.ordered(stack.node_tree)) == 3
    for _ in range(18):
        yield
    capture(window, screenshots / "05-layout.png")
    print("LIBRARY_ASSET_BROWSER_SPHERE_WORKSPACE_SIDEBAR_OK", flush=True)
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
