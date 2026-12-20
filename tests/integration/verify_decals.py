# SPDX-License-Identifier: GPL-3.0-or-later

"""Measure decal coverage on real geometry and inspect its Workspace controls."""

from array import array
import math
import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Euler, Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_blends import diagnostic, near
from verify_extension import install
from verify_workspace import capture, selection


def image_file():
    path = Path(os.environ["TMP"]) / "Logo.png"
    image = bpy.data.images.new("Logo source", width=32, height=16, alpha=True)
    row = array('f', (1, 0, 0, 0)) * 16 + array('f', (1, 0, 0, 1)) * 16
    image.pixels.foreach_set(row * 16)
    image.update()
    image.filepath_raw = str(path)
    image.file_format = 'PNG'
    image.save()
    bpy.data.images.remove(image)
    return path


def apply(addon, path):
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    assert bpy.ops.texture_studio.add_decal(filepath=str(path)) == {'FINISHED'}
    obj = bpy.context.object
    stack, layer = selection(addon, obj.active_material)
    assert addon.decals.is_decal(layer)
    assert layer.node_tree.nodes["Decal Image"].image.packed_file
    return stack, layer


def use_legacy_gate(addon, layer):
    gate = next(node for node in layer.node_tree.nodes if node.type == 'MATH'
                and node.operation == 'GREATER_THAN'
                and abs(node.inputs[1].default_value - addon.decals.MIN_FACING) < 1e-6)
    gate.inputs[1].default_value = .001
    assert addon.decals.legacy_facing_gate(layer) == gate


def check_face_leak(addon, layer, measure):
    rotation = layer.inputs["Decal Rotation"]
    size = layer.inputs["Decal Size"]
    original_rotation = rotation.default_value[:]
    original_size = size.default_value
    rotation.default_value = (math.radians(28.1), 0, 0)
    size.default_value = 4
    base, red = (.8, .8, .8), (1, 0, 0)
    use_legacy_gate(addon, layer)
    measure((0, -1, 0), base, red)
    assert bpy.ops.texture_studio.fix_decal_projection() == {'FINISHED'}
    measure((0, -1, 0), base, base)
    measure((0, -.01, 1), base, red)
    rotation.default_value = original_rotation
    size.default_value = original_size
    print("DECAL_ADJACENT_FACE_LEAK_REPRODUCED_AND_FIXED", flush=True)


