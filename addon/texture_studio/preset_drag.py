# SPDX-License-Identifier: GPL-3.0-or-later

import bpy
from bpy.app.handlers import persistent
from bpy_extras import view3d_utils

from . import library, materials, workspace


_listeners = {}
_initialized_browsers = set()


def _contains(region, x, y):
    return region.x <= x < region.x + region.width and region.y <= y < region.y + region.height


def _destination(context, x, y):
    for area in context.screen.areas:
        if area.type != 'VIEW_3D':
            continue
        region = next((item for item in area.regions if item.type == 'WINDOW'), None)
        if region is None or not _contains(region, x, y):
            continue
        if any(item.type in {'TOOLS', 'UI', 'HUD', 'ASSET_SHELF', 'ASSET_SHELF_HEADER'}
               and item.width > 1 and item.height > 1 and _contains(item, x, y)
               for item in area.regions):
            return None
        with context.temp_override(area=area, region=region):
            region_view = bpy.context.region_data
            if region_view is None:
                return None
            point = (x - region.x, y - region.y)
            origin = view3d_utils.region_2d_to_origin_3d(region, region_view, point)
            ray = view3d_utils.region_2d_to_vector_3d(region, region_view, point)
            depsgraph = context.evaluated_depsgraph_get()
            hit, _, _, _, obj, _ = context.scene.ray_cast(depsgraph, origin, ray)
        if hit and materials.can_edit(obj) and obj.visible_get(view_layer=context.view_layer,
                                                                 viewport=area.spaces.active):
            return obj
        return None
    return None


