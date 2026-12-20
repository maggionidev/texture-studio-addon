# SPDX-License-Identifier: GPL-3.0-or-later

from math import floor

import bpy
from bpy.app.handlers import persistent
from bpy_extras import view3d_utils
import numpy as np

from . import bucket, layers, masks, materials, painting, workspace


_history_editors = []


@persistent
def _before_history(_scene):
    _history_editors.clear()
    screen = bpy.context.screen
    obj = bpy.context.object
    material = obj.active_material if obj is not None else None
    if screen is None or not materials.is_managed(material):
        return
    editors = [(index, area.spaces.active.image) for index, area in enumerate(screen.areas)
               if area.type == 'IMAGE_EDITOR' and area.spaces.active.mode == 'VIEW']
    if not any(image and image.get(painting.PAINT_IMAGE) for _, image in editors):
        return
    _, stack, conflict = layers.inspect(material)
    if stack is None or conflict:
        return
    targets = {}
    for layer in layers.ordered(stack.node_tree):
        for slot in ('COLOR', *masks.SLOTS):
            if texture := layers.paint_target(layer, slot):
                targets[texture.image] = (layer[layers.LAYER_ID], slot)
    _history_editors.extend((screen.name, index, material.get(materials.ID_KEY), *targets[image])
                            for index, image in editors if image in targets)


@persistent
def _after_history(_scene):
    try:
        for screen_name, index, material_id, layer_id, slot in _history_editors:
            screen = bpy.data.screens.get(screen_name)
            if screen is None or index >= len(screen.areas) or screen.areas[index].type != 'IMAGE_EDITOR':
                continue
            material = next((item for item in bpy.data.materials if item.get(materials.ID_KEY) == material_id), None)
            if material is None:
                continue
            _, stack, conflict = layers.inspect(material)
            if stack is None or conflict:
                continue
            layer = next((node for node in layers.ordered(stack.node_tree) if node[layers.LAYER_ID] == layer_id), None)
            if texture := layers.paint_target(layer, slot):
                screen.areas[index].spaces.active.image = texture.image
    finally:
        _history_editors.clear()


_HISTORY_HANDLERS = (
    (bpy.app.handlers.undo_pre, _before_history), (bpy.app.handlers.undo_post, _after_history),
    (bpy.app.handlers.redo_pre, _before_history), (bpy.app.handlers.redo_post, _after_history),
)


def register_history():
    for handlers, callback in _HISTORY_HANDLERS:
        if callback not in handlers:
            handlers.append(callback)


def unregister_history():
    for handlers, callback in _HISTORY_HANDLERS:
        if callback in handlers:
            handlers.remove(callback)
    _history_editors.clear()


def active_fill(window):
    if window is None:
        return None
    return next((operator.properties for operator in window.modal_operators
                 if operator.bl_idname == "TEXTURE_STUDIO_OT_bucket_fill"
                 and operator.properties.picking), None)


