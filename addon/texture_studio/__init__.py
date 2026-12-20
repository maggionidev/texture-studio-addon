# SPDX-License-Identifier: GPL-3.0-or-later

from importlib import reload

import bpy

from . import bucket_tool, layers, library, operators, painting, path_cache, path_tool, preset_drag, stack_cache, ui, workspace


_projection_keymap_items = []


def _register_projection_shortcuts():
    keyconfig = bpy.context.window_manager.keyconfigs.addon
    if keyconfig is None or _projection_keymap_items:
        return
    keymap = keyconfig.keymaps.new(name='Object Mode')
    for key, action in (('G', 'MOVE'), ('S', 'SCALE'), ('R', 'ROTATE')):
        item = keymap.keymap_items.new("texture_studio.transform_projection", key, 'PRESS', head=True)
        _projection_keymap_items.append((keymap, item))
        item.properties.action = action


def _unregister_projection_shortcuts():
    while _projection_keymap_items:
        keymap, item = _projection_keymap_items.pop()
        keymap.keymap_items.remove(item)


def _active_layer_changed(material, context):
    obj = getattr(context, "object", None)
    if obj is None or obj.active_material != material:
        return
    stack_cache.selection_changed(material)
    editors = tuple(painting.paint_editors(context.screen))
    if obj.mode == 'TEXTURE_PAINT' or editors:
        _, stack, conflict = layers.inspect(material)
        layer = layers.active(material, stack.node_tree) if stack is not None and not conflict else None
        painting.selection_changed(material, context, stack, layers.paint_targets(layer), editors)


def register():
    registered = []
    icons_loaded = ui.load_section_icons()
    try:
        for cls in operators.OPERATORS + ui.CLASSES:
            if not cls.is_registered:
                bpy.utils.register_class(cls)
                registered.append(cls)
        if not hasattr(bpy.types.Material, layers.ACTIVE_INDEX):
            setattr(bpy.types.Material, layers.ACTIVE_INDEX,
                    bpy.props.IntProperty(min=0, get_transform=layers.active_index,
                                          set_transform=layers.set_active_index, update=_active_layer_changed))
        if painting.pack_on_save not in bpy.app.handlers.save_pre:
            bpy.app.handlers.save_pre.append(painting.pack_on_save)
        bucket_tool.register_history()
        preset_drag.register_listener()
        menu = bpy.types.ASSETBROWSER_MT_context_menu
        menu.remove(library.draw_preset_context_menu)
        menu.append(library.draw_preset_context_menu)
        menu = getattr(bpy.types, "UI_MT_button_context_menu", None)
        if menu is not None:
            menu.remove(ui.draw_layer_context_menu)
            menu.append(ui.draw_layer_context_menu)
        bpy.types.VIEW3D_HT_header.remove(ui.draw_workspace_header)
        bpy.types.VIEW3D_HT_header.append(ui.draw_workspace_header)
        bpy.types.IMAGE_HT_header.remove(ui.draw_workspace_image_header)
        bpy.types.IMAGE_HT_header.prepend(ui.draw_workspace_image_header)
        if not bpy.app.timers.is_registered(workspace.rename_default_workspaces):
            bpy.app.timers.register(workspace.rename_default_workspaces, first_interval=0)
        if workspace.rename_default_workspaces not in bpy.app.handlers.load_post:
            bpy.app.handlers.load_post.append(workspace.rename_default_workspaces)
        _register_projection_shortcuts()
        path_cache.register()
        stack_cache.register()
    except Exception:
        stack_cache.unregister()
        path_cache.unregister()
        _unregister_projection_shortcuts()
        for cls in reversed(registered):
            bpy.utils.unregister_class(cls)
        if icons_loaded:
            ui.remove_section_icons()
        raise


def unregister():
    stack_cache.unregister()
    path_cache.unregister()
    path_tool.clear_draw_handlers()
    _unregister_projection_shortcuts()
    if workspace.rename_default_workspaces in bpy.app.handlers.load_post:
        bpy.app.handlers.load_post.remove(workspace.rename_default_workspaces)
    bpy.types.IMAGE_HT_header.remove(ui.draw_workspace_image_header)
    bpy.types.VIEW3D_HT_header.remove(ui.draw_workspace_header)
    bpy.types.ASSETBROWSER_MT_context_menu.remove(library.draw_preset_context_menu)
    if bpy.app.timers.is_registered(library._refresh_preset_browsers):
        bpy.app.timers.unregister(library._refresh_preset_browsers)
    menu = getattr(bpy.types, "UI_MT_button_context_menu", None)
    if menu is not None:
        menu.remove(ui.draw_layer_context_menu)
    preset_drag.unregister_listener()
    bucket_tool.unregister_history()
    if painting.pack_on_save in bpy.app.handlers.save_pre:
        bpy.app.handlers.save_pre.remove(painting.pack_on_save)
    for cls in reversed(operators.OPERATORS + ui.CLASSES):
        if cls.is_registered:
            bpy.utils.unregister_class(cls)
    ui.remove_section_icons()
    if hasattr(bpy.types.Material, layers.ACTIVE_INDEX):
        delattr(bpy.types.Material, layers.ACTIVE_INDEX)


def reload_ui():
    """Reload the UI module while preserving the add-on's activation state."""
    was_registered = any(panel.is_registered for panel in ui.PANELS)
    unregister()
    reload(ui)
    if was_registered:
        register()
