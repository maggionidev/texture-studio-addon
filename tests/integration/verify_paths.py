# SPDX-License-Identifier: GPL-3.0-or-later

"""Exercise Path material projection, persistence, and viewport control points."""

import os
from pathlib import Path
import sys
import traceback

import addon_utils
import bpy
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Quaternion, Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_blends import diagnostic
from verify_extension import capture_viewport, install
from verify_layer_groups import create_group_scene
from verify_masks import write_gray_png


def add_path(extension, obj, temporary):
    material = extension.materials.create_material(obj)
    image = temporary / "path-texture.png"
    write_gray_png(image, [255, 255, 255, 255, 32, 32, 32, 32])
    assert bpy.ops.texture_studio.add_textured_path(filepath=str(image)) == {'FINISHED'}
    _, stack, conflict = extension.layers.inspect(material)
    assert not conflict
    layer = extension.layers.active(material, stack.node_tree)
    assert extension.paths.is_path(layer)
    return material, stack, layer


def run(package, temporary):
    extension = install(package)
    scene, _, plane = create_group_scene()
    bpy.context.view_layer.objects.active = plane
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    material, stack, layer = add_path(extension, plane, temporary)
    paths = extension.paths
    stack.inputs["Base Color"].default_value = (0.0, 0.0, 0.0, 1.0)
    stack.inputs["Roughness"].default_value = 0.1
    extension.layers.set_channel_enabled(material, "Roughness", True)
    layer.inputs["Roughness"].default_value = 0.8
    layer.inputs["Width"].default_value = 0.25
    surface = BVHTree.FromObject(plane, bpy.context.evaluated_depsgraph_get())
    controls = [[-.63, 0, 0, 0, 0, 1, False], [.63, 0, 0, 0, 0, 1, False]]
    graph = material.node_tree
    output = graph.get_output_node('ALL').inputs["Surface"]

    def render(channel, columns):
        return [pixel[0] for pixel in diagnostic(scene, graph, output, stack.outputs[channel],
                                                temporary, columns=columns)]

    paths.update(layer, controls, paths.sample(controls, surface))
    sample = render("Base Color", (6, 13, 19, 25))
    assert sample[0] < 0.03 and sample[1] > 0.7 and sample[2] < 0.3 and sample[3] < 0.03, sample
    cache = extension.path_cache
    essentials = Path(bpy.utils.system_resource('DATAFILES')) / "assets/nodes/geometry_nodes_essentials.blend"
    with bpy.data.libraries.load(str(essentials)) as (_, requested):
        requested.node_groups = ["Smooth by Angle"]
    smooth_group, = requested.node_groups
    smooth = plane.modifiers.new("Smooth by Angle", 'NODES')
    smooth.node_group = smooth_group
    assert bpy.ops.texture_studio.cache_path() == {'FINISHED'}
    assert cache.cached(layer)
    stored = cache.ribbon_group(layer)
    for visible in (False, True):
        smooth.show_viewport = visible
        bpy.context.view_layer.update()
        cache.reconcile()
        assert cache.ribbon_group(layer) == stored
    assert max(abs(a - b) for a, b in zip(render("Base Color", (6, 13, 19, 25)), sample)) < .02
    assert bpy.ops.texture_studio.cached_path_width(width=.35) == {'FINISHED'}
    assert cache.cached(layer) and paths.points(layer) == controls
    assert bpy.ops.texture_studio.cached_path_width(width=.25) == {'FINISHED'}
    assert cache.cached(layer) and paths.points(layer) == controls
    assert bpy.ops.texture_studio.cache_path(remove=True) == {'FINISHED'}
    assert not cache.cached(layer)
    assert layer.get(cache.LIVE)
    plane.modifiers.remove(smooth)
    bpy.data.node_groups.remove(smooth_group)
    subdivision = plane.modifiers.new("Subdivide for cache rejection", 'SUBSURF')
    assert bpy.ops.texture_studio.cache_path() == {'CANCELLED'}
    assert layer.get(cache.LIVE) and not cache.cached(layer)
    plane.modifiers.remove(subdivision)
    rough = render("Roughness", (6, 13, 19, 25))
    assert abs(rough[0] - .1) < .03 and abs(rough[2] - .8) < .05, rough
    layer.inputs["Repeat"].default_value = 2
    repeated = render("Base Color", (13, 18))
    assert repeated[0] < .35 and repeated[1] > .6, repeated
    layer.inputs["Texture Scale"].default_value = 2
    assert abs(render("Base Color", (13, 19))[0] - sample[1]) < .06
    layer.inputs["Texture Angle"].default_value = 3.14159
    assert abs(render("Base Color", (13, 19))[0] - sample[1]) > .35

    layer.inputs["Visible"].default_value = False
    assert bpy.ops.texture_studio.add_path() == {'FINISHED'}
    solid = extension.layers.active(material, stack.node_tree)
    assert paths.image_node(solid) is None and "Texture Scale" not in solid.inputs
    solid.inputs["Width"].default_value = 0.25
    solid.inputs["Base Color"].default_value = (.64, .18, .06, 1)
    paths.update(solid, controls, paths.sample(controls, surface))
    center, = diagnostic(scene, graph, output, stack.outputs["Base Color"], temporary, columns=(16,))
    assert max(abs(value - expected) for value, expected in zip(center, (.64, .18, .06))) < .04, center
    # Model a saved 0.37.0 solid Path, which used the textured ribbon topology.
    ribbon = solid.node_tree.nodes[paths.RIBBON]
    previous = ribbon.node_tree
    legacy = paths._ribbon_tree(previous[paths.SEGMENT_COUNT], textured=True)
    for current, old in zip(paths._segment_nodes(previous), paths._segment_nodes(legacy), strict=True):
        for target in old.inputs:
            if not target.is_linked:
                target.default_value = current.inputs[target.name].default_value
    ribbon.node_tree = legacy
    paths._discard_ribbon(previous)
    assert extension.layers.needs_preview_optimization(stack.node_tree)
    before = diagnostic(scene, graph, output, stack.outputs["Base Color"], temporary)
    assert bpy.ops.texture_studio.optimize_preview() == {'FINISHED'}
    assert not paths.needs_optimization(solid)
    assert paths.points(solid) == controls
    assert solid.node_tree.nodes[paths.RIBBON].node_tree[paths.SOLID_COVERAGE]
    paths.validate(solid)
    assert diagnostic(scene, graph, output, stack.outputs["Base Color"], temporary) == before
    extension.layers.edit(material, 'REMOVE')
    layer.inputs["Visible"].default_value = True

    controls[0][6] = True
    assert max(location.y for location, _ in paths.sample(controls, surface)) > .18
    paths.update(layer, controls, paths.sample(controls, surface))
    assert paths.points(layer) == controls
    assert bpy.ops.texture_studio.bake_proof(resolution='128') == {'FINISHED'}
    proof = material[extension.bake_proof.LAST_PROOF]
    assert proof.packed_file and max(proof.pixels[::4]) > .8
    clone = extension.layers.edit(material, 'DUPLICATE')
    assert paths.is_path(clone) and paths.points(clone) == controls
    assert clone.get(cache.LIVE)
    assert clone.inputs["Width"].default_value == layer.inputs["Width"].default_value
    extension.layers.edit(material, 'REMOVE')
    assert layer.node_tree.nodes["Decal Image"].image.packed_file
    layer.inputs["Width"].default_value = 0.7
    saved = temporary / "path.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=False) == {'FINISHED'}
    plane = bpy.context.scene.objects["Plane"]
    material = plane.active_material
    _, stack, conflict = extension.layers.inspect(material)
    layer = extension.layers.active(material, stack.node_tree)
    assert not conflict and paths.points(layer) == controls
    assert layer.get(cache.LIVE) and not cache.cached(layer)
    assert layer.node_tree.nodes["Decal Image"].image.packed_file

    original = [point.copy() for point in controls]
    branch_points = [*original, [0, .55, 0, 0, 0, 1, False]]
    routes = [[0, 1], [0, 2]]
    surface = BVHTree.FromObject(plane, bpy.context.evaluated_depsgraph_get())
    primary, branch = paths.sample_chains(branch_points, routes, surface)
    assert primary == paths.sample(original, surface)
    paths.update(layer, branch_points, primary, chains_data=routes, branch_samples=[branch])
    ribbon = layer.node_tree.nodes[paths.RIBBON].node_tree
    nodes = list(paths._segment_nodes(ribbon))
    primary_segments = paths.segments(primary)
    branch_start = len(primary_segments)
    assert len(nodes) == branch_start + len(paths.segments(branch))
    primary_length = sum(part[-1] for part in primary_segments)
    assert abs(nodes[0].inputs["U Rate"].default_value - 1 / primary_length) < 1e-6
    assert nodes[branch_start].inputs["U Start"].default_value == 0
    assert bpy.ops.texture_studio.cache_path() == {"FINISHED"}
    assert cache.cached(layer)
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=False) == {'FINISHED'}
    material = bpy.context.scene.objects["Plane"].active_material
    _, stack, conflict = extension.layers.inspect(material)
    layer = extension.layers.active(material, stack.node_tree)
    assert not conflict and paths.points(layer) == branch_points and paths.chains(layer, branch_points) == routes
    assert cache.cached(layer)
    assert cache.ribbon_group(layer).nodes[paths.CACHE_IMAGE].image.packed_file
    branch_copy = extension.layers.edit(material, 'DUPLICATE')
    assert paths.chains(branch_copy, paths.points(branch_copy)) == routes
    extension.layers.edit(material, 'REMOVE')
    surface = BVHTree.FromObject(bpy.context.scene.objects["Plane"], bpy.context.evaluated_depsgraph_get())
    paths.update(layer, original, paths.sample(original, surface))
    print("PATH_NATIVE_BRANCH_ROUTES_UV_DUPLICATE_REOPEN_OK", flush=True)
    assert bpy.ops.texture_studio.cache_path() == {"FINISHED"}
    assert cache.cached(layer)

    scene = bpy.context.scene
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1)
    sphere = bpy.context.object
    sphere.hide_render = True
    surface = BVHTree.FromObject(sphere, bpy.context.evaluated_depsgraph_get())
    curved_surface = [[-.8, 0, .6, -.8, 0, .6, False], [.8, 0, .6, .8, 0, .6, False]]
    samples = paths.sample(curved_surface, surface)
    assert max(point.z for point, _ in samples) > .97
    assert all(point.length > .96 for point, _ in samples)

    graph = material.node_tree
    output = graph.get_output_node('ALL').inputs["Surface"]
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 4
    addon_utils.disable(extension.__name__, default_set=True)
    rough = render("Roughness", (6, 13, 19, 25))
    assert max(rough) > .65, rough
    print("PATH_NATIVE_PBR_TEXTURE_SURFACE_PERSISTENCE_OK", flush=True)


