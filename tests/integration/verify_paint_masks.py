# SPDX-License-Identifier: GPL-3.0-or-later

"""Validate Paint Masks through the native viewport and Image Editor."""

from array import array
import os
from pathlib import Path
import struct
import sys
import traceback

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_painting import region, stroke
from verify_workspace import capture, click


def mask_amount(image, *, alpha_only=False):
    pixels = array('f', [0]) * len(image.pixels)
    image.pixels.foreach_get(pixels)
    if alpha_only:
        return sum(pixels[3::4])
    return sum(color * alpha for color, alpha in zip(pixels[::4], pixels[3::4], strict=True))


def surface_color(path, view):
    shot = bpy.data.images.load(str(path))
    try:
        area = region(view)
        width = shot.size[0]
        x, y = area.x + area.width // 2, area.y + area.height // 2
        offset = 4 * (y * width + x)
        return tuple(shot.pixels[offset:offset + 3])
    finally:
        bpy.data.images.remove(shot)


def workflow(package, screenshots):
    addon = install(package)
    window = bpy.context.window
    layout = window.workspace
    cube = bpy.context.object
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    material = cube.active_material
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    _, stack, conflict = addon.layers.inspect(material)
    assert stack and not conflict
    tree = stack.node_tree

    def active():
        return addon.layers.active(material, tree)

    base = active()
    base.inputs["Base Color"].default_value = (0.02, 0.08, 0.57, 1)
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    layer = active()
    layer.label = "Red Coat"
    layer.inputs["Base Color"].default_value = (0.68, 0.02, 0.015, 1)
    layer_id = layer[addon.layers.LAYER_ID]

    seen = {}

    def observe(surface):
        def draw(_self, context):
            if context.object == cube:
                seen[surface] = tuple(node.image.name for node in addon.layers.paint_targets(active()))
        return draw

    hooks = ((addon.ui.TEXTURE_STUDIO_PT_layers, observe("sidebar")),
             (addon.ui.TEXTURE_STUDIO_PT_workspace_layers, observe("workspace")))
    for panel, hook in hooks:
        panel.append(hook)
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
    region(view, 'UI').active_panel_category = 'Maggioni Texture Studio'

    with bpy.context.temp_override(window=window, area=inspector, region=region(inspector)):
        assert bpy.ops.texture_studio.add_paint_mask(slot='A', resolution='256') == {'FINISHED'}
    mask = addon.masks.attached(layer, layer_id)
    texture = addon.masks.paint_node(mask, "A")
    image = texture.image
    assert addon.masks.source_type(mask, "A") == 'PAINT'
    assert tuple(image.size) == (256, 256) and image.colorspace_settings.name == 'Non-Color'
    assert mask_amount(image) == 0
    assert material.texture_paint_images[material.paint_active_slot] == image
    assert cube.mode == 'TEXTURE_PAINT'
    paint = bpy.context.tool_settings.image_paint
    brush = paint.brush
    settings = paint.unified_paint_settings if brush.use_unified_size else brush
    settings.size = 52
    settings = paint.unified_paint_settings if brush.use_unified_strength else brush
    settings.strength = 1

    for _ in range(8):
        yield
    assert seen == {"workspace": (image.name,), "sidebar": (image.name,)}, seen
    before = screenshots / "01-black-mask.png"
    capture(window, before)
    lower = surface_color(before, view)
    assert lower[2] > lower[0] + 0.08, lower

    yield from click(window, region(view, 'UI'), 170, 424)
    yield from stroke(window, view)
    revealed = mask_amount(image)
    assert revealed > 10, revealed
    for _ in range(4):
        yield
    after = screenshots / "02-white-reveals.png"
    capture(window, after)
    upper = surface_color(after, view)
    assert upper[0] > upper[2] + 0.08, upper

    yield from click(window, region(view, 'UI'), 60, 424)
    yield from stroke(window, view)
    hidden = mask_amount(image)
    assert hidden < revealed * 0.8, (hidden, revealed)
    capture(window, screenshots / "03-black-hides.png")

    with bpy.context.temp_override(window=window, area=view, region=region(view, 'UI')):
        assert bpy.ops.texture_studio.paint_layer(action='WHITE', target='A') == {'FINISHED'}
    yield from stroke(window, view, x_offset=18)
    visible = mask_amount(image)
    brush.blend = 'ERASE_ALPHA'
    yield from stroke(window, view, x_offset=18)
    erased = mask_amount(image)
    assert erased < visible * 0.9, (erased, visible)
    with bpy.context.temp_override(window=window, area=view, region=region(view, 'UI')):
        assert bpy.ops.texture_studio.paint_layer(action='WHITE', target='A') == {'FINISHED'}
        assert bpy.ops.texture_studio.paint_layer(action='IMAGE', target='A') == {'FINISHED'}
    editor = next(area for area in window.screen.areas if area.type == 'IMAGE_EDITOR')
    assert editor.spaces.active.image == image and editor.spaces.active.mode == 'PAINT'
    assert material.texture_paint_images[material.paint_active_slot] == image
    with bpy.context.temp_override(window=window, area=editor, region=region(editor)):
        assert bpy.ops.image.view_all(fit_view=True) == {'FINISHED'}
    for _ in range(6):
        yield
    yield from stroke(window, editor, x_offset=-24)
    final = mask_amount(image)
    assert final > erased + 10, (final, erased)
    capture(window, screenshots / "04-paint-mask-2d.png")

    window.workspace = layout
    for _ in range(5):
        yield
    assert window.workspace == layout and active()[addon.layers.LAYER_ID] == layer_id
    window.workspace = studio
    for _ in range(5):
        yield
    assert window.workspace == studio and editor.spaces.active.image == image
    for panel, hook in hooks:
        panel.remove(hook)
    path = Path(os.environ["TMP"]) / "paint-mask-persistence.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True) == {'FINISHED'}
    yield
    cube = bpy.context.object
    material = cube.active_material
    _, stack, conflict = addon.layers.inspect(material)
    assert not conflict
    tree = stack.node_tree
    layer = active()
    mask = addon.masks.attached(layer, layer_id)
    image = addon.masks.paint_node(mask, "A").image
    assert image.packed_file and abs(mask_amount(image) - final) < 0.03
    assert bpy.ops.texture_studio.paint_layer(action='EXIT') == {'FINISHED'}

    output = path.with_name("paint-mask-export.png")
    capture(bpy.context.window, screenshots / "04-export-mask-controls.png")
    assert bpy.ops.texture_studio.export_mask(filepath=str(output), resolution='512',
                                              png_depth='8') == {'FINISHED'}
    assert struct.unpack(">IIBB", output.read_bytes()[16:26]) == (512, 512, 8, 0)
    exported = bpy.data.images.load(str(output), check_existing=False)
    exported.colorspace_settings.name = "Non-Color"
    assert 10 < mask_amount(exported) < 512 * 512 * 0.9
    bpy.data.images.remove(exported)
    assert addon.masks.paint_node(mask, "A").image == image
    assert abs(mask_amount(image) - final) < 0.03

    assert bpy.ops.texture_studio.mask_to_fill_layer() == {'FINISHED'}
    mask_fill = active()
    copied_mask = addon.masks.attached(mask_fill, mask_fill[addon.layers.LAYER_ID])
    copied_image = addon.masks.paint_node(copied_mask, "A").image
    assert copied_image != image and abs(mask_amount(copied_image) - final) < 0.03
    assert addon.layers.ordered(tree)[-1] == mask_fill
    assert bpy.ops.texture_studio.set_layer_channel(channel="Base Color", enabled=False) == {'FINISHED'}
    assert bpy.ops.texture_studio.set_layer_channel(channel="Height", enabled=True) == {'FINISHED'}
    assert bpy.ops.texture_studio.set_layer_blend(channel="Height", mode='SUBTRACT') == {'FINISHED'}
    assert addon.blends.mode(mask_fill.node_tree, "Height") == 'SUBTRACT'
    for _ in range(3):
        yield
    capture(bpy.context.window, screenshots / "05-mask-to-fill-layer.png")
    assert bpy.ops.texture_studio.edit_layers(action='REMOVE') == {'FINISHED'}
    assert active() == layer

    assert bpy.ops.texture_studio.edit_mask(action='SOURCE', slot='B', source='NOISE') == {'FINISHED'}
    assert addon.masks.source_type(mask, "B") == 'NOISE'
    assert bpy.ops.texture_studio.edit_layers(action='DUPLICATE') == {'FINISHED'}
    copy = active()
    duplicate = addon.masks.attached(copy, copy[addon.layers.LAYER_ID])
    copied = addon.masks.paint_node(duplicate, "A").image
    assert copied != image and abs(mask_amount(copied) - final) < 0.03
    assert addon.masks.source_type(duplicate, "B") == 'NOISE'
    assert bpy.ops.texture_studio.edit_mask(action='PREVIEW') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_mask(action='RETURN') == {'FINISHED'}
    view = next(area for area in bpy.context.screen.areas if area.type == 'VIEW_3D')
    editor = next(area for area in bpy.context.screen.areas if area.type == 'IMAGE_EDITOR')
    with bpy.context.temp_override(area=view, region=region(view, 'UI')):
        assert bpy.ops.texture_studio.paint_layer(action='IMAGE', target='A') == {'FINISHED'}
        assert editor.spaces.active.image == copied
        assert bpy.ops.texture_studio.edit_mask(action='SOURCE', slot='A', source='NONE') == {'FINISHED'}
        assert editor.spaces.active.mode == 'VIEW'
        assert bpy.ops.texture_studio.edit_mask(action='SOURCE', slot='A', source='PAINT') == {'FINISHED'}
    assert addon.masks.paint_node(duplicate, "A").image == copied
    assert bpy.ops.texture_studio.edit_mask(action='REMOVE') == {'FINISHED'}
    assert addon.masks.attached(layer, layer_id) is not None

    assert bpy.ops.texture_studio.add_paint_layer(resolution='256') == {'FINISHED'}
    color_layer = active()
    color = addon.painting.image_node(color_layer).image
    assert bpy.ops.texture_studio.paint_layer(action='EXIT') == {'FINISHED'}
    assert bpy.ops.texture_studio.add_paint_mask(slot='A', resolution='256') == {'FINISHED'}
    paint_mask = addon.masks.attached(color_layer, color_layer[addon.layers.LAYER_ID])
    color_mask = addon.masks.paint_node(paint_mask, 'A').image
    with bpy.context.temp_override(area=view, region=region(view, 'UI')):
        assert bpy.ops.texture_studio.paint_layer(action='PAINT', target='COLOR') == {'FINISHED'}
        assert material.texture_paint_images[material.paint_active_slot] == color
        assert bpy.ops.texture_studio.paint_layer(action='IMAGE', target='A') == {'FINISHED'}
        assert material.texture_paint_images[material.paint_active_slot] == color_mask
        assert editor.spaces.active.image == color_mask
        assert bpy.ops.texture_studio.paint_layer(action='PACK', target='A') == {'FINISHED'}
    assert color_mask.packed_file
    print("PAINT_MASK_REVEAL_HIDE_ERASE_2D_AND_PERSISTENCE_OK", flush=True)

    assert bpy.ops.texture_studio.paint_layer(action='EXIT') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_mask(action='SOURCE', slot='A', source='NOISE') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_mask(action='PREVIEW') == {'FINISHED'}
    for _ in range(5):
        yield
    before = screenshots / "06-noise-before-eraser.png"
    capture(bpy.context.window, before)
    original = surface_color(before, view)
    with bpy.context.temp_override(area=view, region=region(view, 'UI')):
        assert bpy.ops.texture_studio.add_paint_mask(slot='A', resolution='256', eraser=True) == {'FINISHED'}
    eraser = addon.masks.eraser_node(paint_mask, "A").image
    opaque = 256 * 256
    assert mask_amount(eraser, alpha_only=True) == opaque
    assert addon.masks.source_type(paint_mask, "A") == 'NOISE'
    assert addon.masks.paint_node(paint_mask, "A").image == color_mask
    assert material.texture_paint_images[material.paint_active_slot] == eraser
    assert bpy.context.tool_settings.image_paint.brush.blend == 'ERASE_ALPHA'
    assert editor.spaces.active.image == eraser
    yield from stroke(bpy.context.window, view)
    cut = mask_amount(eraser, alpha_only=True)
    assert cut < opaque - 10, (cut, opaque)
    for _ in range(4):
        yield
    after = screenshots / "07-noise-erased.png"
    capture(bpy.context.window, after)
    erased_color = surface_color(after, view)
    assert sum(erased_color) < sum(original) * 0.7, (original, erased_color)

    with bpy.context.temp_override(area=view, region=region(view, 'UI')):
        assert bpy.ops.texture_studio.paint_layer(action='IMAGE', target='A') == {'FINISHED'}
    with bpy.context.temp_override(area=editor, region=region(editor)):
        assert bpy.ops.image.view_all(fit_view=True) == {'FINISHED'}
    for _ in range(5):
        yield
    yield from stroke(bpy.context.window, editor, x_offset=-24)
    final_cut = mask_amount(eraser, alpha_only=True)
    assert final_cut < cut - 10, (final_cut, cut)
    bpy.context.tool_settings.image_paint.brush.blend = 'ADD_ALPHA'
    yield from stroke(bpy.context.window, editor, x_offset=-24)
    restored = mask_amount(eraser, alpha_only=True)
    assert restored > final_cut + 10, (restored, final_cut)
    capture(bpy.context.window, screenshots / "08-noise-eraser-2d.png")

    window = bpy.context.window
    studio = window.workspace
    window.workspace = bpy.data.workspaces['Layout']
    for _ in range(5):
        yield
    assert window.workspace.name == 'Layout'
    assert material.texture_paint_images[material.paint_active_slot] == eraser
    window.workspace = studio
    for _ in range(5):
        yield
    assert editor.spaces.active.image == eraser
    eraser_name = eraser.name
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True) == {'FINISHED'}
    yield
    eraser = bpy.data.images[eraser_name]
    assert eraser.packed_file and abs(mask_amount(eraser, alpha_only=True) - restored) < 0.03
    print("NOISE_MASK_ERASER_RESTORE_3D_2D_AND_REOPEN_OK", flush=True)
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
        return 0.20

    bpy.app.timers.register(advance, first_interval=1.0, persistent=True)
