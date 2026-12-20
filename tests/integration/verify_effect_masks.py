# SPDX-License-Identifier: GPL-3.0-or-later

"""Verify effect sources through the installed addon's public operators."""

import os
from pathlib import Path
import sys
import traceback

import bpy
from mathutils import Vector

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_filters import active, painted_metal
from verify_text import configure_view
from verify_workspace import capture, click


def source(kind, slot="A"):
    assert bpy.ops.texture_studio.edit_mask(action='SOURCE', source=kind, slot=slot) == {'FINISHED'}


def current(addon):
    _, layer = active(addon)
    return addon.masks.attached(layer, layer[addon.layers.LAYER_ID])


def setup(addon):
    cube = bpy.context.object
    bevel = cube.modifiers.new("Rounded paint edges", 'BEVEL')
    bevel.width = .16
    bevel.segments = 4
    assert bpy.ops.object.modifier_apply(modifier=bevel.name) == {'FINISHED'}
    painted_metal(addon)
    current(addon).inputs["Invert A"].default_value = False
    return cube


def background(package):
    addon = install(package)
    cube = setup(addon)
    scene = bpy.context.scene
    scene.cycles.samples = 8
    scene.cycles.use_denoising = False
    scene.render.resolution_x = scene.render.resolution_y = 64
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    camera = scene.camera
    camera.data.type = 'ORTHO'
    camera.data.ortho_scale = 2.4
    camera.location = (0, -6, 0)
    camera.rotation_euler = (-camera.location).to_track_quat('-Z', 'Y').to_euler()
    temp = Path(os.environ["TMP"])
    scene.render.filepath = str(temp / "effect.exr")
    # A bar in front of the cube gives the cavity source a measurable contact.
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0, -1.07, -.2))
    bar = bpy.context.object
    bar.scale = (.8, .14, .12)
    bar.select_set(False)
    cube.select_set(True)
    bpy.context.view_layer.objects.active = cube

    def render():
        assert bpy.ops.render.render(write_still=True) == {'FINISHED'}
        image = bpy.data.images.load(bpy.context.scene.render.filepath, check_existing=False)
        values = image.pixels[:]
        bpy.data.images.remove(image)
        return values

    def pixel(values, x, y):
        return values[4 * (64 * y + x)]

    assert bpy.ops.texture_studio.edit_mask(action='PREVIEW') == {'FINISHED'}
    scenes = {}
    for engine in ('CYCLES', 'BLENDER_EEVEE'):
        scene.render.engine = engine
        for kind, _, _ in addon.effect_masks.SOURCES:
            source(kind)
            mask = current(addon)
            assert addon.masks.source_type(mask, "A") == kind
            assert addon.masks.effect_node(mask, "A", kind)
            if kind == 'DUST':
                cube.rotation_euler.x = 1.0
            values = render()
            cube.rotation_euler.x = 0
            area = [pixel(values, x, y) for y in range(13, 51) for x in range(13, 51)
                    if not 23 <= y <= 30]
            print(engine, kind, min(area), max(area), flush=True)
            if kind not in {'WEAR', 'CAVITY'}:
                assert max(area) - min(area) > .12, (engine, kind)
            if kind == 'HEIGHT':
                assert pixel(values, 20, 48) > .9 and pixel(values, 20, 17) < .02
                scenes[engine] = pixel(values, 20, 43)
            if engine == 'CYCLES' and kind == 'WEAR':
                assert max(pixel(values, x, 42) for x in range(6, 13)) > .2
                assert pixel(values, 32, 42) < .1
            if engine == 'CYCLES' and kind == 'CAVITY':
                assert max(area) > .2 and min(area) < .1
    assert abs(scenes['CYCLES'] - scenes['BLENDER_EEVEE']) < .06
    bpy.data.objects.remove(bar, do_unlink=True)

    source('WEAR')
    output = temp / "edge-wear-mask.png"
    assert bpy.ops.texture_studio.export_mask(filepath=str(output), resolution='512') == {'FINISHED'}
    image = bpy.data.images.load(str(output), check_existing=False)
    image.colorspace_settings.name = "Non-Color"
    try:
        values = image.pixels[::4]
        assert min(values) < 0.02 and max(values) > 0.2
    finally:
        bpy.data.images.remove(image)

    source('HEIGHT')
    source('DIRT', "B")
    mask = current(addon)
    height = addon.masks.effect_node(mask, "A", 'HEIGHT')
    height.inputs["Coverage"].default_value = .61
    source('NOISE')
    source('HEIGHT')
    assert addon.masks.effect_node(mask, "A", 'HEIGHT') == height
    assert bpy.ops.texture_studio.edit_mask(action='COMBINE', operation='MULTIPLY') == {'FINISHED'}
    scene.render.engine = 'CYCLES'
    mask.inputs["Invert A"].default_value = True
    inverted = render()
    assert pixel(inverted, 20, 48) < .02
    mask.inputs["Invert A"].default_value = False
    multiplied = render()
    assert bpy.ops.texture_studio.edit_mask(action='COMBINE', operation='MAXIMUM') == {'FINISHED'}
    maximum = render()
    assert max(pixel(maximum, x, y) - pixel(multiplied, x, y)
               for y in range(12, 52) for x in range(12, 52)) > .3

    assert bpy.ops.texture_studio.edit_layers(action='DUPLICATE') == {'FINISHED'}
    copy = current(addon)
    addon.masks.effect_node(copy, "A", 'HEIGHT').inputs["Coverage"].default_value = .2
    assert abs(height.inputs["Coverage"].default_value - .61) < .001
    assert addon.masks.source_type(copy, "B") == 'DIRT'
    assert bpy.ops.texture_studio.edit_layers(action='REMOVE') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_mask(action='RETURN') == {'FINISHED'}
    source('NONE', "B")
    source('WEAR')
    material = cube.active_material
    assert bpy.ops.texture_studio.bake_proof(resolution='128') == {'FINISHED'}
    proof = material[addon.bake_proof.LAST_PROOF]
    pixels = proof.pixels[:]
    assert proof.packed_file
    assert sum(b - r > .1 for r, b in zip(pixels[::4], pixels[2::4])) > 100
    assert sum(r > .2 and abs(b - r) < .1 for r, b in zip(pixels[::4], pixels[2::4])) > 100
    saved = temp / "effects.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert addon.masks.source_type(current(addon), "A") == 'WEAR'
    source('HEIGHT')
    restored = addon.masks.effect_node(current(addon), "A", 'HEIGHT')
    assert abs(restored.inputs["Coverage"].default_value - .61) < .001
    assert bpy.ops.texture_studio.add_filter(kind='INVERT', channel='Base Color') == {'FINISHED'}
    assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
    source('HEIGHT')
    stack, layer = active(addon)
    graph = bpy.context.object.active_material.node_tree
    output = graph.get_output_node('ALL')
    emission = graph.nodes.new('ShaderNodeEmission')
    graph.links.new(stack.outputs["Base Color"], emission.inputs["Color"])
    graph.links.new(emission.outputs[0], output.inputs["Surface"])
    filtered = render()
    layer.inputs["Visible"].default_value = False
    original = render()
    for y in (16, 48):
        before = pixel(original, 32, y)
        after = pixel(filtered, 32, y)
        expected = before if y == 16 else 1 - before
        assert abs(after - expected) < .03, (before, after, expected)
    print("EFFECT_MASKS_ENGINES_COMBINE_DUPLICATE_REOPEN_BAKE_FILTER_OK", flush=True)


