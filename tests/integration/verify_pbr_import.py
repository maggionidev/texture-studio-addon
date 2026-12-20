# SPDX-License-Identifier: GPL-3.0-or-later

"""Exercise the PBR import with local fixtures and optional real texture packages."""

import os
from pathlib import Path
import shutil
import sys
import traceback
from zipfile import ZipFile

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_library import active
from verify_text import configure_view
from verify_workspace import capture


def fixture(root):
    texture_folder = root / "texture-fixture"
    nested = texture_folder / "textures" / "maps"
    nested.mkdir(parents=True)
    image = bpy.data.images.new("PBR test image", width=8, height=8)
    image.pixels[:] = [.2, .45, .76, 1] * 64
    image.file_format = 'PNG'
    image.filepath_raw = str(root / "probe.png")
    image.save()
    bpy.data.images.remove(image)
    names = ("probe_diff_2k.png", "probe_gloss_2k.png", "probe_nor_dx_2k.png",
             "probe_arm_2k.png", "probe_ao_2k.png", "probe_disp_2k.png")
    for name in names:
        shutil.copyfile(root / "probe.png", nested / name)
    (texture_folder / "probe.blend").write_text("Non-image entries are never opened.")
    archive = root / "probe.zip"
    with ZipFile(archive, "w") as zip_file:
        for entry in texture_folder.rglob("*"):
            if entry.is_file():
                zip_file.write(entry, entry.relative_to(texture_folder).as_posix())
    ambiguous = root / "manual"
    ambiguous.mkdir()
    for name in ("image_A.png", "image_B.png"):
        shutil.copyfile(root / "probe.png", ambiguous / name)
    return texture_folder, archive, ambiguous


def material_state(addon):
    material = bpy.context.object.active_material
    stack, layer = active(addon)
    source = addon.pbr_maps.attached(layer, layer[addon.layers.LAYER_ID])
    return material, stack, layer, source


def expect_channels(addon, path, expected):
    scan = addon.pbr_files.scan(path)
    assert not scan.review, scan
    assert set(scan.channels) == set(expected), scan
    for channel, name in expected.items():
        assert scan.channels[channel].entry.name == name
    assert bpy.ops.texture_studio.import_pbr(filepath=str(path)) == {'FINISHED'}
    _, _, _, source = material_state(addon)
    assert {socket.name for socket in source.outputs} == set(expected)
    for node in source.node_tree.nodes:
        if node.type == 'TEX_IMAGE':
            assert node.image.packed_file
            assert node.image.size[:] == (2048, 2048)
    assert scan.channels["Normal"].operation == 'NONE'
    return scan


