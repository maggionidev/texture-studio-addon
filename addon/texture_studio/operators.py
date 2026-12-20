# SPDX-License-Identifier: GPL-3.0-or-later

from math import exp
from pathlib import Path
from sys import intern
from types import SimpleNamespace

import bpy
from bpy_extras import view3d_utils
from bpy_extras.io_utils import ExportHelper, ImportHelper
from mathutils import Euler, Quaternion, Vector

from . import bake_pbr, bake_proof, blends, bucket_tool, decals, filters, layers, library, masks, materials, merge, painting, path_tool, paths, pbr_files, pbr_import, pbr_maps, preset_drag, procedural, stack_cache, text, workspace


class TEXTURE_STUDIO_OT_create_material(bpy.types.Operator):
    bl_idname = "texture_studio.create_material"
    bl_label = "Create PBR Material"
    bl_description = "Create a Maggioni Texture Studio material in the active slot and keep its previous assignment"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.object
        return materials.can_edit(obj) and not materials.is_managed(obj.active_material)

    def execute(self, context):
        try:
            materials.create_material(context.object)
        except (ValueError, RuntimeError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_restore_material(bpy.types.Operator):
    bl_idname = "texture_studio.restore_material"
    bl_label = "Restore Previous Material"
    bl_description = "Restore the previous assignment of the active material slot"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.object
        return materials.can_edit(obj) and materials.restore_record(obj) is not None

    def execute(self, context):
        try:
            materials.restore_material(context.object)
        except (ValueError, RuntimeError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_edit_layers(bpy.types.Operator):
    bl_idname = "texture_studio.edit_layers"
    bl_label = "Edit Layers"
    bl_description = "Manage the selected layer or group in the stack."
    bl_options = {'REGISTER', 'UNDO'}

    ACTION_ITEMS = [
        ('ADD', "Add Fill Layer", "Create a Fill Layer"),
        ('ADD_GROUP', "Add Group", "Create a top-level layer group"),
        ('REMOVE', "Remove", "Remove the selected layer. For a pending merge, restore its originals."),
        ('DUPLICATE', "Duplicate", "Duplicate the selected layer or group and its contents"),
        ('UP', "Move Up", "Raise the selected layer in the stack"),
        ('DOWN', "Move Down", "Lower the selected layer in the stack"),
        ('REPARENT', "Move to Group", "Move the selected Fill Layer into a group or to the top level"),
    ]

    action: bpy.props.EnumProperty(items=ACTION_ITEMS)
    destination: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        obj = context.object
        return materials.can_edit(obj) and materials.is_managed(obj.active_material)

    @classmethod
    def description(cls, context, properties):
        return next(help_text for key, _, help_text in cls.ACTION_ITEMS if key == properties.action)

    def execute(self, context):
        try:
            layers.edit(context.object.active_material, self.action, self.destination)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


def _merge_context(context, anchor_id="", *, allow_paint=False):
    obj = context.object
    if not materials.can_edit(obj) and not (
            allow_paint and obj is not None and obj.type == 'MESH' and obj.mode == 'TEXTURE_PAINT'
            and obj.is_editable):
        return None, None
    _, stack, conflict = layers.inspect(obj.active_material)
    if conflict or stack is None:
        return None, None
    anchor = (next((node for node in layers.ordered(stack.node_tree) if node[layers.LAYER_ID] == anchor_id), None)
              if anchor_id else layers.active(obj.active_material, stack.node_tree))
    return stack, anchor


# Blender's dynamic enum keeps pointers to the returned strings.
_merge_enum_strings = set()


def _merge_choices(operator, context):
    stack, anchor = _merge_context(context, operator.anchor_id)
    candidates = set(merge.endpoints(stack, anchor))
    if not candidates:
        return []
    siblings = reversed(layers.siblings(stack.node_tree, anchor))
    items = [(intern(node[layers.LAYER_ID]), intern(f"{index} · {node.label}"), "")
             for index, node in enumerate(siblings, 1) if node in candidates]
    for identifier, label, _ in items:
        _merge_enum_strings.update((identifier, label))
    return items


class TEXTURE_STUDIO_OT_select_layer_row(bpy.types.Operator):
    bl_idname = "texture_studio.select_layer_row"
    bl_label = "Select Layer"
    bl_description = "Select this layer. Shift-click to select a consecutive range"
    bl_options = {'INTERNAL'}

    layer_id: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    extend: bpy.props.BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})

    def invoke(self, context, event):
        self.extend = event.shift and materials.can_edit(context.object)
        return self.execute(context)

    def execute(self, context):
        stack, node = _merge_context(context, self.layer_id, allow_paint=True)
        if stack is None or node is None:
            return {'CANCELLED'}
        try:
            merge.select_layer(context.object.active_material, stack, node, extend=self.extend)
        except ValueError as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        for area in context.screen.areas:
            area.tag_redraw()
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_rename_layer(bpy.types.Operator):
    bl_idname = "texture_studio.rename_layer"
    bl_label = "Rename Layer"
    bl_description = "Rename the clicked layer in the stack."
    bl_options = {'UNDO', 'INTERNAL'}
    bl_property = "label"

    layer_id: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    label: bpy.props.StringProperty(
        name="Name",
        description="Enter the name displayed for this item.", options={'SKIP_SAVE'},
    )

    def invoke(self, context, event):
        _, node = _merge_context(context, self.layer_id, allow_paint=True)
        if node is None:
            return {'CANCELLED'}
        self.label = node.label
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        _, node = _merge_context(context, self.layer_id, allow_paint=True)
        if node is None or not self.label.strip():
            return {'CANCELLED'}
        node.label = self.label.strip()
        return {'FINISHED'}


def can_import_layer_image(layer):
    return not (layers.is_group(layer) or layers.is_merged(layer) or layers.merge_locked(layer)
                or filters.kind(layer) or painting.image_node(layer) or decals.image_node(layer) or paths.is_path(layer))