def gui(package, screenshots):
    addon = install(package)
    setup(addon)
    window = bpy.context.window
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(7):
        yield
    view = configure_view(window)
    view.spaces.active.region_3d.view_rotation = Vector((2, 5, -2)).to_track_quat('-Z', 'Y')
    view.spaces.active.show_region_ui = True
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    inspector_region = next(region for region in inspector.regions if region.type == 'WINDOW')
    yield
    sidebar = next(region for region in view.regions if region.type == 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    for _ in range(14):
        yield
    yield from click(window, inspector_region, 34, 448)
    capture(window, screenshots / "01-noise.png")
    yield from click(window, sidebar, 207, 288)
    for _ in range(3):
        yield
    capture(window, screenshots / "02-source-menu.png")


    panels = (addon.ui.TEXTURE_STUDIO_PT_workspace_layers, addon.ui.TEXTURE_STUDIO_PT_layers)
    observed = {}

    def observer(panel):
        def draw(self, context):
            mask = current(addon)
            if mask is not None:
                observed[panel] = addon.masks.source_type(mask, "A")
        return draw

    callbacks = {panel: observer(panel) for panel in panels}
    for panel, callback in callbacks.items():
        panel.append(callback)
    for kind in ('WEAR', 'DIRT'):
        observed.clear()
        if kind == 'WEAR':
            yield from click(window, sidebar, 207, 378)
            assert addon.masks.source_type(current(addon), "A") == 'WEAR'
            current(addon).inputs["Invert A"].default_value = True
        else:
            with bpy.context.temp_override(area=inspector, region=inspector_region):
                assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
                _, dirt = active(addon)
                dirt.inputs["Base Color"].default_value = (.13, .059, .018, 1)
                assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
                source('DIRT')
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=view.x + 200, y=view.y + 200)
        for editor in (inspector, view):
            editor.tag_redraw()
        for _ in range(16):
            yield
        assert all(observed.get(panel) == kind for panel in panels), observed
        capture(window, screenshots / f"03-{kind.lower()}.png")
    for panel, callback in callbacks.items():
        panel.remove(callback)

    window.workspace = bpy.data.workspaces["Layout"]
    for _ in range(7):
        yield
    view = configure_view(window)
    view.spaces.active.region_3d.view_rotation = Vector((2, 5, -2)).to_track_quat('-Z', 'Y')
    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(region for region in view.regions if region.type == 'UI')
    sidebar.active_panel_category = 'Maggioni Texture Studio'
    for _ in range(14):
        yield
    capture(window, screenshots / "04-layout.png")
    material_name = bpy.context.object.active_material.name
    saved = Path(os.environ["TMP"]) / "effect-layout.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(saved)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(saved), load_ui=True) == {'FINISHED'}
    for _ in range(5):
        yield
    assert bpy.context.workspace.name == "Layout"
    assert bpy.context.object.active_material.name == material_name
    assert addon.masks.source_type(current(addon), "A") == 'DIRT'
    print("EFFECT_MASKS_BIDIRECTIONAL_DRAW_LAYOUT_REOPEN_OK", flush=True)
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
