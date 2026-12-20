# SPDX-License-Identifier: GPL-3.0-or-later

"""Verify the packaged extension in a dedicated Blender process."""

import os
from pathlib import Path
import sys
import tomllib
import traceback
from zipfile import ZipFile

import addon_utils
import bpy


PANEL_LABELS = ("Layers", "Procedural", "Library", "Bake")


def install(package):
    with ZipFile(package) as archive:
        names = set(archive.namelist())
        assert {"blender_manifest.toml", "__init__.py", "ui.py", "LICENSE"} <= names
        assert not any("__pycache__" in name or name.endswith(".pyc") for name in names)

        manifest = tomllib.loads(archive.read("blender_manifest.toml").decode("utf-8"))

    repo = next(repo for repo in bpy.context.preferences.extensions.repos
                if repo.module == "user_default")
    assert Path(repo.directory).resolve().is_relative_to(
        Path(os.environ["BLENDER_USER_EXTENSIONS"]).resolve()
    )
    assert bpy.ops.extensions.package_install_files(
        filepath=str(package), repo=repo.module, enable_on_install=True,
    ) == {'FINISHED'}
    module_name = f"bl_ext.{repo.module}.{manifest['id']}"
    assert addon_utils.check(module_name) == (True, True)
    module = sys.modules[module_name]
    assert Path(module.__file__).resolve().is_relative_to(Path(repo.directory).resolve())
    return module


def make_fixture():
    scene = bpy.context.scene
    cube = scene.objects["Cube"]
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.65, location=(2.5, 0, 0))
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 2.5, 0))
    bpy.ops.mesh.primitive_cylinder_add(radius=0.65, depth=1.5, location=(-2.5, 0, 0))
    material = bpy.data.materials.new("Fixture Material")
    cube.data.materials.append(material)
    bpy.context.object.data.materials.append(material)


def scene_state():
    scene = bpy.context.scene
    meshes = tuple(
        (obj.name, obj.data.as_pointer(), tuple(obj.location),
         tuple(tuple(uv.vector) for layer in obj.data.uv_layers for uv in layer.uv),
         tuple(mat.name for mat in obj.data.materials))
        for obj in scene.objects if obj.type == 'MESH'
    )
    materials = tuple(
        (mat.name, tuple(node.type for node in mat.node_tree.nodes),
         tuple((link.from_node.type, link.to_node.type) for link in mat.node_tree.links))
        for mat in bpy.data.materials if mat.node_tree
    )
    assert len(meshes) == 4 and all(mesh[3] for mesh in meshes) and materials
    return meshes, materials, tuple(obj.name for obj in bpy.context.selected_objects), scene.render.engine


def check_panels(module, enabled):
    panels = module.ui.PANELS
    assert tuple(panel.bl_label for panel in panels) == PANEL_LABELS
    assert tuple(panel.bl_order for panel in panels) == tuple(range(len(PANEL_LABELS)))
    for panel in panels:
        assert (panel.bl_space_type, panel.bl_region_type, panel.bl_category) == (
            'VIEW_3D', 'UI', "Maggioni Texture Studio",
        )
        assert panel.is_registered == enabled
        assert (getattr(bpy.types, panel.__name__, None) is panel) == enabled


def run_lifecycle(module, baseline):
    check_panels(module, True)
    name = module.__name__
    addon_utils.disable(name, default_set=True)
    assert addon_utils.check(name) == (False, False)
    check_panels(module, False)
    assert scene_state() == baseline

    module = addon_utils.enable(name, default_set=True)
    assert module is not None and addon_utils.check(name) == (True, True)
    check_panels(module, True)
    old_panels = module.ui.PANELS
    module.reload_ui()
    assert not any(panel.is_registered for panel in old_panels)
    check_panels(module, True)
    assert scene_state() == baseline
    print("FOUNDATION_LIFECYCLE_OK", flush=True)