def background(package):
    addon = install(package)
    path = image_file()
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 1
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = 32
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    camera = scene.camera
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 2.4

    def measure(obj, stack, direction, expected_left, expected_right, channel="Base Color"):
        camera.location = Vector(direction) * 6
        camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
        graph = obj.active_material.node_tree
        surface = graph.get_output_node('ALL').inputs["Surface"]
        colors = diagnostic(scene, graph, surface, stack.outputs[channel], path.parent)
        for actual, expected in zip(colors, (expected_left, expected_right), strict=True):
            near(actual, expected)

    base, red = (.8, .8, .8), (1, 0, 0)
    front, back = (0, -1, 0), (0, 1, 0)
    for shape, primitive in (("cube", bpy.ops.mesh.primitive_cube_add),
                             ("cylinder", bpy.ops.mesh.primitive_cylinder_add)):
        if cube := bpy.data.objects.get("Cube"):
            bpy.data.objects.remove(cube, do_unlink=True)
        primitive()
        obj = bpy.context.object
        stack, layer = apply(addon, path)
        measure(obj, stack, front, base, red)
        measure(obj, stack, back, base, base)
        if shape == "cube":
            check_face_leak(addon, layer, lambda direction, left, right: measure(obj, stack, direction, left, right))
            measure(obj, stack, front, base, red)
        assert bpy.ops.texture_studio.spin_decal(angle=math.pi) == {'FINISHED'}
        measure(obj, stack, front, red, base)
        assert bpy.ops.texture_studio.spin_decal(angle=-math.pi) == {'FINISHED'}
        measure(obj, stack, front, base, red)
        values = {
            "Roughness": (.5, .2), "Metallic": (0, .7),
            "Normal": ((.5, .5, 1), (.8, .5, .9)),
            "Height": (0, .2126), "AO": (1, .6),
            "Emission": ((0, 0, 0), (.1, .3, .6)),
            "Emission Strength": (1, 2), "Alpha": (1, .4),
        }
        for channel, (under, upper) in values.items():
            layer.inputs[channel].default_value = (
                1 if channel == "Height" else (*upper, 1) if isinstance(upper, tuple) else upper
            )
            assert bpy.ops.texture_studio.set_layer_channel(channel=channel, enabled=True) == {'FINISHED'}
            left = under if isinstance(under, tuple) else (under,) * 3
            right = upper if isinstance(upper, tuple) else (upper,) * 3
            measure(obj, stack, front, left, right, channel)
            measure(obj, stack, back, left, left, channel)
        addon.layers.set_blend(obj.active_material, "Height", 'ADD')
        measure(obj, stack, front, (0,) * 3, (.2126,) * 3, "Height")
        if shape == "cube":
            # Compare the actual shader's perturbed normal with Height off and on.
            assert bpy.ops.texture_studio.set_layer_channel(channel="Normal", enabled=False) == {'FINISHED'}
            texture = layer.node_tree.nodes["Decal Image"]
            original = texture.image
            gradient = bpy.data.images.new("Relief gradient", width=32, height=16, float_buffer=True)
            row = array('f', (component for x in range(32) for component in (x / 31, x / 31, x / 31, 1)))
            gradient.pixels.foreach_set(row * 16)
            gradient.update()
            texture.image = gradient
            shader, _, _ = addon.layers.inspect(obj.active_material)
            pbr = shader.node_tree
            bump = next(node for node in pbr.nodes if node.type == 'BUMP')
            surface = next(node for node in pbr.nodes if node.type == 'GROUP_OUTPUT').inputs["Surface"]
            encoded = pbr.nodes.new('ShaderNodeVectorMath')
            encoded.operation = 'MULTIPLY_ADD'
            encoded.inputs[1].default_value = encoded.inputs[2].default_value = (.5,) * 3
            pbr.links.new(bump.outputs["Normal"], encoded.inputs[0])
            columns = tuple(range(8, 24))
            raised = diagnostic(scene, pbr, surface, encoded.outputs["Vector"], path.parent, columns)
            assert bpy.ops.texture_studio.set_layer_channel(channel="Height", enabled=False) == {'FINISHED'}
            flat = diagnostic(scene, pbr, surface, encoded.outputs["Vector"], path.parent, columns)
            pbr.nodes.remove(encoded)
            texture.image = original
            bpy.data.images.remove(gradient)
            delta = max(abs(a - b) for one, two in zip(raised, flat) for a, b in zip(one, two))
            assert delta > .004, delta
            print("DECAL_NATIVE_BUMP_RENDER_OK", flush=True)
        for channel in values:
            assert bpy.ops.texture_studio.set_layer_channel(channel=channel, enabled=False) == {'FINISHED'}
        objects = tuple(bpy.data.objects.keys())
        assert bpy.ops.texture_studio.bake_proof(resolution='128') == {'FINISHED'}
        assert tuple(bpy.data.objects.keys()) == objects
        proof = obj.active_material[addon.bake_proof.LAST_PROOF]
        pixels = proof.pixels[:]
        assert proof.packed_file
        assert sum(r > .9 and g < .2 for r, g in zip(pixels[::4], pixels[1::4], strict=True)) > 20
        layer.inputs["Opacity"].default_value = .5
        measure(obj, stack, front, base, (.9, .4, .4))
        layer.inputs["Opacity"].default_value = 1
        layer.inputs["Decal Size"].default_value = .5
        measure(obj, stack, front, base, base)
        layer.inputs["Decal Size"].default_value = 1.5
        layer.inputs["Decal Depth"].default_value = .2
        measure(obj, stack, front, base, base)
        layer.inputs["Decal Position"].default_value = (0, -.95, 0)
        measure(obj, stack, front, base, red)
        layer.inputs["Decal Position"].default_value = (0, 0, 0)
        layer.inputs["Decal Depth"].default_value = 1.1
        layer.inputs["Decal Rotation"].default_value = (-math.pi / 2, 0, 0)
        measure(obj, stack, front, base, base)
        measure(obj, stack, back, red, base)
        assert bpy.ops.texture_studio.edit_layers(action='DUPLICATE') == {'FINISHED'}
        _, duplicate = selection(addon, obj.active_material)
        assert duplicate != layer and duplicate.inputs["Decal Rotation"].default_value[:] == layer.inputs["Decal Rotation"].default_value[:]
        assert bpy.ops.texture_studio.edit_layers(action='REMOVE') == {'FINISHED'}
        obj.hide_render = True
    obj.hide_render = False
    saved = path.with_suffix(".blend")
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    path.unlink()
    assert bpy.ops.wm.open_mainfile(filepath=str(saved)) == {'FINISHED'}
    obj = bpy.context.object
    stack, layer = selection(addon, obj.active_material)
    assert layer.node_tree.nodes["Decal Image"].image.packed_file
    scene = bpy.context.scene
    camera = scene.camera
    measure(obj, stack, back, red, base)
    print("DECAL_CUBE_CYLINDER_ALPHA_TRANSFORMS_AND_REOPEN_OK", flush=True)