def background(package, paths):
    addon = install(package)
    root = Path(os.environ["TMP"])
    folder, archive, ambiguous = fixture(root)
    scan = addon.pbr_files.scan(folder)
    assert scan == addon.pbr_files.scan(archive)
    assert scan.channels["Roughness"].operation == 'INVERT'
    assert scan.channels["Normal"].operation == 'FLIP_GREEN'
    assert scan.channels["Metallic"].operation == 'BLUE'
    assert scan.channels["AO"].entry.name.endswith("probe_ao_2k.png")
    initial = bpy.context.object.active_material
    initial_name = initial.name if initial is not None else None
    assert bpy.ops.texture_studio.import_pbr(folder=True, directory=str(folder)) == {'FINISHED'}
    material, _, bottom, source = material_state(addon)
    assert any(node.type == 'COMBINE_COLOR' for node in source.node_tree.nodes)
    conversions = [node for node in source.node_tree.nodes if node.type == 'MATH'
                   and node.operation == 'SUBTRACT' and not node.inputs[0].is_linked]
    assert len(conversions) == 2
    assert bpy.ops.texture_studio.import_pbr(filepath=str(archive)) == {'FINISHED'}
    assert bpy.context.object.active_material == material
    _, stack, layer, source = material_state(addon)
    assert addon.layers.ordered(stack.node_tree) == [bottom, layer]
    assert bpy.ops.texture_studio.save_preset(title="Imported textures") == {'FINISHED'}
    key = next(key for key, title, _ in addon.library._entries(include_factory=False) if title == "Imported textures")
    assert bpy.ops.texture_studio.apply_preset(preset=key) == {'FINISHED'}
    _, stack, copied, copied_source = material_state(addon)
    assert addon.layers.ordered(stack.node_tree) == [bottom, layer, copied]
    assert copied_source.node_tree != source.node_tree

    assert addon.pbr_files.scan(ambiguous).review
    original_ids = addon.library._datablocks()
    assert bpy.ops.texture_studio.import_pbr(folder=True, directory=str(ambiguous)) == {'CANCELLED'}
    assert addon.library._datablocks() == original_ids
    assert bpy.ops.texture_studio.import_pbr(
        folder=True, directory=str(ambiguous), destination='MASK', name="Manual mask",
        maps=[{"name": "Base Color", "image": "image_A.png", "color_space": "AUTO", "transform": "NONE"}],
        mask_image="image_B.png", save_preset=True,
    ) == {'FINISHED'}
    mask = addon.masks.attached(copied, copied[addon.layers.LAYER_ID])
    image = addon.masks.source_nodes(mask, "A")[1].image
    assert image.name.startswith("image_B.png") and image.packed_file
    assert image.colorspace_settings.name == "Non-Color"

    invalid = root / "unsafe.zip"
    with ZipFile(invalid, "w") as zip_file:
        zip_file.write(root / "probe.png", "../probe_color.png")
    assert bpy.ops.texture_studio.import_pbr(filepath=str(invalid)) == {'CANCELLED'}
    assert bpy.context.object.active_material == material

    broken = root / "broken"
    broken.mkdir()
    shutil.copyfile(root / "probe.png", broken / "probe_color.png")
    (broken / "probe_rough.png").write_bytes(b"not an image")
    assert bpy.ops.texture_studio.import_pbr(folder=True, directory=str(broken)) == {'CANCELLED'}
    assert bpy.context.object.active_material == material
    assert len(addon.layers.ordered(stack.node_tree)) == 3

    saved = root / "pbr-import-reopen.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    shutil.rmtree(folder)
    archive.unlink()
    assert bpy.ops.wm.open_mainfile(filepath=str(saved)) == {'FINISHED'}
    _, stack, layer, source = material_state(addon)
    assert len(addon.layers.ordered(stack.node_tree)) == 3
    assert all(node.image.packed_file for node in source.node_tree.nodes if node.type == 'TEX_IMAGE')
    mask = addon.masks.attached(layer, layer[addon.layers.LAYER_ID])
    assert addon.masks.source_nodes(mask, "A")[1].image.packed_file
    assert bpy.ops.texture_studio.restore_material() == {'FINISHED'}
    assert bpy.context.object.active_material == (bpy.data.materials.get(initial_name) if initial_name else None)
    print("PBR_FOLDER_ZIP_MANUAL_MASK_LAYER_PRESET_REOPEN_SAFETY_OK", flush=True)

    if paths:
        concrete, stucco = paths
        expect_channels(addon, concrete, {
            "Base Color": "Concrete049_2K-PNG_Color.png", "Normal": "Concrete049_2K-PNG_NormalGL.png",
            "Height": "Concrete049_2K-PNG_Displacement.png", "Roughness": "Concrete049_2K-PNG_Roughness.png",
            "AO": "Concrete049_2K-PNG_AmbientOcclusion.png",
        })
        previous, _, concrete_layer, _ = material_state(addon)
        assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
        _, _, added, _ = material_state(addon)
        assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
        mask = addon.masks.attached(added, added[addon.layers.LAYER_ID])
        mask.inputs["Opacity"].default_value = .565
        result = expect_channels(addon, stucco, {
            "Base Color": "textures/white_stucco_02_diff_2k.jpg", "Normal": "textures/white_stucco_02_nor_gl_2k.exr",
            "Height": "textures/white_stucco_02_disp_2k.png", "Roughness": "textures/white_stucco_02_rough_2k.exr",
            "AO": "textures/white_stucco_02_ao_2k.jpg", "Metallic": "textures/white_stucco_02_arm_2k.jpg",
        })
        assert result.channels["Metallic"].operation == 'BLUE'
        material, stack, stucco_layer, _ = material_state(addon)
        assert material == previous
        assert addon.layers.ordered(stack.node_tree) == [concrete_layer, added, stucco_layer]
        assert addon.masks.attached(added, added[addon.layers.LAYER_ID]) == mask
        assert abs(mask.inputs["Opacity"].default_value - .565) < .001
        assert bpy.ops.texture_studio.import_pbr(filepath=str(stucco), destination='MATERIAL') == {'FINISHED'}
        assert bpy.context.object.active_material != previous
        assert bpy.ops.texture_studio.restore_material() == {'FINISHED'}
        assert bpy.context.object.active_material == previous
        assert addon.layers.ordered(stack.node_tree) == [concrete_layer, added, stucco_layer]
        ids = [item[addon.layers.LAYER_ID] for item in (concrete_layer, added, stucco_layer)]
        saved = root / "repeated-real-pbr-import.blend"
        assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
        assert bpy.ops.wm.open_mainfile(filepath=str(saved)) == {'FINISHED'}
        _, stack, _, _ = material_state(addon)
        order = addon.layers.ordered(stack.node_tree)
        assert [item[addon.layers.LAYER_ID] for item in order] == ids
        mask = addon.masks.attached(order[1], ids[1])
        assert abs(mask.inputs["Opacity"].default_value - .565) < .001
        print("PBR_AMBIENTCG_POLY_HAVEN_REAL_ZIPS_OK", flush=True)


