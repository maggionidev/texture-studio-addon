# SPDX-License-Identifier: GPL-3.0-or-later

"""Check geometry fills and the viewport workflow with Blender's own undo."""

import os
from pathlib import Path
import sys
import traceback

import bpy
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_painting import region
from verify_workspace import capture


UVS = (
    ((.05, .10), (.18, .10), (.18, .30), (.05, .30)),
    ((.18, .10), (.31, .10), (.31, .30), (.18, .30)),
    ((.40, .10), (.54, .10), (.54, .30), (.40, .30)),
    ((.60, .10), (.76, .10), (.66, .30)),
    ((.81, .10), (.96, .10), (.96, .25), (.87, .30), (.81, .22)),
)
PROBES = ((.11, .2), (.24, .2), (.47, .2), (.66, .15), (.88, .19))


def model():
    points = [(x, y, 0) for x in (-3, -2, -1, 0) for y in (-1, 1)]
    points += [(1,-1,0),(2,-1,0),(1.5,1,0),(3,-1,0),(4,-1,0),(4,.45,0),(3.65,1,0),(3,.4,0)]
    faces = [(0,2,3,1),(2,4,5,3),(4,6,7,5),(8,9,10),(11,12,13,14,15)]
    mesh = bpy.data.meshes.new("Separated panels")
    mesh.from_pydata(points, (), faces)
    mesh.update()
    uv = mesh.uv_layers.new(name="Bucket UV")
    for face, coordinates in zip(mesh.polygons, UVS, strict=True):
        for loop, value in zip(face.loop_indices, coordinates, strict=True):
            uv.uv[loop].vector = value
    obj = bpy.data.objects.new("Bucket fixture",mesh)
    bpy.context.collection.objects.link(obj)
    for existing in bpy.context.selected_objects:
        existing.select_set(False)
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    assert bpy.ops.texture_studio.add_paint_layer(resolution='256') == {'FINISHED'}
    assert bpy.ops.texture_studio.paint_layer(action='EXIT') == {'FINISHED'}
    return obj


def current(addon, target='COLOR'):
    material = bpy.context.object.active_material
    _, stack, error = addon.layers.inspect(material)
    assert stack and not error
    layer = addon.layers.active(material, stack.node_tree)
    return addon.layers.paint_target(layer, target).image


def pixel(image, location):
    u, v = location
    w, h = image.size
    offset = 4 * (int(v*h) * w + int(u*w))
    return tuple(image.pixels[offset:offset+4])


def pattern(image):
    return tuple(round(pixel(image, point)[3]) for point in PROBES)


def fill(**kwargs):
    return bpy.ops.texture_studio.bucket_fill(color=(1, 0, 0), **kwargs)


def background(package):
    addon = install(package)
    obj = model()
    blank = (0, 0, 0, 0, 0)
    assert pattern(current(addon)) == blank
    assert bpy.ops.texture_studio.bucket_fill(mode='FULL', color=(.25,.5,.75)) == {'FINISHED'}
    assert pattern(current(addon)) == (1,1,1,1,1)
    rgb = pixel(current(addon), (.99,.99))[:3]
    assert all(abs(a-b) < .008 for a,b in zip(rgb, (.537,.735,.881), strict=True)), rgb
    assert fill(mode='FULL', action='REMOVE') == {'FINISHED'}
    for mode, seed, expected in (
        ('POLYGON', 4, (0, 0, 0, 0, 1)),
        ('ISLAND', 0, (1, 1, 0, 0, 0)),
        ('MESH', 2, (1, 1, 1, 0, 0)),
    ):
        assert fill(mode=mode, face_index=seed, margin=0) == {'FINISHED'}
        assert pattern(current(addon)) == expected
        assert fill(mode='FULL', action='REMOVE') == {'FINISHED'}
        assert pattern(current(addon)) == blank

    for face in obj.data.polygons:
        face.select = face.index in {1, 3}
    assert fill(mode='SELECTION', margin=0) == {'FINISHED'}
    assert pattern(current(addon)) == (0, 1, 0, 1, 0)
    assert fill(mode='FULL', action='REMOVE') == {'FINISHED'}

    outside = (.044, .20)
    assert pixel(current(addon), outside)[3] == 0
    assert fill(mode='POLYGON', face_index=0, margin=3) == {'FINISHED'}
    assert pixel(current(addon), outside)[3] == 1
    assert pixel(current(addon), (.185,.20))[3] == 0
    assert fill(mode='FULL', action='REMOVE') == {'FINISHED'}

    uv = obj.data.uv_layers.active
    loop = obj.data.polygons[3].loop_start
    uv.uv[loop].vector = (1.2, .1)
    assert fill(mode='POLYGON', face_index=0, margin=0) == {'CANCELLED'}
    assert pattern(current(addon)) == blank
    for loop, value in zip(obj.data.polygons[3].loop_indices, ((.07,.12),(.15,.12),(.11,.28)), strict=True):
        uv.uv[loop].vector=value
    assert fill(mode='POLYGON', face_index=0, margin=0) == {'FINISHED'}
    image = current(addon)
    assert pixel(image, (.11,.20))[3] == 0 and pixel(image, (.06,.20))[3] == 1
    assert image.packed_file
    assert fill(mode='FULL', action='REMOVE') == {'FINISHED'}
    for loop, value in zip(obj.data.polygons[3].loop_indices, UVS[3], strict=True):
        uv.uv[loop].vector = value
    for loop, value in zip(obj.data.polygons[2].loop_indices, UVS[0], strict=True):
        uv.uv[loop].vector = value
    assert fill(mode='POLYGON', face_index=0, margin=0) == {'CANCELLED'}
    assert pattern(current(addon)) == blank
    for loop, value in zip(obj.data.polygons[2].loop_indices, UVS[2], strict=True):
        uv.uv[loop].vector = value
    obj.data.materials.append(bpy.data.materials.new("Other slot"))
    obj.data.polygons[2].material_index = 1
    assert fill(mode='MESH', face_index=0, margin=0) == {'FINISHED'}
    assert pattern(current(addon)) == (1,1,0,0,0)
    assert fill(mode='FULL', action='REMOVE') == {'FINISHED'}
    obj.data.polygons[2].material_index = 0

    assert bpy.ops.texture_studio.add_paint_mask(resolution='256') == {'FINISHED'}
    assert bpy.ops.texture_studio.paint_layer(action='EXIT') == {'FINISHED'}
    assert bpy.ops.texture_studio.bucket_fill(target='A', mode='POLYGON', face_index=3,
                                              margin=0, value=.5) == {'FINISHED'}
    mask = current(addon, 'A')
    sample = pixel(mask, PROBES[3])
    assert abs(sample[0] - .5) < .005 and sample[3] == 1
    assert pixel(mask, PROBES[4]) == (0,0,0,1)
    assert pattern(current(addon)) == blank
    assert bpy.ops.texture_studio.bucket_fill(target='A', mode='POLYGON', face_index=3,
                                              margin=0, action='REMOVE') == {'FINISHED'}
    assert pixel(current(addon, 'A'), PROBES[3])[3] == 0
    path = Path(os.environ["TMP"]) / "bucket.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(path)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(path)) == {'FINISHED'}
    assert pixel(current(addon, 'A'), PROBES[3])[3] == 0
    print("BUCKET_SCOPE_MASK_MARGIN_OVERLAP_REOPEN_OK", flush=True)


