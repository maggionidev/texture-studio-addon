# SPDX-License-Identifier: GPL-3.0-or-later

"""Check native procedural patterns, mapping, and layer lifecycle."""

import os
from pathlib import Path
import sys
import traceback

import addon_utils
import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_blends import diagnostic
from verify_extension import capture_viewport, install
from verify_layer_groups import create_group_scene


def selected(addon, material):
    _, stack, conflict = addon.layers.inspect(material)
    assert not conflict
    layer = addon.layers.active(material, stack.node_tree)
    return stack, layer, addon.procedural.attached(layer, layer[addon.layers.LAYER_ID])


def difference(first, second):
    return max(abs(a - b) for row_a, row_b in zip(first, second, strict=True)
               for a, b in zip(row_a, row_b, strict=True))


def run(package, temp):
    scene, cube, plane = create_group_scene()
    scene.render.image_settings.file_format = 'OPEN_EXR'
    scene.render.image_settings.color_depth = '32'
    previous = package.with_name("texture_studio-0.6.2.zip")
    if previous.is_file():
        old = install(previous)
        material = old.materials.create_material(plane)
        old_fill = old.layers.edit(material, 'ADD')
        old_fill.inputs["Opacity"].default_value = 0.65
        old_layer = old_fill[old.layers.LAYER_ID]
        file = temp / "before-procedural.blend"
        assert bpy.ops.wm.save_as_mainfile(filepath=str(file)) == {'FINISHED'}
        addon = install(package)
        assert bpy.ops.wm.open_mainfile(filepath=str(file)) == {'FINISHED'}
        scene = bpy.context.scene
        cube = scene.objects["Cube"]
        plane = scene.objects["Plane"]
        material = plane.active_material
        _, old_fill, old_source = selected(addon, material)
        assert old_source is None and old_fill[addon.layers.LAYER_ID] == old_layer
        assert abs(old_fill.inputs["Opacity"].default_value - 0.65) < 0.001
        old_fill.inputs["Opacity"].default_value = 0
        print("PROCEDURAL_UPGRADE_0_6_2_TO_0_7_0_OK", flush=True)
    else:
        addon = install(package)
        material = addon.materials.create_material(plane)
    target = addon.materials.create_material(cube)
    bpy.context.view_layer.objects.active = plane
    assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
    stack, fill, _ = selected(addon, material)
    fill.inputs["Base Color"].default_value = (0.2, 0.3, 0.4, 1.0)
    original = tuple(fill.inputs["Base Color"].default_value)
    graph = material.node_tree
    surface = next(node for node in graph.nodes if node.type == 'OUTPUT_MATERIAL').inputs["Surface"]

    def render(channel="Base Color"):
        return diagnostic(scene, graph, surface, stack.outputs[channel], temp,
                          columns=tuple(range(6, 26)))

    before = render()
    assert difference(before, [original[:3]] * len(before)) < 0.01
    patterns = {}
    edit = bpy.ops.texture_studio.edit_procedural
    node = stack.node_tree.nodes.new('ShaderNodeRGB')
    link = stack.node_tree.links.new(node.outputs[0], fill.inputs["Base Color"])
    assert edit(action='PATTERN', pattern='NOISE') == {'CANCELLED'}
    assert fill.inputs["Base Color"].links[0] == link
    stack.node_tree.nodes.remove(node)
    for key, info in addon.procedural.PATTERNS.items():
        assert edit(action='PATTERN', pattern=key) == {'FINISHED'}
        _, _, source = selected(addon, material)
        assert source.node_tree.nodes["Pattern"].bl_idname == info[1]
        assert addon.procedural.owns_input(source, fill.inputs["Base Color"])
        colors = render()
        assert difference(colors, [colors[0]] * len(colors)) > 0.04, key
        patterns[key] = colors
    assert difference(patterns['CHECKER'], patterns['NOISE']) > 0.2
    assert difference(patterns['LEATHER'], patterns['SKIN']) > 0.04

    assert edit(action='PATTERN', pattern='LEATHER') == {'FINISHED'}
    assert edit(action='SECOND_PATTERN', pattern='SKIN') == {'FINISHED'}
    tree = source.node_tree
    scale = tree.nodes["Pattern"].inputs["Scale"]
    assert scale.default_value == 65
    scale.default_value = 48
    assert edit(action='PROJECTION', projection='Triplanar') == {'FINISHED'}
    native = addon.procedural.triplanar.native
    leather = native(tree.nodes["Pattern"])
    skin = native(tree.nodes[addon.procedural.SECOND_PATTERN])
    assert leather.feature == 'DISTANCE_TO_EDGE' and leather.inputs["Scale"].default_value == 48
    assert skin.type == 'GROUP' and skin.inputs["Scale"].default_value == 55
    assert abs(skin.inputs["Micro Detail"].default_value - 0.14) < 0.001
    assert edit(action='PROJECTION', projection='Generated') == {'FINISHED'}
    assert tree.nodes["Pattern"].inputs["Scale"].default_value == 48
    assert edit(action='REMOVE_SECOND') == {'FINISHED'}

    assert edit(action='PATTERN', pattern='GRADIENT') == {'FINISHED'}
    assert edit(action='SECOND_PATTERN', pattern='CHECKER') == {'FINISHED'}
    tree = source.node_tree
    amount = addon.procedural.mix_inputs(tree)["Factor"]
    assert tree.nodes["Pattern"]["pattern"] == 'GRADIENT'
    links = {link.as_pointer() for link in tree.links}
    amount.default_value = 0
    assert difference(render(), patterns['GRADIENT']) < 0.01
    amount.default_value = 1
    assert difference(render(), patterns['CHECKER']) < 0.01
    assert {link.as_pointer() for link in tree.links} == links
    amount.default_value = 0.35
    recipes = {
        'MIX': lambda a, b: b,
        'MULTIPLY': lambda a, b: a * b,
        'ADD': lambda a, b: a + b,
        'SUBTRACT': lambda a, b: a - b,
        'MAXIMUM': max,
    }
    for operation, combine in recipes.items():
        assert edit(action='COMBINE', combination=operation) == {'FINISHED'}
        expected = [[max(0, min(1, 0.65 * a + 0.35 * combine(a, b)))
                     for a, b in zip(first, second, strict=True)]
                    for first, second in zip(patterns['GRADIENT'], patterns['CHECKER'], strict=True)]
        measured = render()
        # Exclude checker boundaries where averaging precedes the nonlinear clamp in the expectation.
        stable = [index for index, color in enumerate(patterns['CHECKER'])
                  if color[0] < 0.02 or color[0] > 0.98]
        assert len(stable) >= 8
        error = difference([measured[index] for index in stable], [expected[index] for index in stable])
        assert error < 0.02, (operation, error)
    secondary = tree.nodes[addon.procedural.SECOND_PATTERN]
    assert edit(action='PATTERN', pattern='WAVE') == {'FINISHED'}
    assert tree.nodes[addon.procedural.SECOND_PATTERN] == secondary
    assert edit(action='SECOND_PATTERN', pattern='WAVE') == {'FINISHED'}
    assert tree.nodes["Pattern"] != tree.nodes[addon.procedural.SECOND_PATTERN]
    assert edit(action='PATTERN', pattern='GRADIENT') == {'FINISHED'}
    assert edit(action='REMOVE_SECOND') == {'FINISHED'}
    assert difference(render(), patterns['GRADIENT']) < 0.01
    assert edit(action='PROJECTION', projection='UV') == {'FINISHED'}
    manual_node = tree.nodes.new('ShaderNodeValue')
    assert edit(action='REMOVE') == {'CANCELLED'}
    assert tree.nodes.get(manual_node.name) == manual_node
    tree.nodes.remove(manual_node)
    assert addon.procedural.projection(tree) == "UV"
    ramp = tree.nodes["Color Ramp"].color_ramp
    ramp.elements[0].color = (0.8, 0.1, 0.0, 1.0)
    ramp.elements[1].color = (0.0, 0.2, 0.8, 1.0)
    uv = render()
    assert uv[0][0] > uv[-1][0] and uv[-1][2] > uv[0][2], uv
    assert edit(action='PROJECTION', projection='Object') == {'FINISHED'}
    mapped = render()
    assert difference(uv, mapped) > 0.12
    links = {link.as_pointer() for link in tree.links}
    stack_links = {link.as_pointer() for link in stack.node_tree.links}
    mapping = tree.nodes["Mapping"]
    mapping.inputs["Scale"].default_value = (0.75, 1, 1)
    mapping.inputs["Rotation"].default_value = (0, 0, 0.3)
    mapping.inputs["Location"].default_value = (0.3, 0, 0)
    tree.nodes["Contrast"].inputs[1].default_value = 1.5
    tree.nodes["Intensity"].inputs[1].default_value = 0.9
    assert difference(render(), mapped) > 0.1
    assert {link.as_pointer() for link in tree.links} == links
    assert {link.as_pointer() for link in stack.node_tree.links} == stack_links

    assert edit(action='RELIEF', enabled=True) == {'FINISHED'}
    height = render("Height")
    assert height[0][0] < height[-1][0] and 0.02 < height[-1][0] <= 0.105
    assert addon.procedural.owns_input(source, fill.inputs["Height"])
    assert edit(action='RELIEF', enabled=False) == {'FINISHED'}
    assert not fill.inputs["Height"].is_linked and not fill.inputs["Use Height"].default_value
    assert edit(action='RELIEF', enabled=True) == {'FINISHED'}
    assert edit(action='SECOND_PATTERN', pattern='WHITE_NOISE') == {'FINISHED'}
    tree.nodes["Second Cell Scale"].inputs["Scale"].default_value = 12
    assert edit(action='COMBINE', combination='MULTIPLY') == {'FINISHED'}
    assert difference(render("Height"), height) > 0.01
    assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
    assert bpy.ops.texture_studio.set_layer_blend(channel="Height", mode='ADD') == {'FINISHED'}
    addon.layers.edit(material, 'DUPLICATE')
    _, _, duplicate = selected(addon, material)
    assert duplicate.node_tree != tree
    addon.procedural.mix_inputs(duplicate.node_tree)["Factor"].default_value = 0.25
    assert addon.procedural.mix_inputs(tree)["Factor"].default_value == 0.5
    duplicate.node_tree.nodes["Intensity"].inputs[1].default_value = 0.3
    assert abs(tree.nodes["Intensity"].inputs[1].default_value - 0.9) < 0.001
    addon.layers.edit(material, 'REMOVE')

    copy = addon.layers.copy_to_material(material, target)
    _, _, copied = selected(addon, target)
    assert copied.node_tree != tree
    assert addon.procedural.owns_input(copied, copy.inputs["Height"])
    assert addon.masks.attached(copy, copy[addon.layers.LAYER_ID]) is not None

    expected = render()
    file = temp / "procedure.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(file)) == {'FINISHED'}
    assert bpy.ops.wm.open_mainfile(filepath=str(file)) == {'FINISHED'}
    scene = bpy.context.scene
    material = scene.objects["Plane"].active_material
    stack, fill, source = selected(addon, material)
    graph = material.node_tree
    surface = next(node for node in graph.nodes if node.type == 'OUTPUT_MATERIAL').inputs["Surface"]
    assert addon.procedural.projection(source.node_tree) == "Object"
    assert source.node_tree.nodes["Pattern Mix"]["mode"] == 'MULTIPLY'
    assert source.node_tree.nodes[addon.procedural.SECOND_PATTERN]["pattern"] == 'WHITE_NOISE'
    assert source.node_tree.nodes["Second Cell Scale"].inputs["Scale"].default_value == 12
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 4
    addon_utils.disable(addon.__name__, default_set=True)
    assert difference(render(), expected) < 0.07
    addon_utils.enable(addon.__name__, default_set=True)
    assert edit(action='REMOVE') == {'FINISHED'}
    assert not fill.inputs["Base Color"].is_linked and not fill.inputs["Height"].is_linked
    assert not fill.inputs["Use Height"].default_value
    assert tuple(fill.inputs["Base Color"].default_value) == original

    shared = scene.objects["Cube"].active_material
    assert bpy.ops.mesh.primitive_uv_sphere_add(location=(3, 0, 0)) == {'FINISHED'}
    sphere = bpy.context.object
    sphere.data.materials.append(shared)
    assert edit(action='PROJECTION', projection='UV') == {'FINISHED'}
    assert bpy.ops.mesh.primitive_cylinder_add(location=(-3, 0, 0)) == {'FINISHED'}
    cylinder = bpy.context.object
    cylinder.data.materials.append(shared)
    assert edit(action='PROJECTION', projection='Generated') == {'FINISHED'}
    cylinder.data.uv_layers.remove(cylinder.data.uv_layers.active)
    assert edit(action='PROJECTION', projection='UV') == {'CANCELLED'}
    _, shared_fill, shared_source = selected(addon, shared)
    assert addon.procedural.projection(shared_source.node_tree) == "Generated"
    assert sphere.data.uv_layers.active and sphere.active_material == cylinder.active_material
    external = shared_fill.id_data.nodes.new('ShaderNodeValue')
    external_link = shared_fill.id_data.links.new(external.outputs[0], shared_fill.inputs["Height"])
    assert edit(action='REMOVE') == {'FINISHED'}
    assert shared_fill.inputs["Height"].links[0] == external_link
    assert shared_fill.inputs["Use Height"].default_value
    print("PROCEDURAL_PATTERNS_MAPPING_RELIEF_COPY_REOPEN_OK", flush=True)
    print("PROCEDURAL_PATTERN_COMBINATION_OK", flush=True)


