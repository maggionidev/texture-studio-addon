# SPDX-License-Identifier: GPL-3.0-or-later

"""Check neutral upgrades, projection, and persistence for editable imported maps."""

import os
from pathlib import Path
import sys
import traceback

import bpy

sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_extension import install
from verify_pbr_import import fixture, material_state
from verify_text import configure_view
from verify_workspace import capture


def _settings(addon):
    _, _, _, source = material_state(addon)
    return source.node_tree.get(addon.pbr_maps.PROJECTION), {
        socket.name: socket.default_value for socket in source.inputs
    }


def _images(source):
    return {node.image for node in source.node_tree.nodes if node.type == 'TEX_IMAGE'}


def _check_projection(addon, mode):
    _, _, layer, source = material_state(addon)
    tree = source.node_tree
    assert tree[addon.pbr_maps.PROJECTION] == mode
    addon.pbr_maps.validate(source, layer)
    for node in tree.nodes:
        if node.type != 'TEX_IMAGE':
            continue
        uv = mode == 'UV' or node.get(addon.pbr_maps.NORMAL_UV)
        assert node.inputs["Vector"].links[0].from_node.name == (
            addon.pbr_maps.UV_SCALE if uv else addon.pbr_maps.PROJECTED_SCALE
        )
        assert node.projection == ('BOX' if mode == 'BOX' and not uv else 'FLAT')


def background(package, older):
    root = Path(os.environ["TMP"])
    _, archive, _ = fixture(root)
    start = install(older or package)
    assert bpy.ops.texture_studio.import_pbr(filepath=str(archive)) == {'FINISHED'}
    material, _, original, source = material_state(start)
    owner = original[start.layers.LAYER_ID]
    original_images = _images(source)
    if older:
        addon = install(package)
        assert not source.inputs
        previous = source.node_tree

        # Reject custom coordinate wiring without changing the existing material or images.
        texture = next(node for node in previous.nodes if node.type == 'TEX_IMAGE')
        coordinates = next(node for node in previous.nodes if node.type == 'TEX_COORD')
        previous.links.new(coordinates.outputs["Object"], texture.inputs["Vector"])
        assert bpy.ops.texture_studio.enable_pbr_controls() == {'CANCELLED'}
        assert source.node_tree == previous and not source.inputs
        previous.links.new(coordinates.outputs["UV"], texture.inputs["Vector"])
        assert bpy.ops.texture_studio.enable_pbr_controls() == {'FINISHED'}
        assert _images(source) == original_images
        assert bpy.context.object.active_material == material and original[addon.layers.LAYER_ID] == owner
        node_tree = source.node_tree
        assert bpy.ops.texture_studio.enable_pbr_controls() == {'FINISHED'}
        assert source.node_tree == node_tree
    else:
        addon = start
    proj, controls = _settings(addon)
    assert proj == 'UV' and controls and all(value == 1 for value in controls.values())
    assert addon.pbr_maps.SCALE in controls and len(controls) == len(source.outputs) + 1
    assert any(node.get(addon.pbr_maps.NORMAL_UV) for node in source.node_tree.nodes)
    _check_projection(addon, 'UV')
    group = source.node_tree
    coordinate = group.nodes[addon.pbr_maps.COORDINATES]
    projected = group.nodes[addon.pbr_maps.PROJECTED_SCALE]
    group.links.new(coordinate.outputs["Generated"], projected.inputs[0])
    assert bpy.ops.texture_studio.set_pbr_projection(projection='BOX') == {'CANCELLED'}
    assert projected.inputs[0].links[0].from_socket == coordinate.outputs["Generated"]
    assert _settings(addon)[0] == 'UV'
    group.links.new(coordinate.outputs["UV"], projected.inputs[0])

    for mode in ('GENERATED', 'BOX', 'UV', 'BOX'):
        assert bpy.ops.texture_studio.set_pbr_projection(projection=mode) == {'FINISHED'}
        _check_projection(addon, mode)
    source.inputs[addon.pbr_maps.SCALE].default_value = 3
    for channel, strength in (("Roughness", .6), ("Metallic", .35), ("Normal", 1.4), ("Height", 2)):
        source.inputs[addon.pbr_maps.strength_name(channel)].default_value = strength
    settings = _settings(addon)
    assert bpy.ops.texture_studio.edit_layers(action='DUPLICATE') == {'FINISHED'}
    _, stack, duplicate, duplicate_source = material_state(addon)
    assert addon.layers.ordered(stack.node_tree) == [original, duplicate]
    assert duplicate_source.node_tree != source.node_tree
    assert _settings(addon) == settings and _images(duplicate_source) == _images(source)
    duplicate_source.inputs[addon.pbr_maps.SCALE].default_value = 1.5
    assert source.inputs[addon.pbr_maps.SCALE].default_value == 3
    assert bpy.ops.texture_studio.set_pbr_projection(projection='GENERATED') == {'FINISHED'}
    assert source.node_tree[addon.pbr_maps.PROJECTION] == 'BOX'

    copied = _settings(addon)
    assert bpy.ops.texture_studio.save_preset(title="Customized PBR") == {'FINISHED'}
    key = next(key for key, name, _ in addon.library._entries(include_factory=False) if name == "Customized PBR")
    assert bpy.ops.texture_studio.apply_preset(preset=key) == {'FINISHED'}
    assert _settings(addon) == copied
    save = root / "customized.blend"
    assert bpy.ops.wm.save_as_mainfile(filepath=str(save)) == {'FINISHED'}
    archive.unlink()
    assert bpy.ops.wm.open_mainfile(filepath=str(save)) == {'FINISHED'}
    assert _settings(addon) == copied
    _check_projection(addon, 'GENERATED')
    _, _, _, source = material_state(addon)
    assert all(image.packed_file for image in _images(source))
    print("PBR_MAP_CONTROLS_PROJECTION_COPY_PRESET_REOPEN_OK", flush=True)