class TEXTURE_STUDIO_OT_drag_preset(bpy.types.Operator):
    bl_idname = "texture_studio.drag_preset"
    bl_label = "Drag Preset as Fill Layer"
    bl_description = "Drag a local preset onto a mesh to add it as a layer."
    bl_options = {'UNDO', 'INTERNAL'}

    @classmethod
    def poll(cls, context):
        return (context.window is not None and workspace.is_texture_studio(context.workspace)
                and context.area is not None and context.area.ui_type == 'ASSETS'
                and context.region is not None and context.region.type == 'WINDOW')

    def invoke(self, context, event):
        params = context.space_data.params
        if params is None or not library._uses_preset_library(context, params.asset_library_reference):
            return {'PASS_THROUGH'}
        bpy.ops.file.select('INVOKE_DEFAULT', open=False, deselect_all=True)
        self._preset = library.selected_preset(context)
        entry = library._find(self._preset) if self._preset else None
        if entry is None:
            return {'PASS_THROUGH'}
        self._kind = entry[2]
        self._source_area = context.area.as_pointer()
        self._start = (event.mouse_x, event.mouse_y)
        self._dragging = False
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def cancel(self, context):
        if not self._dragging:
            return
        if context.window is not None:
            context.window.cursor_modal_restore()
        if context.screen is not None:
            for area in context.screen.areas:
                if area.as_pointer() == self._source_area:
                    area.header_text_set(None)
                    break

    def modal(self, context, event):
        if event.type in {'ESC', 'RIGHTMOUSE', 'WINDOW_DEACTIVATE'}:
            self.cancel(context)
            return {'CANCELLED'}
        if event.type == 'MOUSEMOVE' and not self._dragging:
            dx, dy = event.mouse_x - self._start[0], event.mouse_y - self._start[1]
            self._dragging = max(abs(dx), abs(dy)) >= context.preferences.inputs.drag_threshold_mouse
            if self._dragging:
                if context.area is not None:
                    message = ("Drop over a Maggioni Texture Studio mesh to add a Fill Layer · Esc cancels"
                               if self._kind == 'MATERIAL' else "Apply this preset from the Library panel")
                    context.area.header_text_set(message)
                context.window.cursor_modal_set('PAINT_BRUSH')
        if event.type != 'LEFTMOUSE' or event.value != 'RELEASE':
            return {'RUNNING_MODAL'}

        self.cancel(context)
        dx = event.mouse_x - self._start[0]
        dy = event.mouse_y - self._start[1]
        if not self._dragging and max(abs(dx), abs(dy)) < context.preferences.inputs.drag_threshold_mouse:
            return {'CANCELLED'}
        if self._kind != 'MATERIAL':
            self.report({'INFO'}, "Apply this preset from the Library panel.")
            return {'CANCELLED'}
        obj = _destination(context, event.mouse_x, event.mouse_y)
        if obj is None:
            return {'CANCELLED'}
        try:
            library._apply_to_object(obj, self._preset)
        except (ValueError, RuntimeError, OSError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        for area in context.screen.areas:
            area.tag_redraw()
        self.report({'INFO'}, f"Added a Fill Layer to {obj.name}")
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_preset_press_listener(bpy.types.Operator):
    bl_idname = "texture_studio.preset_press_listener"
    bl_label = "Listen for Maggioni Texture Studio Preset Press"
    bl_description = "Enable drag-and-drop from the Maggioni Texture Studio Asset Browser."
    bl_options = {'INTERNAL'}

    def execute(self, context):
        self._window = context.window.as_pointer()
        if self._window in _listeners:
            return {'CANCELLED'}
        self._token = object()
        _listeners[self._window] = self._token
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def modal(self, context, event):
        if _listeners.get(self._window) is not self._token:
            return {'CANCELLED'}
        if (event.type != 'LEFTMOUSE' or event.value not in {'PRESS', 'DOUBLE_CLICK'}
                or event.shift or event.ctrl or event.alt or event.oskey
                or not workspace.is_texture_studio(context.workspace)):
            return {'PASS_THROUGH'}
        x, y = event.mouse_x, event.mouse_y
        for area in library._browser_areas(context):
            region = next((item for item in area.regions if item.type == 'WINDOW'), None)
            if region is None or not _contains(region, x, y):
                continue
            with context.temp_override(area=area, region=region):
                result = bpy.ops.texture_studio.drag_preset('INVOKE_DEFAULT')
            if 'RUNNING_MODAL' in result:
                return {'RUNNING_MODAL'}
        return {'PASS_THROUGH'}


def _ensure_listeners():
    windows = {window.as_pointer(): window for wm in bpy.data.window_managers for window in wm.windows}
    for pointer in _listeners.keys() - windows.keys():
        del _listeners[pointer]
    for pointer, window in windows.items():
        if not workspace.is_texture_studio(window.workspace):
            continue
        with bpy.context.temp_override(window=window, area=None, region=None):
            if pointer not in _listeners:
                bpy.ops.texture_studio.preset_press_listener()
            browsers = library._browser_areas(bpy.context)
            if browsers:
                browser = min(browsers, key=lambda area: area.y)
                browser_id = browser.as_pointer()
                if browser_id not in _initialized_browsers:
                    _initialized_browsers.add(browser_id)
                    reference = browser.spaces.active.params.asset_library_reference
                    if reference == 'LOCAL' or library._uses_preset_library(bpy.context, reference):
                        library._open_library(bpy.context)
    return .2


@persistent
def _clear_listeners(_dummy):
    _listeners.clear()


@persistent
def _clear_browsers(_dummy):
    _initialized_browsers.clear()


def register_listener():
    if bpy.app.background:
        return
    for handlers in (bpy.app.handlers.load_pre, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        if _clear_listeners not in handlers:
            handlers.append(_clear_listeners)
    if _clear_browsers not in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.append(_clear_browsers)
    if not bpy.app.timers.is_registered(_ensure_listeners):
        bpy.app.timers.register(_ensure_listeners, first_interval=0, persistent=True)


def unregister_listener():
    if bpy.app.timers.is_registered(_ensure_listeners):
        bpy.app.timers.unregister(_ensure_listeners)
    for handlers in (bpy.app.handlers.load_pre, bpy.app.handlers.undo_post, bpy.app.handlers.redo_post):
        if _clear_listeners in handlers:
            handlers.remove(_clear_listeners)
    if _clear_browsers in bpy.app.handlers.load_pre:
        bpy.app.handlers.load_pre.remove(_clear_browsers)
    _clear_listeners(None)
    _clear_browsers(None)