class TEXTURE_STUDIO_OT_bucket_fill(bpy.types.Operator):
    bl_idname = "texture_studio.bucket_fill"
    bl_label = "Bucket Fill"
    bl_description = "Fill the active paint image by geometry, face selection, or a connected 2D region"
    bl_options = {'UNDO'}

    target: bpy.props.EnumProperty(
        items=(('COLOR', "Layer Image", ""), ('A', "Mask A", ""), ('B', "Mask B", "")),
        options={'HIDDEN', 'SKIP_SAVE'},
    )
    mode: bpy.props.EnumProperty(
        name="Region",
        description="Choose which faces or connected pixels a fill affects.", items=bucket.MODES,
    )
    action: bpy.props.EnumProperty(name="Action", description="Choose whether to replace the region with paint or clear it.", items=(
        ('ADD', "Add", "Replace the region with the fill color or mask value"),
        ('REMOVE', "Remove", "Clear the region to reveal what's underneath"),
    ))
    color: bpy.props.FloatVectorProperty(
        name="Color", description="Set the color used to fill the paint region.", subtype='COLOR', size=3, min=0, max=1, default=(1, 1, 1),
    )
    value: bpy.props.FloatProperty(
        name="Mask Value",
        description="Set the fill value from black (hidden) to white (visible).", min=0, max=1, default=1,
    )
    margin: bpy.props.IntProperty(
        name="Margin (px)",
        description="Extend the fill into unused pixels around the selected UV region.", min=0, max=16, default=2,
    )
    tolerance: bpy.props.IntProperty(
        name="Tolerance (%)",
        description="Set how different a neighboring pixel may be from the clicked pixel and still be filled.", min=0, max=100, default=10,
    )
    face_index: bpy.props.IntProperty(default=-1, options={'HIDDEN', 'SKIP_SAVE'})
    pixel: bpy.props.IntVectorProperty(size=2, default=(-1, -1), options={'HIDDEN', 'SKIP_SAVE'})

    picking: bpy.props.BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        obj = context.object
        return obj is not None and obj.type == 'MESH' and obj.mode == 'OBJECT' and obj.is_editable

    def invoke(self, context, _event):
        if active := active_fill(context.window):
            active.picking = False
            return {'CANCELLED'}
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, context):
        layout = self.layout
        layout.prop(self, "mode")
        layout.prop(self, "action", expand=True)
        if self.action == 'ADD':
            layout.prop(self, "color" if self.target == 'COLOR' else "value")
        if self.mode == 'FLOOD':
            layout.prop(self, "tolerance")
            layout.label(text="Click a pixel in the Image Editor.")
        elif self.mode != 'FULL':
            layout.prop(self, "margin")
        if self.mode in bucket.CLICK_MODES:
            layout.label(text="Click a face in the 3D Viewport.")
        elif self.mode == 'SELECTION':
            layout.label(text="Uses faces selected in Edit Mode.")

    def _target(self, obj):
        material = obj.active_material
        _, stack, conflict = layers.inspect(material)
        layer = layers.active(material, stack.node_tree) if stack is not None and not conflict else None
        texture = layers.paint_target(layer, self.target)
        if texture is None or texture.image.get(painting.PAINT_IMAGE) == painting.MASK_ERASER:
            raise ValueError(conflict or "Select a Paint Layer or Paint Mask.")
        if self.mode == 'FLOOD':
            return texture, None
        uv = obj.data.uv_layers.get(painting.uv_name(texture))
        if uv is None:
            raise ValueError("The paint target's UV map is missing.")
        if painting.channel(layer) == "Normal" and self.target == 'COLOR' and not uv.active_render:
            raise ValueError("Set the Normal Paint Layer's UV map as the render UV.")
        return texture, uv

    def _apply(self, context, seed=None):
        obj = context.object
        texture, uv = self._target(obj)
        image = texture.image
        size = tuple(image.size)
        pixels = None
        overlap = shared = 0
        if self.mode == 'FLOOD':
            pixels = bucket.image_pixels(image)
            covered = bucket.flood_region(pixels, seed, self.tolerance)
        elif self.mode == 'FULL':
            covered = np.ones((size[1], size[0]), dtype=np.bool_)
        else:
            eligible = {face.index for face in obj.data.polygons
                        if face.material_index == obj.active_material_index}
            visible = {index for index in eligible if not obj.data.polygons[index].hide}
            selected = bucket.faces_for(obj.data, uv, visible, self.mode, seed)
            if not selected:
                raise ValueError("Select faces of the active material in Edit Mode.")
            covered, overlap, shared = bucket.coverage(
                obj.data, uv, eligible, selected, size, self.margin,
            )
        if not covered.any():
            if shared:
                raise ValueError("Overlapping UVs. No exclusive target pixels could be filled.")
            raise ValueError("The selected faces cover no pixels in UV tile 0–1.")
        rgb = self.color if self.target == 'COLOR' else (self.value,) * 3
        pixels = bucket.color_pixels(image, covered, rgb, self.action == 'REMOVE', pixels=pixels)
        if pixels is None:
            self.report({'WARNING'} if overlap else {'INFO'},
                        "Overlapping UVs. No pixels changed." if overlap else "No pixels changed.")
            return {'CANCELLED'}
        # Object-mode undo records the material's image pointer and packed datablocks.
        checkpoint = image.is_dirty or not image.packed_file
        painting.pack(image)
        if checkpoint and not bpy.app.background and context.preferences.edit.use_global_undo:
            bpy.ops.ed.undo_push(message="Before Bucket Fill")
        replacement = image.copy()
        try:
            replacement.pixels.foreach_set(pixels)
            replacement.update()
            painting.pack(replacement)
        except Exception:
            bpy.data.images.remove(replacement)
            raise
        name = image.name
        texture.image = replacement
        for area in context.screen.areas if context.screen else ():
            if area.type == 'IMAGE_EDITOR' and area.spaces.active.image == image:
                area.spaces.active.image = replacement
        if image.users == 0:
            bpy.data.images.remove(image)
            replacement.name = name

        message = f"{'Cleared' if self.action == 'REMOVE' else 'Filled'} {int(covered.sum()):,} pixels."
        if overlap:
            message += f" Overlapping UVs. {shared:,} shared pixels protected."
        self.report({'WARNING'} if overlap else {'INFO'}, message)
        return {'FINISHED'}

    def _image_editor(self, context, image):
        areas = context.screen.areas
        area = next((area for area in areas
                     if area.type == 'IMAGE_EDITOR' and area.spaces.active.image == image), None)
        if area is not None:
            area.spaces.active.mode = 'VIEW'
            return area
        area = next((area for area in areas
                     if area.ui_type == 'IMAGE_EDITOR' and area.spaces.active.image is None), None)
        if area is None and workspace.is_texture_studio(context.workspace):
            area = next((area for area in areas if area.ui_type == 'ASSETS'), None)
        if area is None:
            raise ValueError("Open an Image Editor with the target image or use Paint in 2D first.")
        area.type = 'IMAGE_EDITOR'
        area.spaces.active.mode = 'VIEW'
        area.spaces.active.image = image
        region = next(region for region in area.regions if region.type == 'WINDOW')
        with context.temp_override(area=area, region=region):
            if bpy.ops.image.view_all.poll():
                bpy.ops.image.view_all(fit_view=True)
        return area

    def execute(self, context):
        try:
            if self.mode == 'FLOOD':
                if self.pixel[0] >= 0 or self.pixel[1] >= 0:
                    return self._apply(context, tuple(self.pixel))
            elif self.mode not in bucket.CLICK_MODES or self.face_index >= 0:
                return self._apply(context, self.face_index)
            texture, _ = self._target(context.object)
            if context.screen is None:
                raise ValueError("Open a Blender editor to pick the fill region.")
            if self.mode == 'FLOOD':
                self._area = self._image_editor(context, texture.image)
                self._area_type = 'IMAGE_EDITOR'
                instruction = "Left click a pixel"
            else:
                self._area = (context.area if context.area and context.area.type == 'VIEW_3D'
                              else next((area for area in context.screen.areas if area.type == 'VIEW_3D'), None))
                if self._area is None:
                    raise ValueError("Open a 3D Viewport to pick faces.")
                self._area_type = 'VIEW_3D'
                instruction = "Left click a face"
            self._region = next(region for region in self._area.regions if region.type == 'WINDOW')
            self._object = context.object
            self._image = texture.image
            self._workspace = context.workspace
            self.picking = True
            self._workspace.status_text_set(f"Bucket Fill · {instruction} · Esc to stop")
            for area in context.screen.areas:
                area.tag_redraw()
            context.window.cursor_modal_set('CROSSHAIR')
            context.window_manager.modal_handler_add(self)
            return {'RUNNING_MODAL'}
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}

    def cancel(self, context):
        context.window.cursor_modal_restore()
        self.picking = False
        self._workspace.status_text_set(None)
        if context.screen is not None:
            for area in context.screen.areas:
                area.tag_redraw()

    def modal(self, context, event):
        if not self.picking:
            self.cancel(context)
            return {'CANCELLED', 'PASS_THROUGH'}
        if event.type in {'ESC', 'RIGHTMOUSE'} and event.value == 'PRESS':
            self.cancel(context)
            return {'CANCELLED'}
        if (context.workspace != self._workspace or context.object != self._object
                or context.object is None or context.object.mode != 'OBJECT'
                or context.screen is None or self._area not in context.screen.areas[:]
                or self._area.type != self._area_type):
            self.cancel(context)
            return {'CANCELLED'}
        if event.type != 'LEFTMOUSE' or event.value != 'PRESS':
            return {'PASS_THROUGH'}
        x, y = event.mouse_x - self._region.x, event.mouse_y - self._region.y
        if not (0 <= x < self._region.width and 0 <= y < self._region.height):
            return {'PASS_THROUGH'}
        if any(region.type in {'UI', 'TOOLS'} and region.width > 1 and region.height > 1
               and region.x <= event.mouse_x < region.x + region.width
               and region.y <= event.mouse_y < region.y + region.height
               for region in self._area.regions):
            return {'PASS_THROUGH'}
        try:
            texture, _ = self._target(context.object)
            if texture.image != self._image:
                raise ValueError("The paint target changed. Start Bucket Fill again.")
            if self.mode == 'FLOOD' and self._area.spaces.active.image != self._image:
                raise ValueError("The editor image changed. Start Bucket Fill again.")
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            self.cancel(context)
            return {'CANCELLED'}

        try:
            seed = self._seed(context, x, y)
            if self._apply(context, seed) == {'FINISHED'}:
                self._image = texture.image
                # The picker stays modal, so commit undo for this click now.
                if context.preferences.edit.use_global_undo:
                    bpy.ops.ed.undo_push(message="Bucket Fill")
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
        return {'RUNNING_MODAL'}

    def _seed(self, context, x, y):
        if self.mode == 'FLOOD':
            u, v = self._region.view2d.region_to_view(x, y)
            width, height = self._image.size
            return floor(u * width), floor(v * height)

        view = self._area.spaces.active.region_3d
        origin = view3d_utils.region_2d_to_origin_3d(self._region, view, (x, y))
        direction = view3d_utils.region_2d_to_vector_3d(self._region, view, (x, y))
        hit, _, _, face, obj, _ = context.scene.ray_cast(context.evaluated_depsgraph_get(), origin, direction)
        if not hit or obj != context.object or face < 0:
            raise ValueError("Click a visible face of the active mesh with a valid original face.")
        return face
