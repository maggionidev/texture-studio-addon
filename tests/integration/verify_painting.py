# SPDX-License-Identifier: GPL-3.0-or-later

"""Exercise native Paint Layer strokes, erasing and persistence in a disposable GUI."""

from array import array
import os
from pathlib import Path
import sys
import traceback

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_workspace import capture, click


def coverage(image):
    pixels = array('f', [0]) * len(image.pixels)
    image.pixels.foreach_get(pixels)
    return sum(pixels[3::4])


def region(area, kind='WINDOW'):
    return next(entry for entry in area.regions if entry.type == kind)


def stroke(window, area, x_offset=0):
    surface = region(area)
    x = surface.x + surface.width // 2 + x_offset
    y = surface.y + surface.height // 2
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
    yield
    for dx in (4, 8, 12, 16):
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x + dx, y=y)
        yield
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x + 16, y=y)
    yield


def workflow(package, screenshots):
    addon = install(package)
    window = bpy.context.window
    layout = window.workspace
    cube = bpy.context.object
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    material = cube.active_material
    _, stack, conflict = addon.layers.inspect(material)
    assert not conflict
    tree = stack.node_tree
    base = addon.layers.active(material, tree)
    base.inputs["Base Color"].default_value = (0.04, 0.18, 0.42, 1)

    seen = {}

    def active_image_name():
        layer = addon.layers.active(material, tree)
        node = addon.painting.image_node(layer)
        return node.image.name if node else None

    def observe(surface):
        def draw(_self, context):
            if context.object == cube:
                seen[surface] = active_image_name()
        return draw

    draw_hooks = ((addon.ui.TEXTURE_STUDIO_PT_layers, observe("sidebar")),
                  (addon.ui.TEXTURE_STUDIO_PT_workspace_layers, observe("workspace")))
    for panel, hook in draw_hooks:
        panel.append(hook)
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(5):
        yield
    studio = window.workspace
    assert addon.workspace.is_texture_studio(studio)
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
        assert bpy.ops.texture_studio.add_paint_layer(resolution='256') == {'FINISHED'}
    layer = addon.layers.active(material, tree)
    image = addon.painting.image_node(layer).image
    assert tuple(image.size) == (256, 256) and coverage(image) == 0
    assert cube.mode == 'TEXTURE_PAINT'
    assert view.spaces.active.show_region_toolbar
    assert material.texture_paint_images[material.paint_active_slot] == image
    brush = bpy.context.tool_settings.image_paint.brush
    brush.blend = 'MIX'
    unified = bpy.context.tool_settings.image_paint.unified_paint_settings
    for name, value in (("color", (0.95, 0.04, 0.02)), ("size", 30), ("strength", 1.0)):
        settings = unified if getattr(brush, f"use_unified_{name}") else brush
        setattr(settings, name, value)
    for _ in range(8):
        yield
    capture(window, screenshots / "01-before-stroke.png")
    yield from stroke(window, view)
    painted = coverage(image)
    assert painted > 10, painted
    capture(window, screenshots / "02-painted.png")

    brush.blend = 'ERASE_ALPHA'
    yield from stroke(window, view)
    erased = coverage(image)
    assert erased < painted * 0.8, (painted, erased)
    capture(window, screenshots / "03-erased.png")

    brush.blend = 'MIX'
    yield from stroke(window, view, x_offset=18)
    preserved = coverage(image)
    assert preserved > 10
    with bpy.context.temp_override(window=window, area=view, region=region(view, 'UI')):
        assert bpy.ops.texture_studio.add_paint_layer(resolution='512') == {'FINISHED'}
    other = addon.painting.image_node(addon.layers.active(material, tree)).image
    assert coverage(other) == 0 and coverage(image) == preserved
    assert material.texture_paint_images[material.paint_active_slot] == other
    for _ in range(6):
        yield
    assert seen == {"sidebar": other.name, "workspace": other.name}, seen
    assert material.texture_paint_images[material.paint_active_slot] == other
    yield from stroke(window, view, x_offset=45)
    other_painted = coverage(other)
    assert other_painted > 10 and coverage(image) == preserved

    with bpy.context.temp_override(window=window, area=inspector, region=region(inspector)):
        setattr(material, addon.layers.ACTIVE_INDEX, tree.nodes.find(layer.name))
    for _ in range(6):
        yield
    assert material.texture_paint_images[material.paint_active_slot] == image
    assert seen == {"sidebar": image.name, "workspace": image.name}, seen

    with bpy.context.temp_override(window=window, area=view, region=region(view, 'UI')):
        assert bpy.ops.texture_studio.paint_layer(action='IMAGE') == {'FINISHED'}
    editor = next(area for area in window.screen.areas if area.type == 'IMAGE_EDITOR')
    assert editor.spaces.active.mode == 'PAINT' and editor.spaces.active.image == image
    with bpy.context.temp_override(window=window, area=editor, region=region(editor)):
        assert bpy.ops.image.view_all(fit_view=True) == {'FINISHED'}
    for _ in range(6):
        yield
    yield from stroke(window, editor, x_offset=-24)
    final = coverage(image)
    assert final > preserved and coverage(other) == other_painted, (final, preserved)
    capture(window, screenshots / "04-paint-2d.png")
    # Keep the action row visible even when the graphical profile starts in a smaller window.
    view.spaces.active.show_region_asset_shelf = False
    for _ in range(3):
        yield
    sidebar = region(view, 'UI')
    for x, y, filename in (
        (100, 378, "05-pack-confirmation.png"),
        (65, 354, "06-paint-3d-confirmation.png"),
        (175, 354, "07-paint-2d-confirmation.png"),
    ):
        yield from click(window, sidebar, x, y)
        capture(window, screenshots / filename)
    assert image.packed_file

    window.workspace = layout
    for _ in range(5):
        yield
    assert window.workspace == layout and active_image_name() == image.name
    window.workspace = studio
    for _ in range(5):
        yield
    assert window.workspace == studio
    path = Path(os.environ["TMP"]) / "paint-persistence.blend"
    names = image.name, other.name
    for panel, hook in draw_hooks:
        panel.remove(hook)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True) == {'FINISHED'}
    yield
    image, other = (bpy.data.images[name] for name in names)
    assert image.packed_file and other.packed_file
    assert abs(coverage(image) - final) < 0.02 and abs(coverage(other) - other_painted) < 0.02
    cube = bpy.context.scene.objects["Cube"]
    material = cube.active_material
    _, stack, conflict = addon.layers.inspect(material)
    assert not conflict and addon.painting.image_node(addon.layers.active(material, stack.node_tree)).image == image
    assert addon.workspace.is_texture_studio(bpy.context.workspace)
    assert any(area.type == 'IMAGE_EDITOR' for area in bpy.context.screen.areas)
    assert bpy.ops.texture_studio.paint_layer(action='EXIT') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_layers(action='DUPLICATE') == {'FINISHED'}
    duplicate = addon.painting.image_node(addon.layers.active(material, stack.node_tree)).image
    assert duplicate != image and abs(coverage(duplicate) - final) < 0.02
    bpy.ops.mesh.primitive_plane_add(calc_uvs=False)
    assert not bpy.context.object.data.uv_layers
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    assert bpy.ops.texture_studio.add_paint_layer(resolution='256') == {'CANCELLED'}
    assert addon.layers.inspect(bpy.context.object.active_material)[1] is None
    print("PAINT_NATIVE_STROKES_ERASE_ISOLATION_SYNC_PERSISTENCE_OK", flush=True)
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