def capture_viewport(window, area, path):
    main_region = next(region for region in area.regions if region.type == 'WINDOW')
    with bpy.context.temp_override(window=window, area=area, region=main_region):
        assert bpy.ops.screen.screenshot_area(filepath=str(path), hide_props_region=False) == {'FINISHED'}
    assert path.stat().st_size > 100


def run_graphical(package, screenshots, baseline):
    window = bpy.context.window_manager.windows[0]
    area = next(area for area in window.screen.areas if area.type == 'VIEW_3D')
    sidebar = next(region for region in area.regions if region.type == 'UI')

    def steps():
        area.spaces.active.show_region_ui = False
        area.tag_redraw()
        yield
        x, y = area.x + area.width // 2, area.y + area.height // 2
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
        window.event_simulate(type='N', value='PRESS', x=x, y=y)
        window.event_simulate(type='N', value='RELEASE', x=x, y=y)
        yield
        assert area.spaces.active.show_region_ui
        capture_viewport(window, area, screenshots / "01-before-install.png")
        module = install(package)
        run_lifecycle(module, baseline)
        area.tag_redraw()
        yield
        sidebar.active_panel_category = "Maggioni Texture Studio"
        area.tag_redraw()
        yield
        assert sidebar.active_panel_category == "Maggioni Texture Studio"
        capture_viewport(window, area, screenshots / "02-after-reactivation.png")
        bpy.ops.object.select_all(action='DESELECT')
        for object_name, color, roughness, metallic in (
            ("Cube", (0.035, 0.3, 0.62, 1.0), 0.24, 0.65),
            ("Sphere", (0.68, 0.12, 0.025, 1.0), 0.36, 0.25),
        ):
            obj = bpy.context.scene.objects[object_name]
            bpy.context.view_layer.objects.active = obj
            obj.select_set(True)
            assert bpy.ops.texture_studio.create_material() == {'FINISHED'}
            group = module.materials.editable_group(obj.active_material)
            group.inputs["Base Color"].default_value = color
            group.inputs["Roughness"].default_value = roughness
            group.inputs["Metallic"].default_value = metallic
            if object_name == "Cube":
                obj.select_set(False)
        area.spaces.active.shading.type = 'MATERIAL'
        area.tag_redraw()
        for _ in range(5):
            yield
        capture_viewport(window, area, screenshots / "03-managed-materials.png")
        print("FOUNDATION_VIEWPORT_OK", flush=True)
        print("PBR_VIEWPORT_OK", flush=True)
        region = next(region for region in area.regions if region.type == 'WINDOW')
        with bpy.context.temp_override(window=window, area=area, region=region):
            material = bpy.context.object.active_material
            for label, channel, value, opacity in (
                ("Indigo", "Base Color", (0.045, 0.09, 0.72, 1.0), 1.0),
                ("Matte Finish", "Roughness", 0.75, 1.0),
                ("Warm Tint", "Base Color", (0.66, 0.10, 0.025, 1.0), 0.65),
            ):
                assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
                _, stack, conflict = module.layers.inspect(material)
                assert not conflict
                node = module.layers.active(material, stack.node_tree)
                node.label = label
                module.layers.set_channel_enabled(material, "Base Color", channel == "Base Color")
                module.layers.set_channel_enabled(material, channel, True)
                node.inputs[channel].default_value = value
                node.inputs["Opacity"].default_value = opacity

            assert bpy.ops.ed.undo_push(message="Before Fill Layer duplication") == {'FINISHED'}
            assert bpy.ops.texture_studio.edit_layers('EXEC_DEFAULT', True, action='DUPLICATE') == {'FINISHED'}
            assert len(module.layers.ordered(stack.node_tree)) == 4
            assert bpy.ops.ed.undo() == {'FINISHED'}
            material = bpy.context.object.active_material
            _, stack, conflict = module.layers.inspect(material)
            assert not conflict and len(module.layers.ordered(stack.node_tree)) == 3
            assert bpy.ops.ed.redo() == {'FINISHED'}
            material = bpy.context.object.active_material
            _, stack, conflict = module.layers.inspect(material)
            assert not conflict and len(module.layers.ordered(stack.node_tree)) == 4
            assert bpy.ops.ed.undo() == {'FINISHED'}

        area.tag_redraw()
        for _ in range(5):
            yield
        capture_viewport(window, area, screenshots / "04-fill-layers.png")
        print("FILL_LAYERS_VIEWPORT_AND_UNDO_OK", flush=True)

        material = bpy.context.object.active_material
        group_api = module.layers
        _, stack, conflict = group_api.inspect(material)
        assert not conflict
        by_label = {node.label: node for node in group_api.ordered(stack.node_tree)}
        assert bpy.ops.texture_studio.edit_layers(action='ADD_GROUP') == {'FINISHED'}
        group = group_api.active(material, stack.node_tree)
        group.label = "Surface Finish"
        group.inputs["Opacity"].default_value = 0.55
        for name in ("Matte Finish", "Warm Tint"):
            node = by_label[name]
            setattr(material, group_api.ACTIVE_INDEX, stack.node_tree.nodes.find(node.name))
            assert bpy.ops.texture_studio.edit_layers(
                action='REPARENT', destination=group[group_api.LAYER_ID],
            ) == {'FINISHED'}
        setattr(material, group_api.ACTIVE_INDEX, stack.node_tree.nodes.find(group.name))
        area.tag_redraw()
        for _ in range(3):
            yield
        capture_viewport(window, area, screenshots / "05-grouped-layers.png")

        with bpy.context.temp_override(window=window, area=area, region=region):
            assert bpy.ops.texture_studio.copy_layer_to_material('INVOKE_DEFAULT') == {'RUNNING_MODAL'}
        yield
        capture_viewport(window, area, screenshots / "05-target-dialog.png")
        window.event_simulate(type='ESC', value='PRESS')
        window.event_simulate(type='ESC', value='RELEASE')
        yield

        cube = bpy.context.scene.objects["Cube"]
        assert bpy.ops.texture_studio.copy_layer_to_material(
            target=cube.active_material.name,
        ) == {'FINISHED'}
        bpy.context.object.select_set(False)
        cube.select_set(True)
        bpy.context.view_layer.objects.active = cube
        area.tag_redraw()
        for _ in range(3):
            yield
        capture_viewport(window, area, screenshots / "06-copied-group.png")
        print("LAYER_GROUP_COPY_VIEWPORT_OK", flush=True)

        material = cube.active_material
        _, stack, conflict = group_api.inspect(material)
        assert not conflict
        while group_api.ordered(stack.node_tree):
            previous = group_api.ordered(stack.node_tree)[-1]
            setattr(material, group_api.ACTIVE_INDEX, stack.node_tree.nodes.find(previous.name))
            assert bpy.ops.texture_studio.edit_layers(action='REMOVE') == {'FINISHED'}
        stack.inputs["Base Color"].default_value = (0.26, 0.32, 0.40, 1.0)
        stack.inputs["Metallic"].default_value = 0.95
        stack.inputs["Roughness"].default_value = 0.25
        assert bpy.ops.texture_studio.edit_layers(action='ADD') == {'FINISHED'}
        rust = group_api.active(material, stack.node_tree)
        rust.label = "Rust"
        for channel, value in (
            ("Base Color", (0.52, 0.12, 0.025, 1.0)), ("Metallic", 0.08), ("Roughness", 0.83),
        ):
            assert bpy.ops.texture_studio.set_layer_channel(channel=channel, enabled=True) == {'FINISHED'}
            rust.inputs[channel].default_value = value
        with bpy.context.temp_override(window=window, area=area, region=region):
            bpy.ops.view3d.view_selected(use_all_regions=False)
        yield
        area.spaces.active.region_3d.view_distance *= 1.45
        area.spaces.active.overlay.show_overlays = False
        for _ in range(8):
            yield
        capture_viewport(window, area, screenshots / "07-unmasked-rust.png")

        assert bpy.ops.texture_studio.edit_mask(action='ADD') == {'FINISHED'}
        mask = module.masks.attached(rust, rust[group_api.LAYER_ID])
        noise, _ = module.masks.source_nodes(mask, "A")
        noise.inputs["Scale"].default_value = 4.0
        assert bpy.ops.texture_studio.edit_mask(action='SOURCE', slot='B', source='NOISE') == {'FINISHED'}
        noise, _ = module.masks.source_nodes(mask, "B")
        noise.inputs["Scale"].default_value = 11.0
        area.tag_redraw()
        for _ in range(16):
            yield
        composed_path = screenshots / "08-masked-rust.png"
        capture_viewport(window, area, composed_path)
        assert bpy.ops.texture_studio.edit_mask(action='PREVIEW') == {'FINISHED'}
        for _ in range(16):
            area.tag_redraw()
            yield
        preview_path = screenshots / "09-isolated-mask.png"
        capture_viewport(window, area, preview_path)
        assert preview_path.read_bytes() != composed_path.read_bytes(), "Viewport buffer did not refresh"
        preview_image = bpy.data.images.load(str(preview_path), check_existing=False)
        width, height = preview_image.size
        center = 4 * ((height // 2 + 40) * width + width // 2 + 40)
        rgb = tuple(preview_image.pixels[center:center + 3])
        bpy.data.images.remove(preview_image)
        assert max(rgb) - min(rgb) < 0.04, rgb
        assert bpy.ops.texture_studio.edit_mask(action='RETURN') == {'FINISHED'}
        assert not module.masks.preview_owner(material)
        print("MASK_VIEWPORT_OK", flush=True)

        assert bpy.ops.texture_studio.set_layer_channel(channel="Normal", enabled=True) == {'FINISHED'}
        rust.inputs["Normal"].default_value = (0.67, 0.52, 0.97, 1.0)
        assert bpy.ops.texture_studio.set_layer_channel(channel="Height", enabled=True) == {'FINISHED'}
        rust.inputs["Height"].default_value = 0.37
        for channel, mode in (
            ("Base Color", 'MULTIPLY'), ("Roughness", 'ADD'), ("Normal", 'DETAIL'), ("Height", 'ADD'),
        ):
            assert bpy.ops.texture_studio.set_layer_blend(channel=channel, mode=mode) == {'FINISHED'}
        for _ in range(16):
            area.tag_redraw()
            yield
        capture_viewport(window, area, screenshots / "10-channel-blends.png")
        x, y = area.x + area.width // 2, area.y + area.height // 2
        window.event_simulate(type='MOUSEMOVE', value='NOTHING', x=x, y=y)
        yield
        with bpy.context.temp_override(window=window, area=area, region=region):
            assert bpy.ops.texture_studio.set_layer_blend('INVOKE_DEFAULT', channel="Normal") == {'RUNNING_MODAL'}
        yield
        capture_viewport(window, area, screenshots / "11-normal-mode-dialog.png")
        window.event_simulate(type='ESC', value='PRESS')
        window.event_simulate(type='ESC', value='RELEASE')
        yield
        print("CHANNEL_BLEND_VIEWPORT_OK", flush=True)
        bpy.ops.wm.quit_blender()

    workflow = steps()

    def advance():
        try:
            next(workflow)
        except StopIteration:
            return None
        except Exception:
            traceback.print_exc()
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(1)
        return 0.6

    bpy.app.timers.register(advance, first_interval=0.6)


if __name__ == "__main__":
    paths = [Path(path) for path in sys.argv[sys.argv.index("--") + 1:]]
    assert Path(bpy.app.tempdir).resolve().is_relative_to(Path(os.environ["TMP"]).resolve())
    make_fixture()
    baseline = scene_state()
    if bpy.app.background:
        run_lifecycle(install(paths[0]), baseline)
    else:
        run_graphical(paths[0], paths[1], baseline)
