# SPDX-License-Identifier: GPL-3.0-or-later

"""Exercise the Maggioni Texture Studio workspace in a disposable graphical Blender."""

import os
from pathlib import Path
import sys
import traceback
from zipfile import ZipFile

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install


def capture(window, path):
    with bpy.context.temp_override(window=window):
        assert bpy.ops.screen.screenshot(filepath=str(path)) == {'FINISHED'}
    assert path.stat().st_size > 100


def viewport_samples(path):
    image = bpy.data.images.load(str(path), check_existing=False)
    try:
        width, height = image.size
        result = []
        for y in (0.36, 0.42, 0.50, 0.57):
            for x in (0.35, 0.39, 0.43, 0.47, 0.51):
                index = 4 * (round(y * height) * width + round(x * width))
                result.extend(image.pixels[index:index + 3])
        return result
    finally:
        bpy.data.images.remove(image)


def selection(addon, material):
    _, stack, conflict = addon.layers.inspect(material)
    assert stack and not conflict
    return stack, addon.layers.active(material, stack.node_tree)


def coordinates(region, x, y):
    scale = bpy.context.preferences.system.ui_scale
    return region.x + round(x * scale), region.y + region.height - round(y * scale)


def click(window, region, x, y):
    x, y = coordinates(region, x, y)
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
    yield


def ui_state(addon, material):
    _, layer = selection(addon, material)
    key = layer[addon.layers.LAYER_ID]
    mask = addon.masks.attached(layer, key)
    pattern = addon.procedural.attached(layer, key)
    opacity = mask.inputs["Opacity"] if mask else layer.inputs["Opacity"]
    second = None
    if pattern and (node := pattern.node_tree.nodes.get("Second Pattern")):
        second = (node["pattern"], pattern.node_tree.nodes["Pattern Mix"]["mode"])
    return (key, layer.label, round(opacity.default_value, 3),
            ('APPLIED' if addon.masks.is_applied(mask) else addon.masks.source_type(mask, "A")) if mask else None,
            pattern.node_tree.nodes["Pattern"]["pattern"] if pattern else None, second,
            addon.procedural.projection(pattern.node_tree) if pattern else None)