def graphical(package, screenshots):
    window = bpy.context.window
    area = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    region = next(region for region in area.regions if region.type == 'WINDOW')
    view = area.spaces.active.region_3d
    sidebar = next(region for region in area.regions if region.type == 'UI')

    def coords(x, y):
        point = location_3d_to_region_2d(region, view, Vector((x, y, 0)))
        assert point is not None
        return round(region.x + point.x), round(region.y + point.y)

    def mouse(type_, value, point, **modifiers):
        x, y = coords(*point)
        window.event_simulate(type=type_, value=value, x=x, y=y, **modifiers)

    def click(point, *, shift=False):
        mouse('MOUSEMOVE', 'NOTHING', point)
        yield
        mouse('LEFTMOUSE', 'PRESS', point, shift=shift)
        mouse('LEFTMOUSE', 'RELEASE', point, shift=shift)
        yield

    def workflow():
        nonlocal area, region, view, sidebar
        extension = install(package)
        bpy.context.object.hide_set(True)
        bpy.ops.mesh.primitive_plane_add(size=2)
        obj = bpy.context.object
        material = extension.materials.create_material(obj)
        area.spaces.active.show_region_ui = True
        area.spaces.active.shading.type = 'MATERIAL'
        area.spaces.active.overlay.show_overlays = False
        view.view_location = (0, 0, 0)
        view.view_rotation = Quaternion((1, 0, 0, 0))
        view.view_perspective = 'ORTHO'
        view.view_distance = 3.4
        yield
        sidebar.active_panel_category = "Maggioni Texture Studio"
        capture_viewport(window, area, screenshots / "01-empty-path.png")
        with bpy.context.temp_override(window=window, area=area, region=region):
            assert bpy.ops.texture_studio.add_path('INVOKE_DEFAULT') == {'FINISHED'}
        _, stack, conflict = extension.layers.inspect(material)
        assert not conflict
        active = lambda: extension.layers.active(material, stack.node_tree)
        layer = active()
        assert extension.paths.image_node(layer) is None
        stack.inputs["Base Color"].default_value = (.1, .17, .25, 1.0)
        layer.inputs["Width"].default_value = 0.22
        original_shader = layer.node_tree
        yield
        scale = bpy.context.preferences.system.ui_scale
        axis_center = 10 + bpy.context.preferences.view.gizmo_size_navigate_v3d / 2
        gizmo_x = round(sidebar.x - 22.5 * scale)
        tool_header = next(region for region in area.regions if region.type == 'TOOL_HEADER')
        gizmo_y = round(tool_header.y - (axis_center * 2.2 + 90) * scale)
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=gizmo_x, y=gizmo_y)
        yield
        for value in ('PRESS', 'RELEASE'):
            window.event_simulate(type='LEFTMOUSE', value=value, x=gizmo_x, y=gizmo_y)
        for _ in range(10):
            yield
        assert view.view_perspective == 'PERSP', view.view_perspective
        view.view_perspective = 'ORTHO'
        yield
        for point in ((-.65, -.4), (0, .15), (.58, -.28)):
            yield from click(point)
        yield from click((-.35, .02), shift=True)
        assert active().node_tree == original_shader and not extension.paths.points(active())
        mouse('LEFTMOUSE', 'PRESS', (0, .15))
        yield
        mouse('MOUSEMOVE', 'NOTHING', (.05, .48))
        yield
        mouse('LEFTMOUSE', 'RELEASE', (.05, .48))
        yield
        mouse('C', 'PRESS', (.05, .48))
        yield
        mouse('DEL', 'PRESS', (-.35, .02))
        yield
        mouse('LEFTMOUSE', 'PRESS', (0, 0), alt=True)
        yield
        mouse('MOUSEMOVE', 'NOTHING', (.08, .12), alt=True)
        yield
        mouse('LEFTMOUSE', 'RELEASE', (.08, .12), alt=True)
        yield
        assert active().node_tree == original_shader and not extension.paths.points(active())
        mouse('Z', 'PRESS', (.08, .12), ctrl=True)
        yield
        mouse('Z', 'PRESS', (.08, .12), ctrl=True)
        yield
        mouse('Z', 'PRESS', (.08, .12), ctrl=True, shift=True)
        yield
        mouse('Z', 'PRESS', (.08, .12), ctrl=True, shift=True)
        yield
        for _ in range(8):
            yield
        capture_viewport(window, area, screenshots / "02-editing-path.png")
        mouse('RET', 'PRESS', (.13, .6))
        yield
        rollback = extension.paths.points(active())
        assert len(rollback) == 3
        assert abs(rollback[0][0] - (-.57)) < .04
        assert abs(rollback[0][1] - (-.28)) < .04
        assert abs(rollback[1][0] - .13) < .04 and abs(rollback[1][1] - .6) < .04
        assert rollback[1][6]
        cache = extension.path_cache
        assert cache.cached(active()), "Confirming a Path should build its cache automatically"
        stored_cache = cache.ribbon_group(active())
        yield
        with bpy.context.temp_override(window=window, area=area, region=region):
            assert bpy.ops.texture_studio.edit_path('INVOKE_DEFAULT') == {'RUNNING_MODAL'}
        yield
        yield from click((.65, .54))
        assert extension.paths.points(active()) == rollback
        mouse('ESC', 'PRESS', (.65, .54))
        yield
        assert extension.paths.points(active()) == rollback
        assert cache.ribbon_group(active()) == stored_cache
        capture_viewport(window, area, screenshots / "03-confirmed-path.png")
        print("PATH_VIEWPORT_ADD_DRAG_INSERT_CURVE_DELETE_CANCEL_OK", flush=True)

        original_workspace = window.workspace
        with bpy.context.temp_override(window=window, area=area, region=region):
            assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
        for _ in range(5):
            yield
        assert window.workspace != original_workspace
        area = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
        region = next(region for region in area.regions if region.type == 'WINDOW')
        view = area.spaces.active.region_3d
        view.view_rotation = Quaternion((1, 0, 0, 0))
        view.view_location = (0, 0, 0)
        view.view_perspective = 'ORTHO'
        view.view_distance = 3.4
        properties = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
        inspector = next(region for region in properties.regions if region.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=properties, region=inspector):
            assert bpy.ops.texture_studio.edit_path('INVOKE_DEFAULT') == {'RUNNING_MODAL'}
        yield
        yield from click((.6, .55))
        mouse('RET', 'PRESS', (.6, .55))
        for _ in range(4):
            yield
        assert len(extension.paths.points(active())) == 4
        assert cache.cached(active())
        assert bpy.ops.screen.screenshot(filepath=str(screenshots / "04-workspace-path.png")) == {'FINISHED'}
        window.workspace = original_workspace
        for _ in range(5):
            yield
        assert window.workspace == original_workspace and len(extension.paths.points(active())) == 4
        assert cache.cached(active())
        # Editing geometry invalidates the projection image while preserving Path controls.
        point = obj.data.vertices[0]
        point.co.x -= .1
        obj.data.update()
        cache.reconcile()
        assert not cache.cached(active()) and len(extension.paths.points(active())) == 4
        point.co.x += .1
        obj.data.update()
        with bpy.context.temp_override(window=window):
            assert bpy.ops.texture_studio.cache_path(remove=True) == {'FINISHED'}
        assert active().get(cache.LIVE)
        print("PATH_WORKSPACE_CACHED_EDIT_AND_GEOMETRY_INVALIDATION_OK", flush=True)

        area = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
        region = next(region for region in area.regions if region.type == 'WINDOW')
        view = area.spaces.active.region_3d
        for shape, count in (('RECTANGLE', 5), ('TRIANGLE', 4), ('CIRCLE', 33), ('STAR', 11)):
            before = extension.paths.points(active())
            assert active().get(cache.LIVE) and not cache.cached(active())
            shader = active().node_tree
            width = active().inputs["Width"].default_value
            with bpy.context.temp_override(window=window, area=area, region=region):
                assert bpy.ops.texture_studio.edit_path('INVOKE_DEFAULT', shape=shape) == {'RUNNING_MODAL'}
            yield
            start, end = (-.55, -.45), (.55, .45)
            mouse('LEFTMOUSE', 'PRESS', start)
            yield
            mouse('MOUSEMOVE', 'NOTHING', end)
            yield
            mouse('LEFTMOUSE', 'RELEASE', end)
            yield
            assert active().node_tree == shader and extension.paths.points(active()) == before
            if shape == 'RECTANGLE':
                mouse('ESC', 'PRESS', end)
                yield
                assert extension.paths.points(active()) == before
                with bpy.context.temp_override(window=window, area=area, region=region):
                    assert bpy.ops.texture_studio.edit_path('INVOKE_DEFAULT', shape=shape) == {'RUNNING_MODAL'}
                yield
                mouse('LEFTMOUSE', 'PRESS', start)
                yield
                mouse('LEFTMOUSE', 'RELEASE', end)
                yield
                mouse('LEFTMOUSE', 'PRESS', start)
                yield
                mouse('MOUSEMOVE', 'NOTHING', (-.68, -.55))
                yield
                mouse('LEFTMOUSE', 'RELEASE', (-.68, -.55))
                yield
            if shape == 'STAR':
                capture_viewport(window, area, screenshots / "06-star-preview.png")
            mouse('RET', 'PRESS', end)
            yield
            points = extension.paths.points(active())
            assert len(points) == count and points[0][:3] == points[-1][:3], shape
            ribbon = active().node_tree.nodes[extension.paths.RIBBON].node_tree
            assert ribbon[extension.paths.SEGMENT_COUNT] == count - 1, shape
            assert active().inputs["Width"].default_value == width
            if shape == 'RECTANGLE':
                assert abs(points[0][0] + .68) < .04
        for _ in range(8):
            yield
        capture_viewport(window, area, screenshots / "07-star-confirmed.png")
        print("PATH_PRESETS_DRAG_CLOSE_EDIT_CANCEL_OK", flush=True)

        original = extension.paths.points(active())

        def edit_points():
            with bpy.context.temp_override(window=window, area=area, region=region):
                assert bpy.ops.texture_studio.edit_path('INVOKE_DEFAULT', shape='FREE') == {'RUNNING_MODAL'}

        def transform(key, start, end, finish='RET'):
            mouse(key, 'PRESS', start)
            yield
            mouse('MOUSEMOVE', 'NOTHING', end)
            yield
            mouse(finish, 'PRESS', end)
            if finish == 'LEFTMOUSE':
                mouse(finish, 'RELEASE', end)
            yield

        def assert_position(points, delta, scale=1):
            start = [Vector(point[:2]) for point in original]
            center = Vector(tuple((min(point[axis] for point in start) +
                                   max(point[axis] for point in start)) / 2 for axis in range(2)))
            for point, previous in zip(points, start, strict=True):
                expected = center + (previous - center) * scale + Vector(delta)
                assert (Vector(point[:2]) - expected).length < .025, (point, expected[:])
            assert points[0][:3] == points[-1][:3]

        edit_points()
        yield
        yield from transform('G', (0, 0), (.15, .1), finish='LEFTMOUSE')
        yield from transform('S', (.45, .1), (.57, .1))
        mouse('Z', 'PRESS', (.57, .1), ctrl=True)
        yield
        mouse('RET', 'PRESS', (.57, .1))
        yield
        assert_position(extension.paths.points(active()), (.15, .1))

        edit_points()
        yield
        yield from transform('G', (0, 0), (-.15, -.1))
        yield from transform('G', (0, 0), (.15, .1), finish='ESC')
        mouse('Z', 'PRESS', (0, 0), ctrl=True)
        yield
        mouse('Z', 'PRESS', (0, 0), ctrl=True, shift=True)
        yield
        yield from transform('S', (.3, 0), (.42, 0))
        mouse('Z', 'PRESS', (0, 0), ctrl=True)
        yield
        mouse('Z', 'PRESS', (0, 0), ctrl=True, shift=True)
        yield
        assert_position(extension.paths.points(active()), (.15, .1))
        mouse('RET', 'PRESS', (.42, 0))
        for _ in range(12):
            yield
        assert_position(extension.paths.points(active()), (0, 0), scale=1.4)
        capture_viewport(window, area, screenshots / "08-star-scaled-with-s.png")
        print("PATH_MODAL_G_S_UNDO_REDO_AND_CANCEL_OK", flush=True)

        with bpy.context.temp_override(window=window, area=area, region=region):
            assert bpy.ops.texture_studio.add_path('INVOKE_DEFAULT', shape='RECTANGLE') == {'FINISHED'}
        yield
        mouse('LEFTMOUSE', 'PRESS', (-.45, -.4))
        yield
        mouse('MOUSEMOVE', 'NOTHING', (.45, .4))
        yield
        mouse('LEFTMOUSE', 'RELEASE', (.45, .4))
        yield
        mouse('RET', 'PRESS', (.45, .4))
        yield
        preset = extension.paths.points(active())
        assert len(preset) == 5 and preset[0][:3] == preset[-1][:3]
        capture_viewport(window, area, screenshots / "09-path-shortcuts.png")

        with bpy.context.temp_override(window=window, area=area, region=region):
            assert bpy.ops.texture_studio.add_path('INVOKE_DEFAULT', shape='FREE') == {'FINISHED'}
        yield
        for point in ((-.65, 0), (0, 0), (.65, 0), (0, 0), (.05, .4), (-.65, 0), (-.85, -.35)):
            yield from click(point)
        mouse('RET', 'PRESS', (-.85, -.35))
        yield
        continued = extension.paths.points(active())
        expected = ((-.85, -.35), (-.65, 0), (0, 0), (.05, .4), (.65, 0))
        for point, target in zip(continued, expected, strict=True):
            assert (Vector(point[:2]) - Vector(target)).length < .04, continued
        print("PATH_CREATE_PRESET_CONTINUE_SELECTED_AND_NATIVE_GIZMO_OK", flush=True)

        layer = active()
        for node in stack.node_tree.nodes:
            if node != layer and node.type == 'GROUP' and extension.paths.is_path(node):
                node.inputs["Visible"].default_value = False
        layer.inputs["Width"].default_value = .06
        for _ in range(8):
            yield
        capture_viewport(window, area, screenshots / "10-extrude-before.png")
        edit_points()
        yield
        yield from click((0, 0))
        mouse('E', 'PRESS', (0, 0))
        yield
        mouse('ESC', 'PRESS', (0, 0))
        yield
        mouse('E', 'PRESS', (0, 0))
        yield
        yield from click((0, -.49))
        yield from click((.40, -.49))
        mouse('Z', 'PRESS', (.40, -.49), ctrl=True)
        yield
        mouse('Z', 'PRESS', (.40, -.49), ctrl=True)
        yield
        mouse('Z', 'PRESS', (.40, -.49), ctrl=True, shift=True)
        yield
        mouse('Z', 'PRESS', (.40, -.49), ctrl=True, shift=True)
        yield
        assert extension.paths.points(active()) == continued
        capture_viewport(window, area, screenshots / "11-extrude-preview.png")
        mouse('RET', 'PRESS', (.40, -.49))
        for _ in range(12):
            yield
        branched = extension.paths.points(active())
        assert branched[:len(continued)] == continued
        routes = extension.paths.chains(active(), branched)
        assert routes == [[0, 1, 2, 3, 4], [2, 5, 6]], routes
        for point, target in zip(branched[5:], ((0, -.49), (.40, -.49)), strict=True):
            assert (Vector(point[:2]) - Vector(target)).length < .04, branched
        capture_viewport(window, area, screenshots / "12-extrude-confirmed.png")
        print("PATH_EXTRUDE_FROM_JUNCTION_CONTINUE_UNDO_REDO_OK", flush=True)

        area.spaces.active.overlay.show_overlays = False
        area.spaces.active.shading.type = 'MATERIAL'
        obj.hide_set(True)
        bpy.ops.mesh.primitive_uv_sphere_add(radius=1)
        sphere = bpy.context.object
        _, sphere_stack, sphere_layer = add_path(extension, sphere, Path(os.environ["TMP"]))
        sphere_stack.inputs["Base Color"].default_value = (.06, .13, .2, 1.0)
        sphere_layer.inputs["Repeat"].default_value = 3
        sphere_layer.inputs["Width"].default_value = 0.19
        surface = BVHTree.FromObject(sphere, bpy.context.evaluated_depsgraph_get())
        coordinates = ((-.76, -.36), (-.26, .42), (.35, -.27), (.72, .38))
        controls = []
        for x, y in coordinates:
            point, normal, _, _ = surface.ray_cast(Vector((x, y, 2)), Vector((0, 0, -1)))
            controls.append([*point, *normal, True])
        extension.paths.update(sphere_layer, controls, extension.paths.sample(controls, surface))
        for _ in range(12):
            yield
        capture_viewport(window, area, screenshots / "05-path-on-sphere.png")
        print("PATH_CURVED_MESH_PREVIEW_OK", flush=True)
        bpy.ops.wm.quit_blender()

    steps = workflow()

    def advance():
        try:
            area.tag_redraw()
            next(steps)
        except StopIteration:
            return None
        except Exception:
            traceback.print_exc()
            sys.stderr.flush()
            os._exit(1)
        return .35

    bpy.app.timers.register(advance, first_interval=.35)


if __name__ == "__main__":
    arguments = [Path(value) for value in sys.argv[sys.argv.index("--") + 1:]]
    if bpy.app.background:
        run(arguments[0], Path(os.environ["TMP"]))
    else:
        arguments[1].mkdir(parents=True, exist_ok=True)
        graphical(*arguments)