def viewport_click(window, view, surface, center):
    loc = location_3d_to_region_2d(surface, view.spaces.active.region_3d, Vector((center, 0, 0)))
    x, y = int(loc.x)+surface.x, int(loc.y)+surface.y
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
    yield
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
    for _ in range(6):
        yield


def gui(package, screenshots):
    addon = install(package)
    window = bpy.context.window
    conventional = window.workspace
    model()
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(6):
        yield
    workspace = window.workspace
    assert addon.workspace.is_texture_studio(workspace)
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    view.spaces.active.show_region_ui = True
    view.spaces.active.overlay.show_overlays = False
    surface = region(view)
    with bpy.context.temp_override(area=view, region=surface):
        assert bpy.ops.view3d.view_axis(type='TOP') == {'FINISHED'}
        assert bpy.ops.view3d.view_selected(use_all_regions=False) == {'FINISHED'}
    yield
    region(view, 'UI').active_panel_category = 'Maggioni Texture Studio'
    for _ in range(7):
        yield
    capture(window, screenshots / "01-before-fill.png")
    with bpy.context.temp_override(area=inspector, region=region(inspector)):
        assert bpy.ops.texture_studio.bucket_fill('INVOKE_DEFAULT', mode='POLYGON',
                                                   margin=0, color=(1,0,0)) == {'RUNNING_MODAL'}
    for _ in range(3):
        yield
    capture(window, screenshots / "02-bucket-settings.png")
    window.event_simulate(type='RET', value='PRESS')
    yield
    window.event_simulate(type='RET', value='RELEASE')
    yield
    yield from viewport_click(window, view, surface, -2.5)
    assert pattern(current(addon)) == (1,0,0,0,0), pattern(current(addon))
    assert addon.bucket_tool.active_fill(window).mode == 'POLYGON'
    yield from viewport_click(window, view, surface, -1.5)
    assert pattern(current(addon)) == (1,1,0,0,0)
    capture(window, screenshots / "03-polygon-filled.png")

    with bpy.context.temp_override(area=inspector, region=region(inspector)):
        assert bpy.ops.texture_studio.bucket_fill('INVOKE_DEFAULT') == {'CANCELLED'}
    yield
    assert addon.bucket_tool.active_fill(window) is None
    assert pattern(current(addon)) == (1,1,0,0,0)

    with bpy.context.temp_override(area=view, region=surface):
        assert bpy.ops.ed.undo() == {'FINISHED'}
    for _ in range(5):
        yield
    assert pattern(current(addon)) == (1,0,0,0,0)
    with bpy.context.temp_override(area=view, region=surface):
        assert bpy.ops.ed.undo() == {'FINISHED'}
    for _ in range(5):
        yield
    assert pattern(current(addon)) == (0,0,0,0,0)
    capture(window, screenshots / "04-undo.png")
    with bpy.context.temp_override(area=view, region=surface):
        assert bpy.ops.ed.redo() == {'FINISHED'}
    for _ in range(5):
        yield
    assert pattern(current(addon)) == (1,0,0,0,0)
    # A regular viewport click can add its own selection undo step.
    # Verify the inactive click after checking the fill history.
    yield from viewport_click(window, view, surface, 1.5)
    assert addon.bucket_tool.active_fill(window) is None
    assert pattern(current(addon)) == (1,0,0,0,0)

    window.workspace = conventional
    for _ in range(5):
        yield
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    view.spaces.active.show_region_ui = True
    yield
    sidebar = region(view, 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    with bpy.context.temp_override(area=view, region=sidebar):
        assert bpy.ops.texture_studio.bucket_fill('EXEC_DEFAULT', mode='ISLAND',
                                                   action='REMOVE', margin=0, face_index=0) == {'FINISHED'}
    assert pattern(current(addon)) == (0,0,0,0,0)
    print("BUCKET_WORKSPACE_RAYCAST_UNDO_REDO_AND_SIDEBAR_OK",flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    package, *args = map(Path, sys.argv[sys.argv.index("--")+1:])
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