def workflow(package, screenshots):
    previous = package.with_name("texture_studio-0.7.0.zip")
    addon = install(previous if previous.is_file() else package)
    window = bpy.context.window
    layout = window.workspace
    scene = window.scene
    cube = bpy.context.object
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    material = cube.active_material
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    stack, layer = selection(addon, material)
    layer.label = "Base Coat"
    layer.inputs["Base Color"].default_value = (0.1, 0.27, 0.55, 1)
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    _, layer = selection(addon, material)
    layer.label = "Surface Pattern"
    assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_procedural(action='PATTERN', pattern='WAVE') == {'FINISHED'}
    layer_key = layer[addon.layers.LAYER_ID]
    if previous.is_file():
        legacy = Path(os.environ["TMP"]) / "version-0.7.0.blend"
        assert bpy.ops.wm.save_as_mainfile(filepath=str(legacy)) == {'FINISHED'}
        addon = install(package)
        assert bpy.ops.wm.open_mainfile(filepath=str(legacy), load_ui=True) == {'FINISHED'}
        yield
        window = bpy.context.window
        layout = window.workspace
        scene = window.scene
        cube = bpy.context.object
        material = cube.active_material
        assert ui_state(addon, material) == (layer_key, "Surface Pattern", 1.0, 'NOISE', 'WAVE', None, 'Generated')
        print("WORKSPACE_UPGRADE_0_7_0_OK", flush=True)
    _, layer = selection(addon, material)
    assert layer[addon.layers.LAYER_ID] == layer_key
    pattern = addon.procedural.attached(layer, layer_key).node_tree
    pattern.nodes["Pattern"].inputs["Scale"].default_value = 3
    pattern.nodes["Pattern"].inputs["Distortion"].default_value = 3.5
    ramp = pattern.nodes["Color Ramp"].color_ramp
    ramp.elements[0].color = (0.05, 0.14, 0.4, 1)
    ramp.elements[1].color = (0.8, 0.25, 0.04, 1)

    seen = {}
    baked = {}
    baked_pbr = {}

    def observe(surface):
        def record(self, context):
            active = context.object.active_material if context.object else None
            if active and addon.materials.is_managed(active):
                seen[surface] = (context.workspace.name, ui_state(addon, active))
        return record

    def observe_bake(surface):
        def record(self, context):
            active = context.object.active_material if context.object else None
            if active and (image := active.get(addon.bake_proof.LAST_PROOF)):
                baked[surface] = (image.name, tuple(image.size))
            if active and (result := active.get(addon.bake_pbr.LAST_MATERIAL)):
                baked_pbr[surface] = result.name
        return record

    draw_hooks = [
        (addon.ui.TEXTURE_STUDIO_PT_layers, observe("sidebar")),
        (addon.ui.TEXTURE_STUDIO_PT_procedural, observe("sidebar_procedural")),
        (addon.ui.TEXTURE_STUDIO_PT_workspace_layers, observe("workspace")),
        (addon.ui.TEXTURE_STUDIO_PT_workspace_procedural, observe("procedural")),
        (addon.ui.TEXTURE_STUDIO_PT_bake, observe_bake("sidebar")),
        (addon.ui.TEXTURE_STUDIO_PT_workspace_bake, observe_bake("workspace")),
    ]
    for panel, hook in draw_hooks:
        panel.append(hook)

    browser_material = bpy.data.materials.new("Cobalt Swatch")
    browser_material.diffuse_color = (0.026, 0.12, 0.38, 1)
    principled = next(node for node in browser_material.node_tree.nodes if node.type == 'BSDF_PRINCIPLED')
    principled.inputs["Base Color"].default_value = browser_material.diffuse_color
    browser_material.asset_mark()
    browser_material.asset_generate_preview()
    with ZipFile(package) as archive:
        assert "assets/workspace.blend" in archive.namelist()
    with bpy.data.libraries.load(str(Path(addon.__file__).parent / "assets" / "workspace.blend")) as (source, _):
        assert source.workspaces == ["Maggioni Texture Studio"]
        assert not (source.scenes or source.objects or source.materials)

    viewport = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    sidebar = next(region for region in viewport.regions if region.type == 'UI')
    viewport.spaces.active.show_region_ui = True
    viewport.spaces.active.shading.type = 'MATERIAL'
    yield
    sidebar.active_panel_category = "Maggioni Texture Studio"
    for _ in range(10):
        yield
    capture(window, screenshots / "01-sidebar-before-workspace.png")
    assert seen["sidebar"] == (layout.name, ui_state(addon, material))
    yield from click(window, sidebar, 100, 43)
    for _ in range(10):
        yield
    target = window.workspace
    assert addon.workspace.is_texture_studio(target), target.name
    assert window.scene == scene and bpy.context.object == cube
    assert selection(addon, material)[1][addon.layers.LAYER_ID] == layer_key
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    browser = next(area for area in window.screen.areas if area.ui_type == 'ASSETS')
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    print("WORKSPACE_REGIONS", [(area.type, area.ui_type, area.width, area.height)
                                for area in window.screen.areas], inspector.spaces.active.context, flush=True)
    assert view.spaces.active.show_region_toolbar and not view.spaces.active.show_region_ui
    reference = browser.spaces.active.params.asset_library_reference
    assert any(entry.name == reference and Path(entry.path) == addon.library.directory()
               for entry in bpy.context.preferences.filepaths.asset_libraries)
    browser.spaces.active.params.asset_library_reference = 'LOCAL'
    assert inspector.spaces.active.context == 'TOOL'
    assert not target.use_pin_scene
    region = next(region for region in view.regions if region.type == 'WINDOW')
    with bpy.context.temp_override(window=window, area=view, region=region):
        assert bpy.ops.view3d.view_selected(use_all_regions=False) == {'FINISHED'}
    yield
    view.spaces.active.region_3d.view_distance *= 1.3
    view.spaces.active.overlay.show_overlays = False
    for _ in range(9):
        yield
    assert seen["workspace"] == (target.name, ui_state(addon, material)), seen
    assert seen["procedural"] == seen["workspace"], seen
    capture(window, screenshots / "02-workspace.png")
    print("WORKSPACE_LAYOUT_OK", flush=True)

    studio_sidebar = next(region for region in view.regions if region.type == 'UI')
    view.spaces.active.show_region_ui = True
    yield
    studio_sidebar.active_panel_category = "Maggioni Texture Studio"
    inspector_region = next(region for region in inspector.regions if region.type == 'WINDOW')

    def verify_live(label, surfaces=("sidebar", "workspace", "procedural")):
        expected = target.name, ui_state(addon, material)
        for _ in range(8):
            if all(seen.get(surface) == expected for surface in surfaces):
                return
            yield
        raise AssertionError((label, expected, seen))

    yield from verify_live("both surfaces in the Workspace")
    yield from click(window, inspector_region, 67, 459)
    yield
    capture(window, screenshots / "apply-mask-01-editable.png")
    with bpy.context.temp_override(window=window, area=view, region=region):
        assert bpy.ops.ed.undo_push(message="Before Apply Mask") == {'FINISHED'}
    seen.clear()
    yield from click(window, inspector_region, 187, 645)
    applied = addon.masks.attached(layer, layer_key)
    assert addon.masks.is_applied(applied)
    yield from verify_live("applied mask in both surfaces")
    capture(window, screenshots / "apply-mask-02-applied.png")
    with bpy.context.temp_override(window=window, area=view, region=region):
        assert bpy.ops.ed.undo() == {'FINISHED'}
    for _ in range(3):
        yield
    material = bpy.context.object.active_material
    _, layer = selection(addon, material)
    assert not addon.masks.is_applied(addon.masks.attached(layer, layer_key))
    with bpy.context.temp_override(window=window, area=view, region=region):
        assert bpy.ops.ed.redo() == {'FINISHED'}
    for _ in range(3):
        yield
    scene = window.scene
    cube = bpy.context.object
    material = cube.active_material
    _, layer = selection(addon, material)
    assert addon.masks.is_applied(addon.masks.attached(layer, layer_key))
    masks = addon.masks
    for editor, edit_region in ((inspector, inspector_region), (view, studio_sidebar)):
        with bpy.context.temp_override(window=window, area=editor, region=edit_region):
            assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
            assert bpy.ops.texture_studio.edit_mask(action='APPLY') == {'FINISHED'}
    head = masks.attached(layer, layer_key)
    assert len(masks.stack(head)) == 3
    seen.clear()
    yield from verify_live("three applied masks in both surfaces")
    capture(window, screenshots / "mask-stack-three-applied.png")
    with bpy.context.temp_override(window=window, area=view, region=studio_sidebar):
        for _ in range(2):
            assert bpy.ops.texture_studio.edit_mask(action='RESTORE') == {'FINISHED'}
            assert bpy.ops.texture_studio.edit_mask(action='REMOVE') == {'FINISHED'}
    print("WORKSPACE_THREE_MASK_STACK_OK", flush=True)
    yield from click(window, studio_sidebar, 193, 319)
    assert not addon.masks.is_applied(addon.masks.attached(layer, layer_key))
    yield from click(window, inspector_region, 67, 459)
    print("APPLY_MASK_WORKSPACE_SIDEBAR_UNDO_REDO_OK", flush=True)
    seen.clear()
    with bpy.context.temp_override(window=window, area=inspector, region=inspector_region):
        assert bpy.ops.texture_studio.edit_mask(action='SOURCE', source='NONE', slot='A') == {'FINISHED'}
    assert ui_state(addon, material)[3] == 'NONE'
    yield from verify_live("mask edited in the inspector")

    seen.clear()
    with bpy.context.temp_override(window=window, area=view, region=studio_sidebar):
        assert bpy.ops.texture_studio.edit_procedural(action='PATTERN', pattern='CHECKER') == {'FINISHED'}
    assert ui_state(addon, material)[4] == 'CHECKER'
    yield from verify_live("procedural edited in the N sidebar")

    seen.clear()
    with bpy.context.temp_override(window=window, area=inspector, region=inspector_region):
        assert bpy.ops.texture_studio.edit_procedural(action='PATTERN', pattern='SKIN') == {'FINISHED'}
    assert ui_state(addon, material)[4] == 'SKIN'
    yield from verify_live("Skin selected in the inspector")
    seen.clear()
    with bpy.context.temp_override(window=window, area=view, region=studio_sidebar):
        assert bpy.ops.texture_studio.edit_procedural(action='PATTERN', pattern='CHECKER') == {'FINISHED'}
    assert ui_state(addon, material)[4] == 'CHECKER'
    yield from verify_live("Skin replaced in the N sidebar")
    print("WORKSPACE_SKIN_SYNC_OK", flush=True)

    seen.clear()
    yield from click(window, inspector_region, 124, 295)
    assert ui_state(addon, material)[1] == "Base Coat", ui_state(addon, material)
    yield from verify_live("layer selected in the inspector")
    seen.clear()
    yield from click(window, studio_sidebar, 117, 77)
    assert ui_state(addon, material)[0] == layer_key, ui_state(addon, material)
    yield from verify_live("layer selected in the N sidebar")

    x, y = coordinates(studio_sidebar, 194, 234)
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
    yield
    seen.clear()
    for position in (180, 155, 130, 105):
        x, y = coordinates(studio_sidebar, position, 234)
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
        yield
    assert 0 < ui_state(addon, material)[2] < 1, ui_state(addon, material)
    yield from verify_live("opacity dragged in the N sidebar before release")
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
    yield
    before = screenshots / "03-live-sync.png"
    capture(window, before)
    print("WORKSPACE_BIDIRECTIONAL_LIVE_DRAW_OK", flush=True)

    seen.clear()
    with bpy.context.temp_override(window=window, area=inspector, region=inspector_region):
        assert bpy.ops.texture_studio.edit_procedural(action='SECOND_PATTERN', pattern='NOISE') == {'FINISHED'}
    assert ui_state(addon, material)[5] == ('NOISE', 'MIX')
    yield from verify_live("second pattern added in the inspector")
    seen.clear()
    with bpy.context.temp_override(window=window, area=view, region=studio_sidebar):
        assert bpy.ops.texture_studio.edit_procedural(action='COMBINE', combination='MULTIPLY') == {'FINISHED'}
    assert ui_state(addon, material)[5] == ('NOISE', 'MULTIPLY')
    yield from verify_live("combination set in the N sidebar")
    yield from click(window, inspector_region, 36, 791)
    yield from click(window, inspector_region, 21, 210)
    for _ in range(24):
        yield
    after = screenshots / "04-pattern-combination.png"
    capture(window, after)
    assert max(abs(a - b) for a, b in zip(viewport_samples(before), viewport_samples(after), strict=True)) > 0.03
    print("WORKSPACE_PATTERN_COMBINATION_SYNC_OK", flush=True)

    yield from click(window, inspector_region, 36, 383)
    yield from click(window, studio_sidebar, 12, 12)
    yield from click(window, studio_sidebar, 27, 185)
    projection_surfaces = ("sidebar_procedural", "procedural")
    seen.clear()
    with bpy.context.temp_override(window=window, area=view, region=studio_sidebar):
        assert bpy.ops.texture_studio.edit_procedural(action='PATTERN', pattern='BRICK') == {'FINISHED'}
        assert bpy.ops.texture_studio.edit_procedural(action='PROJECTION', projection='Triplanar') == {'FINISHED'}
    assert ui_state(addon, material)[6] == 'Triplanar'
    yield from verify_live("triplanar selected in the N sidebar", projection_surfaces)
    seen.clear()
    with bpy.context.temp_override(window=window, area=inspector, region=inspector_region):
        assert bpy.ops.texture_studio.edit_procedural(action='PROJECTION', projection='Object') == {'FINISHED'}
    assert ui_state(addon, material)[6] == 'Object'
    yield from verify_live("projection changed from the inspector", projection_surfaces)
    with bpy.context.temp_override(window=window, area=inspector, region=inspector_region):
        assert bpy.ops.texture_studio.edit_procedural(action='PROJECTION', projection='Triplanar') == {'FINISHED'}
    for _ in range(14):
        yield
    capture(window, screenshots / "05-triplanar.png")
    print("WORKSPACE_TRIPLANAR_SYNC_OK", flush=True)

    yield from click(window, inspector_region, 21, 238)
    yield from click(window, inspector_region, 21, 264)
    yield from click(window, studio_sidebar, 12, 39)
    with bpy.context.temp_override(window=window, area=inspector, region=inspector_region):
        assert bpy.ops.texture_studio.bake_proof() == {'FINISHED'}
    proof = material[addon.bake_proof.LAST_PROOF]
    assert proof.packed_file and tuple(proof.size) == (2048, 2048)
    for _ in range(8):
        if len(baked) == 2 and all(value == (proof.name, (2048, 2048)) for value in baked.values()):
            break
        yield
    else:
        raise AssertionError(("bake proof in both panels", baked))
    capture(window, screenshots / "07-bake-sync.png")
    print("WORKSPACE_BAKE_RESOLUTION_SYNC_OK", flush=True)

    with bpy.context.temp_override(window=window, area=inspector, region=inspector_region):
        assert bpy.ops.texture_studio.bake_pbr('INVOKE_DEFAULT') == {'RUNNING_MODAL'}
    for _ in range(3):
        yield
    capture(window, screenshots / "08-pbr-bake-dialog.png")
    window.event_simulate(type='ESC', value='PRESS')
    window.event_simulate(type='ESC', value='RELEASE')
    for _ in range(2):
        yield
    assert material.get(addon.bake_pbr.LAST_MATERIAL) is None

    settings = dict(resolution='512', samples=1, channels={"Base Color", "Alpha"})
    settings["directory"] = os.environ["TMP"]
    for area, region, source in ((inspector, inspector_region, 'STACK'), (view, studio_sidebar, 'LAYER')):
        with bpy.context.temp_override(window=window, area=area, region=region):
            assert bpy.ops.texture_studio.bake_pbr(source=source, prefix=source.lower(), **settings) == {'FINISHED'}
        result = material[addon.bake_pbr.LAST_MATERIAL]
        for _ in range(12):
            if baked_pbr == {"sidebar": result.name, "workspace": result.name}:
                break
            yield
        else:
            raise AssertionError(("PBR bake result in both panels", baked_pbr))
    capture(window, screenshots / "09-pbr-bake-sync.png")
    print("WORKSPACE_PBR_BAKE_SYNC_OK", flush=True)

    names = tuple(entry.name for entry in bpy.data.workspaces)
    browser.spaces.active.params.filter_search = "Cobalt"
    window.workspace = layout
    for _ in range(5):
        yield
    assert window.workspace == layout and window.scene == scene
    assert seen["sidebar"] == (layout.name, ui_state(addon, material))
    assert viewport.spaces.active.show_region_ui
    with bpy.context.temp_override(window=window, area=viewport, region=sidebar):
        assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    yield
    yield
    assert window.workspace == target and tuple(entry.name for entry in bpy.data.workspaces) == names
    assert browser.spaces.active.params.asset_library_reference == 'LOCAL'
    assert browser.spaces.active.params.filter_search == "Cobalt"

    expected = ui_state(addon, material)
    path = Path(os.environ["TMP"]) / "workspace-persistence.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True) == {'FINISHED'}
    yield
    yield
    window = bpy.context.window
    assert addon.workspace.is_texture_studio(window.workspace)
    assert tuple(entry.name for entry in bpy.data.workspaces) == names
    assert ui_state(addon, window.scene.objects["Cube"].active_material) == expected
    assert {area.type for area in window.screen.areas} == {'VIEW_3D', 'PROPERTIES', 'FILE_BROWSER'}
    proof = window.scene.objects["Cube"].active_material[addon.bake_proof.LAST_PROOF]
    assert proof.packed_file
    baked_result = window.scene.objects["Cube"].active_material[addon.bake_pbr.LAST_MATERIAL]
    assert all(node.image.packed_file for node in baked_result.node_tree.nodes if node.type == 'TEX_IMAGE')
    asset_area = next(area for area in window.screen.areas if area.ui_type == 'ASSETS')
    asset_area.type = 'IMAGE_EDITOR'
    asset_area.spaces.active.image = proof
    yield
    preview_region = next(region for region in asset_area.regions if region.type == 'WINDOW')
    with bpy.context.temp_override(window=window, area=asset_area, region=preview_region):
        assert bpy.ops.image.view_all(fit_view=True) == {'FINISHED'}
    yield
    capture(window, screenshots / "06-bake-proof.png")
    asset_area.ui_type = 'ASSETS'
    print("WORKSPACE_BAKE_PROOF_OK", flush=True)
    print("WORKSPACE_LAYOUT_REUSE_AND_REOPEN_OK", flush=True)

    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    inspector_region = next(region for region in inspector.regions if region.type == 'WINDOW')
    sidebar = next(region for region in view.regions if region.type == 'UI')
    viewport_window = next(region for region in view.regions if region.type == 'WINDOW')
    material = window.scene.objects["Cube"].active_material
    stack, active = selection(addon, material)
    assert not addon.layers.is_merged(active)
    ids = [node[addon.layers.LAYER_ID] for node in addon.layers.ordered(stack.node_tree)]
    yield from click(window, inspector_region, 50, 208)
    yield from click(window, sidebar, 14, 12)
    with bpy.context.temp_override(window=window, area=view, region=viewport_window):
        assert bpy.ops.ed.undo_push(message="Before Merge Layers") == {'FINISHED'}
    yield from click(window, inspector_region, 250, 410)
    for _ in range(4):
        yield
    capture(window, screenshots / "merge-01-dialog.png")
    window.event_simulate(type='RET', value='PRESS')
    window.event_simulate(type='RET', value='RELEASE')
    for _ in range(5):
        yield
    stack, merged = selection(addon, material)
    assert addon.layers.is_merged(merged)
    originals = addon.layers.ordered(stack.node_tree)[:-1]
    assert [node[addon.layers.LAYER_ID] for node in originals] == ids
    assert all(node.get(addon.layers.MERGED_INTO) == merged[addon.layers.LAYER_ID] for node in originals)
    capture(window, screenshots / "merge-02-result.png")
    with bpy.context.temp_override(window=window, area=view, region=viewport_window):
        assert bpy.ops.ed.undo() == {'FINISHED'}
    for _ in range(3):
        yield
    material = window.scene.objects["Cube"].active_material
    assert not addon.layers.is_merged(selection(addon, material)[1])
    with bpy.context.temp_override(window=window, area=view, region=viewport_window):
        assert bpy.ops.ed.redo() == {'FINISHED'}
    for _ in range(3):
        yield
    material = window.scene.objects["Cube"].active_material
    assert addon.layers.is_merged(selection(addon, material)[1])
    yield from click(window, sidebar, 125, 239)
    stack, active = selection(addon, material)
    assert [node[addon.layers.LAYER_ID] for node in addon.layers.ordered(stack.node_tree)] == ids
    assert not active.get(addon.layers.MERGED_INTO)
    print("MERGE_WORKSPACE_SIDEBAR_DIALOG_UNDO_REDO_OK", flush=True)

    x, y = coordinates(sidebar, 115, 98)
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='LEFT_SHIFT', value='PRESS', x=x, y=y, shift=True)
    yield
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y, shift=True)
    yield
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y, shift=True)
    yield
    window.event_simulate(type='LEFT_SHIFT', value='RELEASE', x=x, y=y)
    for _ in range(3):
        yield
    assert addon.merge.selection(material) == set(ids), addon.merge.selection(material)
    window.event_simulate(type='RIGHTMOUSE', value='PRESS', x=x, y=y)
    yield
    window.event_simulate(type='RIGHTMOUSE', value='RELEASE', x=x, y=y)
    for _ in range(4):
        yield
    capture(window, screenshots / "merge-03-context.png")
    scale = bpy.context.preferences.system.ui_scale
    x -= round(75 * scale)
    y -= round(54 * scale)
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
    for _ in range(3):
        yield
    assert addon.layers.is_merged(selection(addon, material)[1])
    assert not addon.merge.selection(material)
    print("MERGE_SHIFT_SELECTION_CONTEXT_OK", flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    package, screenshots = map(Path, sys.argv[sys.argv.index("--") + 1:])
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
        return 0.35

    bpy.app.timers.register(advance, first_interval=0.6, persistent=True)