def graphical(package, screenshots, older, texture_zip):
    start = install(older or package)
    if texture_zip is None:
        _, texture_zip, _ = fixture(Path(os.environ["TMP"]))
    assert bpy.ops.texture_studio.import_pbr(filepath=str(texture_zip)) == {'FINISHED'}
    assert bpy.ops.texture_studio.open_workspace() == {'FINISHED'}
    for _ in range(12):
        yield
    window = bpy.context.window
    configure_view(window)
    for _ in range(14):
        yield
    capture(window, screenshots / "01-before-controls.png")
    addon = install(package) if older else start
    for panel in (addon.ui.TEXTURE_STUDIO_PT_workspace_layers, addon.ui.TEXTURE_STUDIO_PT_layers):
        bpy.utils.unregister_class(panel)
        panel.bl_options = {'DEFAULT_CLOSED'}
        bpy.utils.register_class(panel)
    for _ in range(8):
        yield
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    region = next(item for item in inspector.regions if item.type == 'WINDOW')
    if older:
        assert not _settings(addon)[1]
        capture(window, screenshots / "02-enable-previous-import.png")
        with bpy.context.temp_override(area=inspector, region=region):
            assert bpy.ops.texture_studio.enable_pbr_controls() == {'FINISHED'}
    assert _settings(addon)[0] == 'UV'
    for _ in range(12):
        yield
    capture(window, screenshots / "03-uv-default.png")
    with bpy.context.temp_override(area=inspector, region=region):
        assert bpy.ops.texture_studio.set_pbr_projection(projection='BOX') == {'FINISHED'}
        _, _, _, source = material_state(addon)
        source.inputs[addon.pbr_maps.SCALE].default_value = 2.8
        source.inputs[addon.pbr_maps.strength_name("Roughness")].default_value = .5
        source.inputs[addon.pbr_maps.strength_name("Normal")].default_value = .4
    updated = _settings(addon)
    for _ in range(12):
        yield
    capture(window, screenshots / "04-workspace-mapping-strength.png")

    window.workspace = bpy.data.workspaces["Layout"]
    for _ in range(10):
        yield
    view = configure_view(window)
    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(item for item in view.regions if item.type == 'UI')
    sidebar.active_panel_category = "Maggioni Texture Studio"
    assert _settings(addon) == updated
    with bpy.context.temp_override(area=view, region=sidebar):
        assert bpy.ops.texture_studio.set_pbr_projection(projection='UV') == {'FINISHED'}
        source.inputs[addon.pbr_maps.strength_name("Height")].default_value = 1.4
    updated = _settings(addon)
    for _ in range(12):
        yield
    capture(window, screenshots / "05-sidebar-mapping-strength.png")
    window.workspace = bpy.data.workspaces["Maggioni Texture Studio"]
    for _ in range(10):
        yield
    assert _settings(addon) == updated
    inspector = next(area for area in window.screen.areas if area.type == 'PROPERTIES')
    region = next(item for item in inspector.regions if item.type == 'WINDOW')
    view = configure_view(window)
    view.spaces.active.show_region_ui = True
    yield
    sidebar = next(item for item in view.regions if item.type == 'UI')
    sidebar.active_panel_category = "Maggioni Texture Studio"
    panels = (addon.ui.TEXTURE_STUDIO_PT_workspace_procedural, addon.ui.TEXTURE_STUDIO_PT_procedural)
    observed = {}

    def observer(panel):
        def draw(_self, _context):
            observed[panel] = _settings(addon)
        return draw

    hooks = {panel: observer(panel) for panel in panels}
    for panel, draw in hooks.items():
        panel.append(draw)
    try:
        for area, region_override, mode in ((inspector, region, 'BOX'), (view, sidebar, 'UV')):
            observed.clear()
            with bpy.context.temp_override(area=area, region=region_override):
                assert bpy.ops.texture_studio.set_pbr_projection(projection=mode) == {'FINISHED'}
            expected = _settings(addon)
            for _ in range(16):
                inspector.tag_redraw()
                view.tag_redraw()
                yield
                if all(observed.get(panel) == expected for panel in panels):
                    break
            assert all(observed.get(panel) == expected for panel in panels), observed
    finally:
        for panel, draw in hooks.items():
            panel.remove(draw)
    print("PBR_MAP_CONTROLS_WORKSPACE_SIDEBAR_ROUNDTRIP_OK", flush=True)
    bpy.ops.wm.quit_blender()


if __name__ == "__main__":
    package, *arguments = map(Path, sys.argv[sys.argv.index("--") + 1:])
    if bpy.app.background:
        background(package, arguments[0] if arguments else None)
    else:
        screenshots, *rest = arguments
        screenshots.mkdir(parents=True, exist_ok=True)
        steps = graphical(package, screenshots, rest[0] if rest else None, rest[1] if len(rest) > 1 else None)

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