def graphical(package, screenshots, paths):
    addon = install(package)
    root = Path(os.environ["TMP"])
    folder, archive, ambiguous = fixture(root)
    if paths:
        concrete, stucco = paths
    else:
        concrete = stucco = archive
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(12):
        yield
    window = bpy.context.window
    view = configure_view(window)
    region = next(item for item in view.regions if item.type == 'WINDOW')
    capture(window, screenshots / "01-before.png")
    with bpy.context.temp_override(area=view, region=region):
        assert bpy.ops.wm.drop_import_file('INVOKE_DEFAULT',
                                           directory=str(concrete.parent) + os.sep,
                                           files=[{"name": concrete.name}]) in ({'FINISHED'}, {'INTERFACE'})
    for _ in range(10):
        yield
    original, _, first, _ = material_state(addon)
    assert original.name.startswith(concrete.stem)
    with bpy.context.temp_override(area=view, region=region):
        assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
        assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
    _, _, added, _ = material_state(addon)
    for _ in range(8):
        yield
    capture(window, screenshots / "02-before-second-import.png")
    with bpy.context.temp_override(area=view, region=region):
        assert bpy.ops.wm.drop_import_file('INVOKE_DEFAULT',
                                           directory=str(stucco.parent) + os.sep,
                                           files=[{"name": stucco.name}]) in ({'FINISHED'}, {'INTERFACE'})
    for _ in range(10):
        yield
    material, stack, imported, _ = material_state(addon)
    assert material == original
    assert imported.label == stucco.stem
    assert addon.layers.ordered(stack.node_tree) == [first, added, imported]
    capture(window, screenshots / "03-after-second-import.png")

    window.workspace = bpy.data.workspaces["Layout"]
    for _ in range(10):
        yield
    view = configure_view(window)
    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(item for item in view.regions if item.type == 'UI')
    sidebar.active_panel_category = "Maggioni Texture Studio"
    with bpy.context.temp_override(area=view, region=sidebar):
        result = bpy.ops.texture_studio.import_pbr('INVOKE_DEFAULT', folder=True, directory=str(ambiguous))
        assert result == {'RUNNING_MODAL'}
    for _ in range(8):
        yield
    selector = next((item, area) for item in bpy.context.window_manager.windows
                    for area in item.screen.areas if area.type == 'FILE_BROWSER' and area.ui_type != 'ASSETS')
    dialog_window, dialog_area = selector
    dialog_region = next(item for item in dialog_area.regions if item.type == 'WINDOW')
    with bpy.context.temp_override(window=dialog_window, area=dialog_area, region=dialog_region):
        assert bpy.ops.file.execute() in ({'FINISHED'}, {'RUNNING_MODAL'})
    for _ in range(12):
        yield
    capture(window, screenshots / "04-manual-channel-dialog.png")
    window.event_simulate(type='ESC', value='PRESS')
    window.event_simulate(type='ESC', value='RELEASE')
    for _ in range(4):
        yield
    material, _, _, _ = material_state(addon)
    assert material == original
    print("PBR_WORKSPACE_FILE_HANDLER_AND_SIDEBAR_SELECTOR_REVIEW_OK", flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    package, *arguments = map(Path, sys.argv[sys.argv.index("--") + 1:])
    if bpy.app.background:
        background(package, arguments)
    else:
        screenshots, *paths = arguments
        screenshots.mkdir(parents=True, exist_ok=True)
        steps = graphical(package, screenshots, paths)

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