class TEXTURE_STUDIO_OT_import_layer_image(bpy.types.Operator, ImportHelper):
    bl_idname = "texture_studio.import_layer_image"
    bl_label = "Import Image"
    bl_description = "Use a local image as Base Color on this Fill Layer"
    bl_options = {'UNDO'}

    layer_id: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    filter_glob: bpy.props.StringProperty(
        default=";".join(f"*{extension}" for extension in pbr_files.IMAGE_EXTENSIONS),
        options={'HIDDEN'},
    )

    @classmethod
    def poll(cls, context):
        return TEXTURE_STUDIO_OT_edit_layers.poll(context)

    def execute(self, context):
        stack, layer = _merge_context(context, self.layer_id)
        if layer is None or not can_import_layer_image(layer):
            self.report({'ERROR'}, "Select an editable Fill Layer.")
            return {'CANCELLED'}
        source = pbr_maps.attached(layer, layer[layers.LAYER_ID])
        channel = layer.inputs["Base Color"]
        if channel.is_linked and not pbr_maps.owns_input(source, channel):
            self.report({'ERROR'}, "Base Color already has a procedural or external source.")
            return {'CANCELLED'}
        material = context.object.active_material
        previous_enabled = layer.inputs["Use Base Color"].default_value
        before = library._datablocks()
        try:
            image = pbr_import.load_single_image(Path(bpy.path.abspath(self.filepath)))
            layers.set_channel_enabled(material, "Base Color", True, layer=layer)
            try:
                pbr_maps.set_base_color(layer, layer[layers.LAYER_ID], image)
            except Exception:
                layers.set_channel_enabled(material, "Base Color", previous_enabled, layer=layer)
                raise
        except (ValueError, OSError, RuntimeError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        finally:
            library._discard_unused(library._datablocks() - before)
        merge.select_layer(material, stack, layer)
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_merge_layers(bpy.types.Operator):
    bl_idname = "texture_studio.merge_layers"
    bl_label = "Merge Layers"
    bl_description = "Merge an adjacent range into one Fill Layer and keep the originals editable"
    bl_options = {'UNDO'}

    anchor_id: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    use_selection: bpy.props.BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})
    end: bpy.props.EnumProperty(
        name="Merge Through",
        description="Choose the last layer in the consecutive range to merge.", items=_merge_choices, options={'SKIP_SAVE'},
    )

    @classmethod
    def poll(cls, context):
        return bool(merge.endpoints(*_merge_context(context)))

    def invoke(self, context, event):
        _, anchor = _merge_context(context)
        self.anchor_id = anchor[layers.LAYER_ID]
        self.end = _merge_choices(self, context)[0][0]
        return context.window_manager.invoke_props_dialog(self, width=330)

    def draw(self, context):
        _, anchor = _merge_context(context, self.anchor_id)
        if anchor is not None:
            self.layout.label(text=f"From {anchor.label}")
        self.layout.prop(self, "end", text="Through")
        self.layout.label(text="The originals stay editable.", icon='INFO')

    def execute(self, context):
        try:
            material = context.object.active_material
            if self.use_selection:
                merge.merge_selection(material)
            else:
                merge.merge_range(material, self.end, self.anchor_id)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_apply_merge(bpy.types.Operator):
    bl_idname = "texture_studio.apply_merge"
    bl_label = "Apply Merge"
    bl_description = "Keep this Fill Layer and remove the original layers from the stack"
    bl_options = {'UNDO'}

    @classmethod
    def poll(cls, context):
        _, anchor = _merge_context(context)
        return layers.has_merge_originals(anchor)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=330)

    def draw(self, context):
        self.layout.label(text="The Fill Layer keeps the merged appearance.")
        self.layout.label(text="The original layers will be removed.")

    def execute(self, context):
        try:
            merge.apply_merge(context.object.active_material)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_restore_merged_layers(bpy.types.Operator):
    bl_idname = "texture_studio.restore_merged_layers"
    bl_label = "Restore Original Layers"
    bl_description = "Restore the original layers and remove the merged result"
    bl_options = {'UNDO'}

    @classmethod
    def poll(cls, context):
        _, anchor = _merge_context(context)
        return layers.has_merge_originals(anchor)

    def execute(self, context):
        try:
            merge.restore_originals(context.object.active_material)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_add_filter(bpy.types.Operator):
    bl_idname = "texture_studio.add_filter"
    bl_label = "Add Filter"
    bl_description = "Adjust a channel of the material below this layer"
    bl_options = {'UNDO'}

    kind: bpy.props.EnumProperty(
        name="Filter",
        description="Choose the adjustment applied to the material underneath.", items=filters.ITEMS,
    )
    channel: bpy.props.EnumProperty(
        name="Channel",
        description="Choose which material channel to edit.", items=[(name, name, "") for name in filters.CHANNELS],
    )

    @classmethod
    def poll(cls, context):
        return TEXTURE_STUDIO_OT_edit_layers.poll(context)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self, width=340)

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.prop(self, "kind")
        layout.prop(self, "channel")
        if not filters.supports(self.kind, self.channel):
            layout.label(text="Choose a color channel for this filter.", icon='INFO')

    def execute(self, context):
        try:
            layers.edit(context.object.active_material, 'ADD_FILTER', channel=self.channel, filter_kind=self.kind)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_copy_layer_to_material(bpy.types.Operator):
    bl_idname = "texture_studio.copy_layer_to_material"
    bl_label = "Copy to Material"
    bl_description = "Copy the selected layer or group into another Maggioni Texture Studio material"
    bl_options = {'REGISTER', 'UNDO'}

    target: bpy.props.StringProperty(
        name="Material",
        description="Choose the destination Maggioni Texture Studio material.", options={'SKIP_SAVE'},
    )

    @classmethod
    def poll(cls, context):
        return TEXTURE_STUDIO_OT_edit_layers.poll(context)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, context):
        self.layout.prop_search(self, "target", bpy.data, "materials")

    def execute(self, context):
        try:
            layers.copy_to_material(context.object.active_material, bpy.data.materials.get(self.target))
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


def _mask_context(context):
    material = context.object.active_material
    _, stack, conflict = layers.inspect(material)
    layer = layers.active(material, stack.node_tree) if stack is not None else None
    if conflict or layer is None or layers.is_merged(layer):
        raise ValueError(conflict or "Select an original layer or group for mask editing.")
    mask = masks.attached(layer, layer[layers.LAYER_ID])
    if mask is not None and not masks.owns_opacity(mask, layer.inputs["Opacity"]):
        raise ValueError("Mask wiring changed.")
    return material, stack, layer, mask