def graphical(package, screenshots):
    window = bpy.context.window_manager.windows[0]
    area = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    sidebar = next(region for region in area.regions if region.type == 'UI')
    region = next(region for region in area.regions if region.type == 'WINDOW')
    space = area.spaces.active

    def click_sidebar(horizontal, vertical):
        scale = bpy.context.preferences.system.ui_scale
        x = sidebar.x + round(horizontal * scale)
        y = sidebar.y + sidebar.height - round(vertical * scale)
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
        yield
        window.event_simulate(type='LEFTMOUSE', value='PRESS', x=x, y=y)
        window.event_simulate(type='LEFTMOUSE', value='RELEASE', x=x, y=y)
        yield

    def steps():
        addon = install(package)
        space.show_region_ui = True
        yield
        sidebar.active_panel_category = "Maggioni Texture Studio"
        scene = bpy.context.scene
        cube = scene.objects["Cube"]
        assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
        assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
        _, layer, _ = selected(addon, cube.active_material)
        layer.label = "Procedural Finish"
        layer.inputs["Base Color"].default_value = (0.1, 0.24, 0.42, 1)
        with bpy.context.temp_override(window=window, area=area, region=region):
            bpy.ops.view3d.view_selected(use_all_regions=False)
        yield
        space.region_3d.view_distance *= 1.3
        space.overlay.show_overlays = False
        space.shading.type = 'MATERIAL'
        for _ in range(12):
            yield
        # Collapse Layers to leave enough room to inspect the pattern controls.
        yield from click_sidebar(12, 12)
        before = screenshots / "01-before-pattern.png"
        capture_viewport(window, area, before)
        assert bpy.ops.texture_studio.edit_procedural(action='PATTERN', pattern='WAVE') == {'FINISHED'}
        _, layer, source = selected(addon, cube.active_material)
        tree = source.node_tree
        tree.nodes["Pattern"].inputs["Scale"].default_value = 3
        tree.nodes["Pattern"].inputs["Distortion"].default_value = 3.5
        ramp = tree.nodes["Color Ramp"].color_ramp
        ramp.elements[0].color = (0.035, 0.085, 0.24, 1)
        ramp.elements[1].color = (0.88, 0.3, 0.08, 1)
        yield
        yield from click_sidebar(40, 350)
        assert addon.procedural.owns_input(source, layer.inputs["Height"]), "Relief click did not reach the control"
        for _ in range(20):
            yield
        after = screenshots / "02-wave-and-relief.png"
        capture_viewport(window, area, after)
        assert before.read_bytes() != after.read_bytes()
        yield from click_sidebar(27, 325)
        yield from click_sidebar(27, 305)
        capture_viewport(window, area, screenshots / "03-mapping-and-ramp.png")
        for key in ('LEATHER', 'SKIN'):
            assert bpy.ops.texture_studio.edit_procedural(action='PATTERN', pattern=key) == {'FINISHED'}
            if key == 'SKIN':
                ramp.elements[0].color = (0.38, 0.19, 0.12, 1)
                ramp.elements[1].color = (0.52, 0.28, 0.19, 1)
                tree.nodes["Relief"].inputs[1].default_value = 0.025
            for _ in range(12):
                yield
            capture_viewport(window, area, screenshots / f"{key.lower()}-relief.png")
        print("PROCEDURAL_VIEWPORT_OK", flush=True)
        bpy.ops.wm.quit_blender()

    workflow = steps()

    def advance():
        try:
            area.tag_redraw()
            next(workflow)
        except StopIteration:
            return None
        except Exception:
            traceback.print_exc()
            sys.stderr.flush()
            os._exit(1)
        return 0.35

    bpy.app.timers.register(advance, first_interval=0.35)


if __name__ == "__main__":
    paths = [Path(item) for item in sys.argv[sys.argv.index("--") + 1:]]
    if bpy.app.background:
        run(paths[0], Path(os.environ["TMP"]))
    else:
        graphical(*paths)
