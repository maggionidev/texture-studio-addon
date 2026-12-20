# SPDX-License-Identifier: GPL-3.0-or-later

"""Verify projected text as pixels, material channels and a shared UI."""

import os
from pathlib import Path
import shutil
import sys
import traceback

import bpy
from bpy_extras.view3d_utils import location_3d_to_region_2d
from mathutils import Euler, Vector
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_blends import diagnostic, near
from verify_extension import install
from verify_workspace import capture, selection


def active_text(addon):
    stack, layer = selection(addon, bpy.context.object.active_material)
    image = addon.decals.image_node(layer).image
    return stack, layer, image, addon.text.settings(image)


def alpha(image):
    pixels = np.empty(len(image.pixels), dtype=np.float32)
    image.pixels.foreach_get(pixels)
    return pixels[3::4].reshape(image.size[1], image.size[0])


def edit(body, *, create=False, alignment='LEFT', tracking=1, line_spacing=1):
    assert bpy.ops.texture_studio.edit_text(
        create=create, body=body, alignment=alignment, tracking=tracking, line_spacing=line_spacing,
    ) == {'FINISHED'}


def font_fixture():
    candidates = (
        Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts" / "arial.ttf",
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
    )
    return next((font for font in candidates if font.is_file()), None)


def background(package):
    addon = install(package)
    temp = Path(os.environ["TMP"])
    obj = bpy.context.object
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    objects = tuple(bpy.data.objects.keys())
    edit("SN-204", create=True)
    stack, layer, image, data = active_text(addon)
    initial_width = image.size[0] / image.size[1]
    pixels = alpha(image)
    assert pixels.min() == 0 and pixels.max() == 1 and np.any((pixels > 0) & (pixels < 1))
    assert tuple(bpy.data.objects.keys()) == objects
    assert image.packed_file and layer.inputs["Use Base Color"].default_value
    assert data["body"] == "SN-204"
    key = layer[addon.layers.LAYER_ID]
    layer.inputs["Base Color"].default_value = (.06, .18, .62, 1)
    layer.inputs["Decal Position"].default_value = (0, -.98, 0)

    edit(r"SN-204\nA", alignment='RIGHT', tracking=1.2, line_spacing=1.3)
    stack, layer, image, data = active_text(addon)
    assert layer[addon.layers.LAYER_ID] == key
    assert layer.inputs["Decal Position"].default_value[1] < -.97
    assert data["alignment"] == 'RIGHT' and abs(data["tracking"] - 1.2) < 1e-5
    assert abs(data["line_spacing"] - 1.3) < 1e-5
    assert image.size[0] / image.size[1] < initial_width - 1
    right = alpha(image)
    edit(r"SN-204\nA", alignment='LEFT', tracking=1.2, line_spacing=1.3)
    _, _, image, _ = active_text(addon)
    left = alpha(image)
    right_bottom = np.nonzero(right[:right.shape[0] // 3] > .5)[1].mean() / right.shape[1]
    left_bottom = np.nonzero(left[:left.shape[0] // 3] > .5)[1].mean() / left.shape[1]
    assert right_bottom - left_bottom > .5, (right_bottom, left_bottom)

    assert bpy.ops.texture_studio.edit_layers(action='DUPLICATE') == {'FINISHED'}
    _, duplicate, _, _ = active_text(addon)
    assert duplicate.node_tree == layer.node_tree
    edit("ID-739")
    _, duplicate, image, _ = active_text(addon)
    assert duplicate.node_tree != layer.node_tree
    assert addon.text.settings(addon.decals.image_node(layer).image)["body"] == r"SN-204\nA"
    assert bpy.ops.texture_studio.edit_layers(action='REMOVE') == {'FINISHED'}
    stack, layer, image, _ = active_text(addon)

    fixture = font_fixture()
    if fixture is not None:
        source = temp / fixture.name
        shutil.copyfile(fixture, source)
        original = alpha(image)
        assert bpy.ops.texture_studio.load_text_font(filepath=str(source)) == {'FINISHED'}
        source.unlink()
        _, layer, image, data = active_text(addon)
        assert image.packed_file and data["font"]["filename"] == fixture.name
        assert not np.array_equal(alpha(image), original)
    else:
        print("TEXT_EXTERNAL_FONT_SKIPPED_NO_LOCAL_FIXTURE", flush=True)

    edit("SN-204")
    stack, layer, image, _ = active_text(addon)
    assert bpy.ops.texture_studio.spin_decal(angle=np.pi) == {'FINISHED'}
    assert bpy.ops.texture_studio.spin_decal(angle=-np.pi) == {'FINISHED'}
    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = 32
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    camera = scene.camera
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 2.4
    graph = obj.active_material.node_tree
    surface = graph.get_output_node('ALL').inputs["Surface"]

    def measure(channel, side=-1):
        camera.location = (0, side * 6, 0)
        camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
        return diagnostic(scene, graph, surface, stack.outputs[channel], temp, tuple(range(5, 27)))

    front = measure("Base Color")
    back = measure("Base Color", 1)
    assert max(color[2] - color[0] for color in front) > .25, front
    for pixel in back:
        near(pixel, (.8,) * 3)
    # An opaque Fill above the text covers its color. Moving it below reveals the glyphs.
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    _, fill = selection(addon, obj.active_material)
    fill.inputs["Base Color"].default_value = (.45, .12, .04, 1)
    for pixel in measure("Base Color"):
        near(pixel, (.45, .12, .04))
    assert bpy.ops.texture_studio.edit_layers(action='DOWN') == {'FINISHED'}
    assert any(pixel[2] - pixel[0] > .25 for pixel in measure("Base Color"))
    assert bpy.ops.texture_studio.edit_layers(action='REMOVE') == {'FINISHED'}

    for channel, under, value in (("Roughness", .5, .1), ("Metallic", 0, .85), ("Height", 0, .7)):
        assert bpy.ops.texture_studio.set_layer_channel(channel=channel, enabled=True) == {'FINISHED'}
        layer.inputs[channel].default_value = value
        assert any(abs(pixel[0] - under) > .25 for pixel in measure(channel)), channel
        for pixel in measure(channel, 1):
            near(pixel, (under,) * 3)
    assert bpy.ops.texture_studio.set_layer_channel(channel="Emission", enabled=True) == {'FINISHED'}
    layer.inputs["Emission"].default_value = (.1, .3, .8, 1)
    assert any(pixel[2] > .4 for pixel in measure("Emission"))
    layer.inputs["Opacity"].default_value = .5
    assert max(pixel[2] for pixel in measure("Emission")) < .45
    layer.inputs["Opacity"].default_value = 1

    assert bpy.ops.texture_studio.bake_proof(resolution='128') == {'FINISHED'}
    proof = obj.active_material[addon.bake_proof.LAST_PROOF]
    assert proof.packed_file and tuple(bpy.data.objects.keys()) == objects
    pixels = np.asarray(proof.pixels[:]).reshape(-1, 4)
    assert np.count_nonzero(pixels[:, 2] - pixels[:, 0] > .2) > 15
    saved = temp / "serial-number.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved)) == {'FINISHED'}
    _, layer, image, data = active_text(addon)
    assert data["body"] == "SN-204" and image.packed_file
    assert abs(layer.inputs["Metallic"].default_value - .85) < .001
    edit("SN-205")
    _, _, image, data = active_text(addon)
    assert data["body"] == "SN-205" and image.packed_file
    if fixture is not None:
        assert data["font"]["filename"] == fixture.name
        print("TEXT_FONT_EMBEDDED_AND_EDITED_AFTER_REOPEN_OK", flush=True)
    print("TEXT_ALPHA_LAYOUT_PBR_DUPLICATION_BAKE_REOPEN_OK", flush=True)


def configure_view(window):
    view = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    space = view.spaces.active
    space.overlay.show_overlays = False
    space.shading.type = 'MATERIAL'
    space.region_3d.view_rotation = Vector((0, 1, 0)).to_track_quat('-Z', 'Y')
    space.region_3d.view_distance = 4.75
    space.region_3d.view_perspective = 'ORTHO'
    return view


def gui(package, screenshots):
    addon = install(package)
    window = bpy.context.window
    assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
    assert bpy.ops.texture_studio.open_workspace(experimental=True) == {'FINISHED'}
    for _ in range(8):
        yield
    view = configure_view(window)
    for _ in range(15):
        yield
    capture(window, screenshots / "01-before.png")
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    region = next(region for region in inspector.regions if region.type == 'WINDOW')
    with bpy.context.temp_override(area=inspector, region=region):
        assert bpy.ops.texture_studio.edit_text('INVOKE_DEFAULT', create=True) == {'RUNNING_MODAL'}
    for _ in range(6):
        yield
    capture(window, screenshots / "02-add-dialog.png")
    window.event_simulate(type='RET', value='PRESS')
    window.event_simulate(type='RET', value='RELEASE')
    for _ in range(12):
        yield
    _, layer, _, data = active_text(addon)
    assert data["body"] == "SN-001"
    layer.inputs["Base Color"].default_value = (.02, .07, .22, 1)
    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(region for region in view.regions if region.type == 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    panels = (addon.ui.TEXTURE_STUDIO_PT_workspace_layers, addon.ui.TEXTURE_STUDIO_PT_layers)
    drawn = {}

    def observe(panel):
        def draw(self, context):
            drawn[panel] = active_text(addon)[3]["body"]
        return draw

    observers = {panel: observe(panel) for panel in panels}
    for panel, draw in observers.items():
        panel.append(draw)
    for area, target, content in ((inspector, region, "SN-204"), (view, sidebar, "SN-205")):
        drawn.clear()
        with bpy.context.temp_override(area=area, region=target):
            edit(content)
        for editor in (inspector, view):
            editor.tag_redraw()
        for _ in range(12):
            yield
            if all(drawn.get(panel) == content for panel in panels):
                break
        assert all(drawn.get(panel) == content for panel in panels), drawn
    for panel, draw in observers.items():
        panel.remove(draw)
    for _ in range(8):
        yield
    capture(window, screenshots / "03-workspace.png")

    _, layer, _, _ = active_text(addon)
    position = layer.inputs["Decal Position"]
    rotation = layer.inputs["Decal Rotation"]
    original = tuple(position.default_value), tuple(rotation.default_value)
    viewport = next(item for item in view.regions if item.type == 'WINDOW')
    target = Vector((-.45, -1, .4))
    pixel = location_3d_to_region_2d(viewport, view.spaces.active.region_3d, target)
    x, y = round(pixel.x + viewport.x), round(pixel.y + viewport.y)
    with bpy.context.temp_override(area=inspector, region=region):
        assert bpy.ops.texture_studio.place_decal('INVOKE_DEFAULT', preview=True) == {'RUNNING_MODAL'}
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    for _ in range(6):
        yield
    assert (Vector(position.default_value) - target).length < .025, tuple(position.default_value)
    capture(window, screenshots / "05-moving-text.png")
    window.event_simulate(type='ESC', value='PRESS', x=x, y=y)
    window.event_simulate(type='ESC', value='RELEASE', x=x, y=y)
    yield
    assert (tuple(position.default_value), tuple(rotation.default_value)) == original

    window.event_simulate(type='G', value='PRESS', x=x, y=y)
    window.event_simulate(type='G', value='RELEASE', x=x, y=y)
    yield
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
    yield
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
    yield
    assert (Vector(position.default_value) - target).length < .025
    placed = tuple(position.default_value)
    assert bpy.ops.ed.undo() == {'FINISHED'}
    yield
    _, layer, _, _ = active_text(addon)
    assert tuple(layer.inputs["Decal Position"].default_value) == original[0]
    assert bpy.ops.ed.redo() == {'FINISHED'}
    yield
    _, layer, _, _ = active_text(addon)
    assert tuple(layer.inputs["Decal Position"].default_value) == placed
    rotation = layer.inputs["Decal Rotation"]
    start = Euler(rotation.default_value).to_quaternion()
    up = Vector((0, 0, 1))
    object_matrix = bpy.context.object.matrix_world.copy()
    window.event_simulate(type='R', value='PRESS', x=x, y=y)
    window.event_simulate(type='R', value='RELEASE', x=x, y=y)
    yield
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x + 60, y=y)
    yield
    spun = Euler(rotation.default_value).to_quaternion()
    assert .55 < start.rotation_difference(spun).angle < .65
    assert (start @ up - spun @ up).length < .001
    assert tuple(layer.inputs["Decal Position"].default_value) == placed
    assert bpy.context.object.matrix_world == object_matrix
    capture(window, screenshots / "06-rotating-text.png")
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x + 60, y=y)
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x + 60, y=y)
    yield
    assert Euler(rotation.default_value).to_quaternion().rotation_difference(spun).angle < .001
    size = layer.inputs["Decal Size"]
    initial_size = size.default_value
    window.event_simulate(type='S', value='PRESS', x=x, y=y)
    window.event_simulate(type='S', value='RELEASE', x=x, y=y)
    yield
    window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x + 40, y=y)
    yield
    assert 1.45 < size.default_value / initial_size < 1.55
    assert tuple(layer.inputs["Decal Position"].default_value) == placed
    assert bpy.context.object.matrix_world == object_matrix
    capture(window, screenshots / "07-scaling-text.png")
    window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x + 40, y=y)
    window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x + 40, y=y)
    yield
    scaled = size.default_value
    assert scaled > initial_size
    print("TEXT_VIEWPORT_G_S_R_OK", flush=True)

    window.workspace = bpy.data.workspaces["Layout"]
    for _ in range(6):
        yield
    view = configure_view(window)
    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(region for region in view.regions if region.type == 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    for _ in range(14):
        yield
    capture(window, screenshots / "04-sidebar.png")
    saved = Path(os.environ["TMP"]) / "text-layout.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=True) == {'FINISHED'}
    for _ in range(6):
        yield
    assert active_text(addon)[3]["body"] == "SN-205"
    assert bpy.context.workspace.name == "Layout"
    assert tuple(active_text(addon)[1].inputs["Decal Position"].default_value) == placed
    assert active_text(addon)[1].inputs["Decal Size"].default_value == scaled
    print("TEXT_MOVE_PREVIEW_CANCEL_CONFIRM_REOPEN_OK", flush=True)
    print("TEXT_DIALOG_BIDIRECTIONAL_DRAW_AND_REOPEN_OK", flush=True)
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