class TEXTURE_STUDIO_OT_edit_mask(bpy.types.Operator):
    bl_idname = "texture_studio.edit_mask"
    bl_label = "Edit Mask"
    bl_description = "Create, edit, preview, or remove the selected layer mask."
    bl_options = {'REGISTER', 'UNDO'}

    ACTION_ITEMS = [
        ('ADD', "Add Mask", "Add a noise mask to the selected layer or group"),
        ('REMOVE', "Remove Mask", "Remove the mask and restore the layer's opacity control"),
        ('APPLY', "Apply Mask", "Apply the combined mask to the layer coverage and keep the original"),
        ('RESTORE', "Restore Mask", "Restore the original mask for editing"),
        ('SOURCE', "Mask Source", "Change the mask source"),
        ('COMBINE', "Combine Masks", "Change how masks A and B are combined"),
        ('PREVIEW', "Preview Mask", "Show the selected mask in grayscale on this material"),
        (
            'FREEZE_EFFECT',
            "Fix Effect in UV",
            "Capture Edge Wear or Cavities from multiple Eevee views and combine them into a UV mask "
            "packed in this .blend file. The viewport and PBR bake use the same mask, so the effect "
            "stays in place as you orbit the object. Hidden areas are estimated from nearby surfaces. "
            "Choose Use Live Effect to restore the editable procedural mask",
        ),
        ('LIVE_EFFECT', "Use Live Effect", "Return to the editable procedural effect"),
        ('RETURN', "Return to Material", "Turn off the isolated mask preview"),
    ]

    action: bpy.props.EnumProperty(items=ACTION_ITEMS)
    slot: bpy.props.EnumProperty(items=[(slot, slot, "") for slot in masks.SLOTS])
    source: bpy.props.EnumProperty(items=masks.MASK_SOURCES)
    operation: bpy.props.EnumProperty(items=masks.COMBINATIONS)
    merged_mask: bpy.props.StringProperty(options={'SKIP_SAVE', 'HIDDEN'})

    @classmethod
    def description(cls, context, properties):
        if properties.action == 'SOURCE':
            return next(help_text for key, _, help_text in masks.MASK_SOURCES if key == properties.source)
        if properties.action == 'COMBINE':
            return next(help_text for key, _, help_text in masks.COMBINATIONS if key == properties.operation)
        return next(help_text for key, _, help_text in cls.ACTION_ITEMS if key == properties.action)

    @classmethod
    def poll(cls, context):
        obj = context.object
        return TEXTURE_STUDIO_OT_edit_layers.poll(context) or (
            obj is not None and obj.mode == 'TEXTURE_PAINT' and materials.is_managed(obj.active_material))

    def execute(self, context):
        if context.object.mode == 'TEXTURE_PAINT' and self.action not in {'PREVIEW', 'RETURN'}:
            self.report({'WARNING'}, "Exit Texture Paint to change mask sources.")
            return {'CANCELLED'}
        try:
            material = context.object.active_material
            if self.action == 'RETURN':
                masks.clear_preview(material)
            else:
                if self.merged_mask and self.action in {'FREEZE_EFFECT', 'LIVE_EFFECT'}:
                    _, stack, conflict = layers.inspect(material)
                    layer = layers.active(material, stack.node_tree) if stack is not None else None
                    if conflict or not layers.is_merged(layer) or layer.node_tree.users > 1:
                        raise ValueError(conflict or "Select an editable merged layer.")
                    mask = layer.node_tree.nodes.get(self.merged_mask)
                    if not mask or not mask.get(masks.OWNER):
                        raise ValueError("The merged layer mask changed.")
                else:
                    material, stack, layer, mask = _mask_context(context)
                if self.action == 'ADD':
                    masks.add(layer, layer[layers.LAYER_ID])
                elif mask is None:
                    raise ValueError("Add a mask to this layer first.")
                elif self.action == 'APPLY':
                    masks.apply(material, layer, mask)
                elif self.action == 'RESTORE':
                    masks.restore(material, layer, mask)
                elif self.action == 'REMOVE':
                    masks.require_unapplied(mask)
                    masks.remove(material, layer, mask)
                elif self.action == 'SOURCE':
                    masks.set_source(mask, self.slot, self.source)
                elif self.action == 'FREEZE_EFFECT':
                    masks.capture_effect(context, mask, self.slot)
                elif self.action == 'LIVE_EFFECT':
                    masks.restore_effect(mask, self.slot)
                elif self.action == 'COMBINE':
                    masks.require_unapplied(mask)
                    masks.combination_node(mask).operation = self.operation
                elif self.action == 'PREVIEW':
                    masks.show_preview(material, stack, mask)
                if self.action in {'REMOVE', 'SOURCE', 'APPLY', 'RESTORE'}:
                    editors = tuple(painting.paint_editors(context.screen))
                    if editors:
                        painting.selection_changed(material, context, stack, layers.paint_targets(layer), editors)
        except (ValueError, RuntimeError, OSError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_export_mask(bpy.types.Operator, ExportHelper):
    bl_idname = "texture_studio.export_mask"
    bl_label = "Export Mask as PNG"
    bl_description = "Bake the selected layer's combined mask to a grayscale PNG using the mesh UVs"

    filename_ext = ".png"
    filter_glob: bpy.props.StringProperty(default="*.png", options={'HIDDEN'})
    resolution: bpy.props.EnumProperty(name="Resolution", description="Set the width and height of the texture in pixels.", items=[
        (str(size), f"{size} × {size}", "") for size in (512, 1024, 2048, 4096, 8192)
    ], default='1024')
    png_depth: bpy.props.EnumProperty(name="Bit Depth", description="Set the precision used to store each channel of the exported image.", items=[
        ('8', "8-bit", ""), ('16', "16-bit", ""),
    ], default='16')

    @classmethod
    def poll(cls, context):
        return TEXTURE_STUDIO_OT_edit_layers.poll(context)

    def draw(self, context):
        column = self.layout.column(align=True)
        column.label(text="Resolution")
        column.prop(self, "resolution", text="")
        column = self.layout.column(align=True)
        column.label(text="Bit Depth")
        column.prop(self, "png_depth", text="")

    def execute(self, context):
        try:
            _, _, _, mask = _mask_context(context)
            if mask is None:
                raise ValueError("Select a layer with a mask.")
            if not self.filepath:
                raise ValueError("Choose a destination for the PNG.")
            path = Path(bpy.path.abspath(self.filepath)).absolute()
            settings = SimpleNamespace(
                source='STACK', prefix=path.stem, directory=str(path.parent),
                format='PNG', png_depth=self.png_depth, resolution=self.resolution,
                samples=1, margin=16,
            )
            destination = bake_pbr.bake(context, settings, mask_name=mask.name)
        except (ValueError, OSError, RuntimeError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        self.report({'INFO'}, f"Exported mask: {destination.name}")
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_mask_to_fill_layer(bpy.types.Operator):
    bl_idname = "texture_studio.mask_to_fill_layer"
    bl_label = "Mask to Fill Layer"
    bl_description = "Create a Fill Layer at the top of the stack with a copy of this mask"
    bl_options = {'UNDO'}

    @classmethod
    def poll(cls, context):
        return TEXTURE_STUDIO_OT_edit_layers.poll(context)

    def execute(self, context):
        before = library._datablocks()
        try:
            material, stack, layer, mask = _mask_context(context)
            if mask is None:
                raise ValueError("Select a layer with a mask.")
            fill = layers.edit(material, 'ADD', top=True)
            try:
                masks.clone(mask, fill, fill[layers.LAYER_ID], keep_applied=False)
                fill.label = f"{layer.label} · Mask"
                fill.inputs["Base Color"].default_value = (1, 1, 1, 1)
            except Exception:
                layers.edit(material, 'REMOVE')
                merge.select_layer(material, stack, layer)
                raise
        except (ValueError, OSError, RuntimeError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        finally:
            library._discard_unused(library._datablocks() - before)
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_load_mask_image(bpy.types.Operator, ImportHelper):
    bl_idname = "texture_studio.load_mask_image"
    bl_label = "Load Mask Image"
    bl_description = "Load and pack an image as non-color mask data"
    bl_options = {'REGISTER', 'UNDO'}

    filter_glob: bpy.props.StringProperty(
        default="*.png;*.jpg;*.jpeg;*.tga;*.tiff;*.tif;*.exr;*.bmp;*.webp",
        options={'HIDDEN'},
    )
    slot: bpy.props.EnumProperty(items=[(slot, slot, "") for slot in masks.SLOTS])

    @classmethod
    def poll(cls, context):
        return TEXTURE_STUDIO_OT_edit_layers.poll(context)

    def execute(self, context):
        try:
            _, _, _, mask = _mask_context(context)
            if mask is None:
                raise ValueError("Add a mask to this layer first.")
            masks.load_image(mask, self.slot, bpy.path.abspath(self.filepath))
        except (ValueError, RuntimeError, OSError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_set_layer_blend(bpy.types.Operator):
    bl_idname = "texture_studio.set_layer_blend"
    bl_label = "Blend Mode"
    bl_description = "Choose how one channel combines with the layers underneath"
    bl_options = {'REGISTER', 'UNDO'}

    channel: bpy.props.StringProperty(name="Channel", options={'HIDDEN', 'SKIP_SAVE'})
    layer_id: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    mode: bpy.props.EnumProperty(
        name="Mode", description="Choose how this channel combines with the layers below",
        items=lambda self, context: blends.choices(self.channel),
    )

    @classmethod
    def poll(cls, context):
        return TEXTURE_STUDIO_OT_edit_layers.poll(context)

    def invoke(self, context, event):
        try:
            node = layers.blend_layer(context.object.active_material, self.layer_id)
        except ValueError as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        self.mode = blends.mode(node.node_tree, self.channel)
        return context.window_manager.invoke_props_dialog(self)

    def draw(self, context):
        self.layout.label(text="Normal Map" if self.channel == "Normal" else self.channel)
        self.layout.prop(self, "mode", text="")

    def execute(self, context):
        try:
            layers.set_blend(context.object.active_material, self.channel, self.mode,
                             layer_id=self.layer_id)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_set_layer_channel(bpy.types.Operator):
    bl_idname = "texture_studio.set_layer_channel"
    bl_label = "Layer Channel"
    bl_description = "Enable or disable a channel on the active layer"
    bl_options = {'UNDO'}

    channel: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    enabled: bpy.props.BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        return TEXTURE_STUDIO_OT_edit_layers.poll(context)

    def execute(self, context):
        try:
            layers.set_channel_enabled(context.object.active_material, self.channel, self.enabled)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_optimize_preview(bpy.types.Operator):
    bl_idname = "texture_studio.optimize_preview"
    bl_label = "Optimize Preview"
    bl_description = "Update the selected material's layer and mask graphs for lighter viewport edits"
    bl_options = {'REGISTER', 'UNDO'}

    @classmethod
    def poll(cls, context):
        return TEXTURE_STUDIO_OT_edit_layers.poll(context)

    def execute(self, context):
        try:
            count = layers.optimize_preview(context.object.active_material)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        self.report({'INFO'}, f"Updated {count} shader graphs.")
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_edit_procedural(bpy.types.Operator):
    bl_idname = "texture_studio.edit_procedural"
    bl_label = "Procedural Texture"
    bl_description = "Edit the procedural texture that drives the selected layer."
    bl_options = {'UNDO'}

    ACTION_ITEMS = [
        ('PATTERN', "Pattern", "Replace the main procedural texture pattern."), ('PROJECTION', "Coordinates", "Choose the coordinates used to place the pattern on the mesh."),
        ('RELIEF', "Relief", "Use the procedural pattern as bump height, or turn its relief off."), ('REMOVE', "Remove", "Remove the procedural texture from the selected layer."),
        ('SECOND_PATTERN', "Second Pattern", "Add or replace the second procedural texture pattern."), ('COMBINE', "Combine Patterns", "Choose how the primary and secondary patterns combine."),
        ('REMOVE_SECOND', "Remove Second Pattern", "Remove the second pattern and use the primary pattern alone."),
    ]

    action: bpy.props.EnumProperty(items=ACTION_ITEMS, options={'HIDDEN', 'SKIP_SAVE'})
    pattern: bpy.props.EnumProperty(items=[
        (key, info[0], "") for key, info in procedural.PATTERNS.items()
    ], options={'SKIP_SAVE'})
    projection: bpy.props.EnumProperty(items=[
        (key, key, "") for key in procedural.PROJECTIONS
    ], options={'SKIP_SAVE'})
    combination: bpy.props.EnumProperty(items=procedural.COMBINATIONS, options={'SKIP_SAVE'})
    enabled: bpy.props.BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def description(cls, context, properties):
        if properties.action in {'PATTERN', 'SECOND_PATTERN'}:
            return procedural.PATTERN_DESCRIPTIONS[properties.pattern]
        if properties.action == 'COMBINE':
            return next(help_text for key, _, help_text in procedural.COMBINATIONS
                        if key == properties.combination)
        if properties.action == 'PROJECTION':
            return procedural.PROJECTION_DESCRIPTIONS[properties.projection]
        return next(help_text for key, _, help_text in cls.ACTION_ITEMS if key == properties.action)

    @classmethod
    def poll(cls, context):
        return TEXTURE_STUDIO_OT_edit_layers.poll(context)

    def execute(self, context):
        material = context.object.active_material
        _, stack, conflict = layers.inspect(material)
        layer = layers.active(material, stack.node_tree) if stack is not None else None
        if conflict or layer is None or layers.is_group(layer) or layers.is_merged(layer) or painting.image_node(layer) or decals.is_decal(layer) or paths.is_path(layer) or filters.kind(layer):
            self.report({'WARNING'}, conflict or "Select a Fill Layer.")
            return {'CANCELLED'}
        owner = layer[layers.LAYER_ID]
        source = procedural.attached(layer, owner)
        try:
            if error := procedural.inspect(source, layer):
                raise ValueError(error)
            if self.action == 'PATTERN':
                if source is None:
                    procedural.add(layer, owner, self.pattern)
                else:
                    procedural.set_pattern(source.node_tree, self.pattern)
            elif source is None:
                raise ValueError("Add a procedural pattern first.")
            elif self.action == 'SECOND_PATTERN':
                procedural.set_pattern(source.node_tree, self.pattern, second=True)
            elif self.action == 'COMBINE':
                procedural.set_combination(source.node_tree, self.combination)
            elif self.action == 'REMOVE_SECOND':
                procedural.remove_second_pattern(source.node_tree)
            elif self.action == 'PROJECTION':
                if self.projection == "UV" and not context.object.data.uv_layers.active:
                    raise ValueError("The active mesh needs a UV map.")
                procedural.set_projection(source.node_tree, self.projection)
            elif self.action == 'RELIEF':
                height = layer.inputs["Height"]
                if height.is_linked and not procedural.owns_input(source, height):
                    raise ValueError("Height has an external link.")
                active = layer.inputs["Use Height"]
                if self.enabled and not active.default_value:
                    layers.set_channel_enabled(material, "Height", True)
                    source[procedural.AUTO_HEIGHT] = True
                elif not self.enabled and source.get(procedural.AUTO_HEIGHT):
                    layers.set_channel_enabled(material, "Height", False)
                    del source[procedural.AUTO_HEIGHT]
                procedural.set_relief(source, layer, self.enabled)
            else:
                if source.get(procedural.AUTO_HEIGHT) and procedural.owns_input(source, layer.inputs["Height"]):
                    layers.set_channel_enabled(material, "Height", False)
                procedural.remove(source)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_add_paint_layer(bpy.types.Operator):
    bl_idname = "texture_studio.add_paint_layer"
    bl_label = "Add Paint Layer"
    bl_description = "Create an editable image layer for a material channel."
    bl_options = {'REGISTER', 'UNDO'}

    resolution: bpy.props.EnumProperty(
        name="Resolution",
        description="Set the width and height of the texture in pixels.", items=painting.RESOLUTIONS, default='1024',
    )
    channel: bpy.props.EnumProperty(
        name="Channel", description="Choose which material channel to edit.", items=[(name, name, description) for name, _, _, description in materials.CHANNELS],
        default="Base Color",
    )

    @classmethod
    def poll(cls, context):
        obj = context.object
        return (obj is not None and obj.type == 'MESH' and obj.is_editable
                and obj.mode in {'OBJECT', 'TEXTURE_PAINT'} and materials.is_managed(obj.active_material))

    def invoke(self, context, _event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        obj = context.object
        uv_maps = obj.data.uv_layers
        uv = (next((item for item in uv_maps if item.active_render), None)
              if self.channel == "Normal" else uv_maps.active)
        if uv is None:
            self.report({'WARNING'}, "The mesh needs a render UV map." if self.channel == "Normal"
                        else "The mesh needs a UV map.")
            return {'CANCELLED'}
        if obj.mode == 'TEXTURE_PAINT':
            bpy.ops.object.mode_set(mode='OBJECT')
        try:
            layers.edit(obj.active_material, 'ADD_PAINT', resolution=int(self.resolution),
                        uv_name=uv.name, channel=self.channel)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        if painting.can_paint_mesh(obj):
            if bpy.ops.texture_studio.paint_layer(action='PAINT') != {'FINISHED'}:
                self.report({'WARNING'}, "Layer created. Use Paint in 3D or Paint in 2D to select it.")
        else:
            self.report({'INFO'}, "Layer created. Use Paint in 2D for this mesh.")
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_add_paint_mask(bpy.types.Operator):
    bl_idname = "texture_studio.add_paint_mask"
    bl_label = "Add Paint Mask"
    bl_description = "Create a grayscale image mask that you can paint to reveal or hide the layer."
    bl_options = {'REGISTER', 'UNDO'}

    eraser: bpy.props.BoolProperty(default=False, options={'SKIP_SAVE', 'HIDDEN'})

    @classmethod
    def description(cls, context, properties):
        if properties.eraser:
            return "Enable a UV eraser on this mask while keeping its source editable."
        return cls.bl_description

    slot: bpy.props.EnumProperty(items=[(slot, slot, "") for slot in masks.SLOTS])
    resolution: bpy.props.EnumProperty(
        name="Resolution",
        description="Set the width and height of the texture in pixels.", items=painting.RESOLUTIONS, default='1024',
    )

    @classmethod
    def poll(cls, context):
        return TEXTURE_STUDIO_OT_edit_layers.poll(context)

    def invoke(self, context, _event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        obj = context.object
        uv = obj.data.uv_layers.active
        if uv is None:
            self.report({'WARNING'}, "The mesh needs a UV map.")
            return {'CANCELLED'}
        try:
            material, _, layer, mask = _mask_context(context)
            created = mask is None or masks.is_applied(mask)
            if self.eraser and (created or obj.mode != 'OBJECT'):
                raise ValueError("Select an active mask in Object Mode.")
            if created:
                mask = masks.add(layer, layer[layers.LAYER_ID], source='NONE')
            try:
                add_source = masks.add_eraser if self.eraser else masks.add_paint_source
                add_source(mask, self.slot, int(self.resolution), uv.name)
            except Exception:
                if created:
                    masks.remove(material, layer, mask)
                raise
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        if painting.can_paint_mesh(obj):
            result = bpy.ops.texture_studio.paint_layer(action='PAINT', target=self.slot)
            if result == {'FINISHED'}:
                bpy.ops.texture_studio.paint_layer(action='ERASE' if self.eraser else 'WHITE', target=self.slot)
        else:
            self.report({'INFO'}, "Mask created. Use Paint in 2D for this mesh.")
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_paint_layer(bpy.types.Operator):
    bl_idname = "texture_studio.paint_layer"
    bl_label = "Paint Layer"
    bl_description = "Paint or pack the texture image for this layer or mask."
    bl_options = {'UNDO'}

    ACTION_ITEMS = [
        ('PAINT', "Paint in 3D", "Paint directly on the surface of the active mesh."),
        ('IMAGE', "Paint in 2D", "Open the layer or mask image for painting in the Image Editor."),
        ('PACK', "Pack Image", "Store the edited texture inside the current Blender file."),
        ('EXIT', "Exit Texture Paint", "Leave Texture Paint and return to Object Mode."),
        ('BLACK', "Paint Black", "Paint the mask black to hide the layer in brushed areas."),
        ('WHITE', "Paint White", "Paint the mask white to reveal the layer in brushed areas."),
        ('FLAT_NORMAL', "Flat Normal", "Use neutral tangent-space normal RGB"),
        ('ERASE', "Eraser", "Hide the selected mask where you brush."),
    ]

    action: bpy.props.EnumProperty(items=ACTION_ITEMS, options={'SKIP_SAVE'})
    target: bpy.props.EnumProperty(items=[
        ('COLOR', "Base Color", ""), *[(slot, f"Mask {slot}", "") for slot in masks.SLOTS],
    ], options={'SKIP_SAVE'})

    @classmethod
    def description(cls, context, properties):
        return next(help_text for key, _, help_text in cls.ACTION_ITEMS if key == properties.action)

    def execute(self, context):
        obj = context.object
        if self.action == 'EXIT' and obj and obj.mode == 'TEXTURE_PAINT':
            return bpy.ops.object.mode_set(mode='OBJECT')
        if not TEXTURE_STUDIO_OT_add_paint_layer.poll(context):
            return {'CANCELLED'}
        material = obj.active_material
        _, stack, conflict = layers.inspect(material)
        layer = layers.active(material, stack.node_tree) if stack and not conflict else None
        label = layer.label if layer else ""
        texture = layers.paint_target(layer, self.target)
        if self.target != 'COLOR':
            label = f"{label} · Mask {self.target}"
        if texture is None:
            self.report({'WARNING'}, conflict or "Select a Paint Layer or an active Paint Mask.")
            return {'CANCELLED'}
        try:
            if self.action == 'ERASE':
                brush = context.tool_settings.image_paint.brush
                if texture.image.get(painting.PAINT_IMAGE) != painting.MASK_ERASER or brush is None:
                    raise ValueError("Open the mask eraser in Texture Paint and select a brush.")
                brush.blend = 'ERASE_ALPHA'
            elif self.action in {'BLACK', 'WHITE', 'FLAT_NORMAL'}:
                paint = context.tool_settings.image_paint
                brush = paint.brush
                if brush is None:
                    raise ValueError("Open the paint target and select a brush.")
                if self.action == 'FLAT_NORMAL':
                    if self.target != 'COLOR' or painting.channel(layer) != "Normal":
                        raise ValueError("Select a Normal Paint Layer.")
                    color = (0.5, 0.5, 1.0)
                else:
                    if self.target == 'COLOR':
                        raise ValueError("Select a Paint Mask.")
                    value = float(self.action == 'WHITE')
                    color = (value, value, value)
                brush.blend = 'MIX'
                settings = paint.unified_paint_settings if brush.use_unified_color else brush
                settings.color = color
            elif self.action == 'PACK':
                painting.pack(texture.image)
                self.report({'INFO'}, f"Image packed for {label}. Save the .blend to keep it.")
            elif self.action == 'IMAGE':
                screen = context.screen
                area = next((a for a in screen.areas if a.type == 'IMAGE_EDITOR'), None)
                if area is None:
                    area = next((a for a in screen.areas if a.ui_type == 'ASSETS'), context.area)
                if area is None:
                    raise ValueError("Open an Image Editor to paint in 2D.")
                if obj.mode == 'TEXTURE_PAINT' and not painting.select_target(context, material, stack, texture):
                    bpy.ops.object.mode_set(mode='OBJECT')
                area.type = 'IMAGE_EDITOR'
                area.spaces.active.image = texture.image
                area.spaces.active.mode = 'PAINT'
                self.report({'INFO'}, f"2D painting ready for {label}.")
            else:
                if not painting.can_paint_mesh(obj):
                    raise ValueError("For meshes with faces in multiple material slots, use Paint in 2D.")
                uv = obj.data.uv_layers.get(painting.uv_name(texture))
                if uv is None:
                    raise ValueError("The paint target's UV map is missing from this mesh.")
                if self.target == 'COLOR' and painting.channel(layer) == "Normal" and not uv.active_render:
                    raise ValueError("Set the Normal Paint Layer's UV map as the render UV.")
                entered = obj.mode == 'OBJECT'
                if entered and bpy.ops.object.mode_set(mode='TEXTURE_PAINT') != {'FINISHED'}:
                    raise ValueError("Could not enter Texture Paint.")
                if not painting.select_target(context, material, stack, texture):
                    if entered:
                        bpy.ops.object.mode_set(mode='OBJECT')
                    raise ValueError("The Paint Layer is unavailable in Texture Paint.")
                for editor in painting.paint_editors(context.screen):
                    editor.image = texture.image
                self.report({'INFO'}, f"3D painting ready for {label}.")
        except (RuntimeError, ValueError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}



class _ProjectionImageImport:
    filter_glob: bpy.props.StringProperty(
        default="*.png;*.tga;*.tif;*.tiff;*.jpg;*.jpeg;*.webp;*.exr", options={'HIDDEN'},
    )

    @classmethod
    def poll(cls, context):
        obj = context.object
        return materials.can_edit(obj) and materials.is_managed(obj.active_material)

    def execute(self, context):
        image = None
        try:
            image = bpy.data.images.load(self.filepath, check_existing=False)
            if image.source != 'FILE' or not all(image.size):
                raise ValueError("Choose a readable still image.")
            image.pack()
            obj = context.object
            layers.edit(obj.active_material, self.layer_action, image=image)
        except (RuntimeError, ValueError, OSError) as error:
            if image is not None and image.users == 0:
                bpy.data.images.remove(image)
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_add_decal(_ProjectionImageImport, bpy.types.Operator, ImportHelper):
    bl_idname = "texture_studio.add_decal"
    bl_label = "Add Decal"
    bl_description = "Import and pack an image as a projected Base Color layer"
    bl_options = {'REGISTER', 'UNDO'}

    layer_action = 'ADD_DECAL'


class TEXTURE_STUDIO_OT_add_textured_path(_ProjectionImageImport, bpy.types.Operator, ImportHelper):
    bl_idname = "texture_studio.add_textured_path"
    bl_label = "Add Textured Path"
    bl_description = "Import and pack an image for a surface stroke"
    bl_options = {'REGISTER', 'UNDO'}
    layer_action = 'ADD_PATH'


def _active_decal(context):
    obj = context.object
    if not materials.can_edit(obj) or not materials.is_managed(obj.active_material):
        return None
    _, stack, conflict = layers.inspect(obj.active_material)
    if stack is not None and not conflict:
        layer = layers.active(obj.active_material, stack.node_tree)
        if decals.is_decal(layer):
            return layer
    return None


def _text_settings(layer):
    texture = decals.image_node(layer)
    return text.settings(texture.image) if texture else None


def _apply_text(material, layer, body, alignment, tracking, line_spacing, font=None):
    image = text.make_image(body, alignment, tracking, line_spacing, font)
    try:
        if layer is None:
            return layers.edit(material, 'ADD_TEXT', image=image)
        layers.replace_text_image(layer, image)
        return layer
    except Exception:
        if image.users == 0:
            bpy.data.images.remove(image)
        raise


class TEXTURE_STUDIO_OT_edit_text(bpy.types.Operator):
    bl_idname = "texture_studio.edit_text"
    bl_label = "Edit Text"
    bl_description = "Create or update a projected text layer"
    bl_options = {'UNDO'}

    create: bpy.props.BoolProperty(default=False, options={'HIDDEN', 'SKIP_SAVE'})
    layer_id: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})
    body: bpy.props.StringProperty(
        name="Text",
        description="Enter the characters displayed by this text layer.", default="SN-001", maxlen=text.MAX_BODY,
    )
    alignment: bpy.props.EnumProperty(
        name="Alignment",
        description="Align text to the left edge, center, or right edge.", items=text.ALIGNMENTS, default='LEFT',
    )
    tracking: bpy.props.FloatProperty(
        name="Character Spacing",
        description="Control the distance between adjacent characters.", default=1, min=.1, max=4,
    )
    line_spacing: bpy.props.FloatProperty(
        name="Line Spacing",
        description="Control the distance between lines of text.", default=1, min=.1, max=4,
    )
    use_builtin: bpy.props.BoolProperty(
        name="Use Blender Font",
        description="Use the font built into Blender for this text layer.", default=False, options={'SKIP_SAVE'},
    )

    @classmethod
    def poll(cls, context):
        obj = context.object
        return materials.can_edit(obj) and materials.is_managed(obj.active_material)

    def invoke(self, context, event):
        if self.create:
            self.body, self.alignment, self.tracking, self.line_spacing = "SN-001", 'LEFT', 1, 1
        else:
            layer = _active_decal(context)
            data = _text_settings(layer)
            if data is None:
                return {'CANCELLED'}
            self.layer_id = layer[layers.LAYER_ID]
            self.body, self.alignment = data["body"], data["alignment"]
            self.tracking, self.line_spacing = data["tracking"], data["line_spacing"]
            self.use_builtin = False
        title = "Add Text Layer" if self.create else "Edit Text"
        return context.window_manager.invoke_props_dialog(self, width=390, title=title, confirm_text="Apply")

    def draw(self, context):
        layout = self.layout
        layout.use_property_split = True
        layout.use_property_decorate = False
        layout.prop(self, "body")
        layout.label(text=r"Use \n to start a new line.")
        layout.prop(self, "alignment", expand=True)
        layout.prop(self, "tracking")
        layout.prop(self, "line_spacing")
        data = _text_settings(_active_decal(context)) if not self.create else None
        if data and data.get("font") is not None:
            layout.prop(self, "use_builtin")

    def execute(self, context):
        material = context.object.active_material
        layer = None if self.create else _active_decal(context)
        data = _text_settings(layer)
        if not self.create and (data is None or (self.layer_id and self.layer_id != layer[layers.LAYER_ID])):
            self.report({'WARNING'}, "Select the text layer to edit.")
            return {'CANCELLED'}
        font = data.get("font") if data and not self.use_builtin else None
        try:
            _apply_text(material, layer, self.body, self.alignment, self.tracking, self.line_spacing, font)
        except (OSError, RuntimeError, ValueError) as error:
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_load_text_font(bpy.types.Operator, ImportHelper):
    bl_idname = "texture_studio.load_text_font"
    bl_label = "Load Font"
    bl_description = "Use a local TTF or OTF font and save it inside the blend file"
    bl_options = {'UNDO'}

    filter_glob: bpy.props.StringProperty(default="*.ttf;*.otf", options={'HIDDEN'})
    layer_id: bpy.props.StringProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        return _text_settings(_active_decal(context)) is not None

    def invoke(self, context, event):
        self.layer_id = _active_decal(context)[layers.LAYER_ID]
        return ImportHelper.invoke(self, context, event)

    def execute(self, context):
        layer = _active_decal(context)
        data = _text_settings(layer)
        if data is None or (self.layer_id and self.layer_id != layer[layers.LAYER_ID]):
            self.report({'WARNING'}, "Select the text layer to update.")
            return {'CANCELLED'}
        font = None
        try:
            font = text.embed_font(bpy.path.abspath(self.filepath))
            _apply_text(context.object.active_material, layer, data["body"], data["alignment"],
                        data["tracking"], data["line_spacing"], font)
        except (OSError, RuntimeError, ValueError) as error:
            if font is not None and font.users == 0:
                bpy.data.texts.remove(font)
            self.report({'ERROR'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_spin_decal(bpy.types.Operator):
    bl_idname = "texture_studio.spin_decal"
    bl_label = "Spin Decal"
    bl_description = "Rotate the image in its projection plane"
    bl_options = {'UNDO'}

    angle: bpy.props.FloatProperty(
        name="Angle",
        description="Rotate the decal in its projection plane.", subtype='ANGLE',
    )

    @classmethod
    def poll(cls, context):
        return _active_decal(context) is not None

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        layer = _active_decal(context)
        rotation = layer.inputs["Decal Rotation"]
        current = Euler(rotation.default_value, 'XYZ')
        spun = current.to_quaternion() @ Quaternion((0, 0, 1), self.angle)
        rotation.default_value = spun.to_euler('XYZ', current)
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_place_decal(bpy.types.Operator):
    bl_idname = "texture_studio.place_decal"
    bl_label = "Place on Surface"
    bl_description = "Click the mesh to position the decal and align its projection to the surface"
    bl_options = {'UNDO'}

    scale: bpy.props.BoolProperty(
        name="Scale", description="Scale the layer uniformly within its projection plane",
        options={'SKIP_SAVE'},
    )
    spin: bpy.props.BoolProperty(
        name="Spin in Plane", description="Rotate the layer within its projection plane",
        options={'SKIP_SAVE'},
    )
    preview: bpy.props.BoolProperty(
        name="Live Preview", description="Move the layer along the visible mesh under the cursor",
        options={'SKIP_SAVE'},
    )

    @classmethod
    def description(cls, context, properties):
        if properties.preview:
            return "Move the layer over the mesh with the mouse, click to confirm, or press Esc to cancel"
        return cls.bl_description

    @classmethod
    def poll(cls, context):
        return _active_decal(context) is not None and context.screen is not None and any(
            area.type == 'VIEW_3D' for area in context.screen.areas
        )

    def invoke(self, context, event):
        self._view = (context.area if context.area and context.area.type == 'VIEW_3D' else
                      max((area for area in context.screen.areas if area.type == 'VIEW_3D'),
                          key=lambda area: area.width * area.height))
        self._workspace = context.workspace
        self._object = context.object
        self._layer = _active_decal(context)
        self._original_rotation = Euler(self._layer.inputs["Decal Rotation"].default_value, 'XYZ')
        self._original_position = tuple(self._layer.inputs["Decal Position"].default_value)
        self._original_size = self._layer.inputs["Decal Size"].default_value
        self._preview_changed = False
        self._start_x = event.mouse_x
        if self.scale:
            instruction = "Scale Layer · Move the mouse horizontally · Click to confirm · Esc to cancel"
        elif self.spin:
            instruction = "Rotate Layer · Move the mouse horizontally · Click to confirm · Esc to cancel"
        elif self.preview:
            instruction = "Move Layer · Move over the mesh · Click to confirm · Esc to cancel"
        else:
            instruction = "Place Decal · Click the mesh · Esc to cancel"
        self._workspace.status_text_set(instruction)
        context.window.cursor_modal_set('CROSSHAIR')
        context.window_manager.modal_handler_add(self)
        return {'RUNNING_MODAL'}

    def _redraw(self, context):
        if context.screen is not None:
            for area in context.screen.areas:
                if area.type in {'VIEW_3D', 'PROPERTIES'}:
                    area.tag_redraw()

    def _finish(self, context):
        self._redraw(context)
        context.window.cursor_modal_restore()
        self._workspace.status_text_set(None)

    def cancel(self, context):
        if self._preview_changed:
            try:
                self._layer.inputs["Decal Rotation"].default_value = self._original_rotation
                self._layer.inputs["Decal Position"].default_value = self._original_position
                self._layer.inputs["Decal Size"].default_value = self._original_size
            except ReferenceError:
                pass  # The preview target was deleted.
        self._finish(context)

    def modal(self, context, event):
        if (context.workspace != self._workspace or context.object != self._object
                or _active_decal(context) != self._layer or context.screen is None
                or self._view not in context.screen.areas[:]
                or self._view.type != 'VIEW_3D'
                or (event.type in {'ESC', 'RIGHTMOUSE'} and event.value == 'PRESS')):
            self.cancel(context)
            return {'CANCELLED'}
        confirm = event.type == 'LEFTMOUSE' and event.value == 'PRESS'
        if not confirm and not ((self.preview or self.spin or self.scale) and event.type == 'MOUSEMOVE'):
            return {'PASS_THROUGH'}
        region = next((item for item in self._view.regions if item.type == 'WINDOW'), None)
        if region is None:
            return {'PASS_THROUGH'}
        x, y = event.mouse_x - region.x, event.mouse_y - region.y
        if not (0 <= x < region.width and 0 <= y < region.height):
            return {'PASS_THROUGH'}
        if any(item.type in {'UI', 'TOOLS'} and item.width > 1 and item.height > 1
               and item.x <= event.mouse_x < item.x + item.width
               and item.y <= event.mouse_y < item.y + item.height
               for item in self._view.regions):
            return {'PASS_THROUGH'}

        if self.scale or self.spin:
            delta = (event.mouse_x - self._start_x) * .01
            if self.scale:
                factor = exp(max(-10, min(delta, 10)))
                self._layer.inputs["Decal Size"].default_value = max(.001, self._original_size * factor)
            else:
                spun = self._original_rotation.to_quaternion() @ Quaternion((0, 0, 1), delta)
                self._layer.inputs["Decal Rotation"].default_value = spun.to_euler('XYZ', self._original_rotation)
            if confirm:
                self._finish(context)
                return {'FINISHED'}
            self._preview_changed = True
            self._redraw(context)
            return {'RUNNING_MODAL'}

        view = self._view.spaces.active.region_3d
        origin = view3d_utils.region_2d_to_origin_3d(region, view, (x, y))
        direction = view3d_utils.region_2d_to_vector_3d(region, view, (x, y))
        hit, point, normal, _, obj, matrix = context.scene.ray_cast(
            context.evaluated_depsgraph_get(), origin, direction,
        )
        if not hit or obj != self._object:
            if confirm:
                self.report({'WARNING'}, "Click a visible face of the active mesh.")
            return {'RUNNING_MODAL'}

        local_point = matrix.inverted_safe() @ point
        local_normal = (matrix.to_3x3().transposed() @ normal).normalized()
        if not local_normal.length_squared:
            if confirm:
                self.report({'WARNING'}, "The projection direction is undefined on this face.")
            return {'RUNNING_MODAL'}
        rotation = self._layer.inputs["Decal Rotation"]
        current = self._original_rotation.to_quaternion()
        forward = current @ Vector((0, 0, 1))
        aligned = forward.rotation_difference(local_normal) @ current
        rotation.default_value = aligned.to_euler('XYZ', self._original_rotation)
        self._layer.inputs["Decal Position"].default_value = local_point
        if confirm:
            self._finish(context)
            return {'FINISHED'}
        self._preview_changed = True
        self._redraw(context)
        return {'RUNNING_MODAL'}


class TEXTURE_STUDIO_OT_transform_projection(bpy.types.Operator):
    bl_idname = "texture_studio.transform_projection"
    bl_label = "Transform Projected Layer"
    bl_description = "Move, scale, or rotate the active text or decal layer in the 3D Viewport"

    action: bpy.props.EnumProperty(
        name="Action", description="Transformation to apply to the active layer",
        items=(('MOVE', "Move", "Move the layer over the mesh"),
               ('SCALE', "Scale", "Change the projection size uniformly"),
               ('ROTATE', "Rotate", "Rotate within the projection plane")),
        options={'SKIP_SAVE'},
    )

    @classmethod
    def poll(cls, context):
        if (context.mode != 'OBJECT' or context.area is None or context.area.type != 'VIEW_3D'
                or context.region is None or context.region.type != 'WINDOW'):
            return False
        return _active_decal(context) is not None

    def invoke(self, context, event):
        result = bpy.ops.texture_studio.place_decal(
            'INVOKE_DEFAULT', preview=self.action == 'MOVE', scale=self.action == 'SCALE',
            spin=self.action == 'ROTATE',
        )
        return {'FINISHED'} if 'RUNNING_MODAL' in result else {'CANCELLED'}


class TEXTURE_STUDIO_OT_fix_decal_projection(bpy.types.Operator):
    bl_idname = "texture_studio.fix_decal_projection"
    bl_label = "Fix Projection"
    bl_description = "Limit an existing decal to surfaces within 45 degrees of its projection axis"
    bl_options = {'UNDO'}

    @classmethod
    def poll(cls, context):
        return decals.legacy_facing_gate(_active_decal(context)) is not None

    def execute(self, context):
        layer = _active_decal(context)
        gate = decals.legacy_facing_gate(layer)
        if gate is None:
            return {'CANCELLED'}
        if layer.node_tree.users > 1:
            layers._rebind_fill(layer, layer.node_tree.copy())
            gate = decals.legacy_facing_gate(layer)
        gate.inputs[1].default_value = decals.MIN_FACING
        return {'FINISHED'}


def _active_imported_maps(context):
    material = context.object.active_material
    _, stack, conflict = layers.inspect(material)
    layer = layers.active(material, stack.node_tree) if stack is not None else None
    if conflict or layer is None or layers.merge_locked(layer):
        raise ValueError(conflict or "Select an editable imported layer.")
    source = pbr_maps.attached(layer, layer[layers.LAYER_ID])
    if source is None:
        raise ValueError("Select a layer with imported PBR maps.")
    return source, layer


class TEXTURE_STUDIO_OT_enable_pbr_controls(bpy.types.Operator):
    bl_idname = "texture_studio.enable_pbr_controls"
    bl_label = "Enable Map Controls"
    bl_description = "Add neutral scale and strength controls to the previously imported layer"
    bl_options = {'UNDO'}

    @classmethod
    def poll(cls, context):
        return materials.can_edit(context.object)

    def execute(self, context):
        try:
            pbr_maps.enable_controls(*_active_imported_maps(context))
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_set_pbr_projection(bpy.types.Operator):
    bl_idname = "texture_studio.set_pbr_projection"
    bl_label = "Map Projection"
    bl_description = "Choose how the imported PBR maps are projected onto the mesh."
    bl_options = {'UNDO'}

    projection: bpy.props.EnumProperty(items=pbr_maps.PROJECTIONS)

    @classmethod
    def poll(cls, context):
        return materials.can_edit(context.object)

    def execute(self, context):
        try:
            pbr_maps.set_projection(*_active_imported_maps(context), self.projection)
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


OPERATORS = (
    *library.OPERATORS,
    *pbr_import.CLASSES,
    TEXTURE_STUDIO_OT_enable_pbr_controls,
    TEXTURE_STUDIO_OT_set_pbr_projection,
    preset_drag.TEXTURE_STUDIO_OT_drag_preset,
    preset_drag.TEXTURE_STUDIO_OT_preset_press_listener,
    TEXTURE_STUDIO_OT_edit_text,
    TEXTURE_STUDIO_OT_load_text_font,
    TEXTURE_STUDIO_OT_fix_decal_projection,
    TEXTURE_STUDIO_OT_place_decal,
    TEXTURE_STUDIO_OT_transform_projection,
    TEXTURE_STUDIO_OT_spin_decal,
    TEXTURE_STUDIO_OT_add_decal,
    TEXTURE_STUDIO_OT_add_textured_path,
    path_tool.TEXTURE_STUDIO_OT_add_path,
    path_tool.TEXTURE_STUDIO_OT_edit_path,
    stack_cache.TEXTURE_STUDIO_OT_stack_cache_live,
    path_tool.TEXTURE_STUDIO_OT_cache_path,
    path_tool.TEXTURE_STUDIO_OT_cached_path_width,
    bucket_tool.TEXTURE_STUDIO_OT_bucket_fill,
    TEXTURE_STUDIO_OT_add_paint_layer,
    TEXTURE_STUDIO_OT_add_paint_mask,
    TEXTURE_STUDIO_OT_paint_layer,
    workspace.TEXTURE_STUDIO_OT_open_workspace,
    bake_pbr.TEXTURE_STUDIO_OT_bake_pbr,
    bake_pbr.TEXTURE_STUDIO_OT_preview_2d,
    TEXTURE_STUDIO_OT_export_mask,
    TEXTURE_STUDIO_OT_mask_to_fill_layer,
    TEXTURE_STUDIO_OT_import_layer_image,
    bake_proof.TEXTURE_STUDIO_OT_bake_proof,
    TEXTURE_STUDIO_OT_create_material,
    TEXTURE_STUDIO_OT_restore_material,
    TEXTURE_STUDIO_OT_edit_layers,
    TEXTURE_STUDIO_OT_select_layer_row,
    TEXTURE_STUDIO_OT_rename_layer,
    TEXTURE_STUDIO_OT_merge_layers,
    TEXTURE_STUDIO_OT_apply_merge,
    TEXTURE_STUDIO_OT_restore_merged_layers,
    TEXTURE_STUDIO_OT_add_filter,
    TEXTURE_STUDIO_OT_copy_layer_to_material,
    TEXTURE_STUDIO_OT_edit_mask,
    TEXTURE_STUDIO_OT_load_mask_image,
    TEXTURE_STUDIO_OT_set_layer_blend,
    TEXTURE_STUDIO_OT_set_layer_channel,
    TEXTURE_STUDIO_OT_optimize_preview,
    TEXTURE_STUDIO_OT_edit_procedural,
)