def gui(package, screenshots):
    addon = install(package)
    window = bpy.context.window
    path = image_file()
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(6):
        yield
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    view.spaces.active.overlay.show_overlays = False
    rv3d = view.spaces.active.region_3d
    rv3d.view_rotation = Vector((0, 1, 0)).to_track_quat('-Z', 'Y')
    rv3d.view_distance = 5
    rv3d.view_perspective = 'ORTHO'
    for _ in range(8):
        yield
    capture(window, screenshots / "01-before.png")
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    region = next(region for region in inspector.regions if region.type == 'WINDOW')
    with bpy.context.temp_override(area=inspector, region=region):
        assert bpy.ops.texture_studio.add_decal(filepath=str(path)) == {'FINISHED'}
    view.spaces.active.shading.type = 'MATERIAL'
    for _ in range(32):
        yield
    capture(window, screenshots / "02-front.png")
    rv3d.view_rotation = Vector((0, -1, 0)).to_track_quat('-Z', 'Y')
    for _ in range(5):
        yield
    capture(window, screenshots / "03-back.png")
    drawn = {}
    layer_panels = (
        addon.ui.TEXTURE_STUDIO_PT_workspace_layers,
        addon.ui.TEXTURE_STUDIO_PT_layers,
    )

    def observe(panel):
        def draw(self, context):
            _, layer = selection(addon, context.object.active_material)
            drawn[panel] = (
                layer.inputs["Decal Size"].default_value,
                layer.inputs["Use Metallic"].default_value,
            )
        return draw

    observers = {panel: observe(panel) for panel in layer_panels}
    for panel, draw in observers.items():
        panel.append(draw)

    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(region for region in view.regions if region.type == 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    for area, region, size in ((inspector, region, 1.25), (view, sidebar, 1.75)):
        drawn.clear()
        with bpy.context.temp_override(area=area, region=region):
            _, layer = selection(addon, bpy.context.object.active_material)
            layer.inputs["Decal Size"].default_value = size
            enabled = size == 1.25
            assert bpy.ops.texture_studio.set_layer_channel(channel="Metallic", enabled=enabled) == {'FINISHED'}
            layer.inputs["Metallic"].default_value = .75
        for editor in (inspector, view):
            editor.tag_redraw()
        for _ in range(10):
            yield
            if all(drawn.get(panel) == (size, enabled) for panel in layer_panels):
                break
        assert all(drawn.get(panel) == (size, enabled) for panel in layer_panels), drawn
    for panel, draw in observers.items():
        panel.remove(draw)
    print("DECAL_BIDIRECTIONAL_DRAW_OK", flush=True)
    window.workspace = bpy.data.workspaces["Layout"]
    for _ in range(5):
        yield
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    view.spaces.active.show_region_ui = True
    view.spaces.active.shading.type = 'MATERIAL'
    view.spaces.active.overlay.show_overlays = False
    view.spaces.active.region_3d.view_rotation = Vector((0, 1, 0)).to_track_quat('-Z', 'Y')
    view.spaces.active.region_3d.view_distance = 5
    view.spaces.active.region_3d.view_perspective = 'ORTHO'
    yield
    region = next(region for region in view.regions if region.type == 'UI')
    region.active_panel_category = 'Maggioni Texture Studio'
    for _ in range(8):
        yield
    capture(window, screenshots / "04-layout.png")
    saved = path.with_suffix(".blend")
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=True) == {'FINISHED'}
    yield
    _, layer = selection(addon, bpy.context.object.active_material)
    assert layer.inputs["Decal Size"].default_value == 1.75
    assert not layer.inputs["Use Metallic"].default_value
    assert layer.inputs["Metallic"].default_value == .75
    assert layer.node_tree.nodes["Decal Image"].image.packed_file
    print("DECAL_WORKSPACE_AND_LAYOUT_CAPTURED_AND_REOPENED", flush=True)

    window = bpy.context.window
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    sidebar = next(region for region in view.regions if region.type == 'UI')
    region = next(region for region in view.regions if region.type == 'WINDOW')
    rv3d = view.spaces.active.region_3d
    rv3d.view_rotation = Vector((0, 1, -.8)).to_track_quat('-Z', 'Y')
    layer.inputs["Decal Rotation"].default_value = (math.radians(28.1), 0, 0)
    layer.inputs["Decal Size"].default_value = 4
    use_legacy_gate(addon, layer)
    for _ in range(12):
        yield
    capture(window, screenshots / "08-adjacent-face-before.png")
    with bpy.context.temp_override(area=view, region=sidebar):
        assert bpy.ops.texture_studio.fix_decal_projection() == {'FINISHED'}
    for _ in range(12):
        yield
    capture(window, screenshots / "09-adjacent-face-after.png")
    bpy.ops.mesh.primitive_cylinder_add(location=(4, 0, 0))
    cylinder = bpy.context.object
    _, layer = apply(addon, path)
    rv3d = view.spaces.active.region_3d
    rv3d.view_location = cylinder.location
    rv3d.view_rotation = Vector((-1, 1, 0)).to_track_quat('-Z', 'Y')
    rv3d.view_distance = 5
    for _ in range(12):
        yield
    capture(window, screenshots / "05-cylinder-before.png")
    x, y = region.x + region.width // 2, region.y + region.height // 2
    window.event_simulate(type='G', value='PRESS', x=x, y=y)
    window.event_simulate(type='G', value='RELEASE', x=x, y=y)
    yield
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
    for _ in range(12):
        yield
    position = Vector(layer.inputs["Decal Position"].default_value)
    assert position.x > .6 and position.y < -.6, position
    forward = Euler(layer.inputs["Decal Rotation"].default_value, 'XYZ').to_quaternion() @ Vector((0, 0, 1))
    assert forward.dot(position.normalized()) > .98, forward
    capture(window, screenshots / "06-cylinder-placed.png")
    rotation = layer.inputs["Decal Rotation"]
    current = Euler(rotation.default_value).to_quaternion()
    window.event_simulate(type='R', value='PRESS', x=x, y=y)
    window.event_simulate(type='R', value='RELEASE', x=x, y=y)
    yield
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x + 60, y=y)
    yield
    spun = Euler(rotation.default_value).to_quaternion()
    assert .55 < current.rotation_difference(spun).angle < .65
    assert (spun @ Vector((0, 0, 1)) - forward).length < .001
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x + 60, y=y)
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x + 60, y=y)
    yield
    capture(window, screenshots / "07-cylinder-spun.png")

    size = layer.inputs["Decal Size"]
    initial_size = size.default_value
    window.event_simulate(type='S', value='PRESS', x=x, y=y)
    window.event_simulate(type='S', value='RELEASE', x=x, y=y)
    yield
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x + 40, y=y)
    yield
    assert 1.45 < size.default_value / initial_size < 1.55
    assert Vector(layer.inputs["Decal Position"].default_value) == position
    capture(window, screenshots / "10-cylinder-scaling.png")
    window.event_simulate(type='ESC', value='PRESS', x=x + 40, y=y)
    window.event_simulate(type='ESC', value='RELEASE', x=x + 40, y=y)
    yield
    assert size.default_value == initial_size
    print("DECAL_VIEWPORT_G_S_R_OK", flush=True)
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
