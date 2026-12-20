# SPDX-License-Identifier: GPL-3.0-or-later

from pathlib import Path

import bpy
import bpy.utils.previews

from . import bake_pbr, bake_proof, blends, bucket_tool, decals, filters, layers, masks, materials, merge, operators, painting, pbr_maps, path_cache, paths, procedural, stack_cache, text, workspace


_section_icons = None
_SECTION_NAMES = ("workspace", "layers", "procedural", "bake", "library")


def load_section_icons():
    global _section_icons
    if _section_icons is not None:
        return False
    previews = bpy.utils.previews.new()
    folder = Path(__file__).parent / "assets" / "section_icons"
    try:
        for name in _SECTION_NAMES:
            previews.load(name, str(folder / f"{name}.png"), 'IMAGE')
    except Exception:
        bpy.utils.previews.remove(previews)
        raise
    _section_icons = previews
    return True


def remove_section_icons():
    global _section_icons
    if _section_icons is not None:
        bpy.utils.previews.remove(_section_icons)
        _section_icons = None


def _section_icon(name):
    return _section_icons[name].icon_id if _section_icons is not None else 0


class TextureStudioSection:
    bl_space_type = 'VIEW_3D'
    bl_region_type = 'UI'
    bl_category = "Maggioni Texture Studio"

    def draw_header(self, context):
        self.layout.label(icon_value=_section_icon(self.section_name))


class TEXTURE_STUDIO_UL_fill_layers(bpy.types.UIList):
    def filter_items(self, context, data, propname):
        nodes = getattr(data, propname)
        flags = [self.bitflag_filter_item if layers.is_layer(node) else 0 for node in nodes]
        indices = sorted(range(len(nodes)), key=lambda i: -nodes[i].get(layers.LAYER_ORDER, -1))
        positions = [0] * len(nodes)
        for position, index in enumerate(indices):
            positions[index] = position
        return flags, positions

    def draw_item(self, context, layout, data, item, icon, active_data, active_propname, index):
        if not layers.is_layer(item):
            return
        row = layout.row(align=True)
        row.context_pointer_set("texture_studio_layer_row", item)
        if layers.parent_id(item) or item.get(layers.MERGED_INTO):
            row.label(text="", icon='BLANK1')
        socket = item.inputs["Visible"]
        if item.get(layers.MERGED_INTO):
            row.label(text="", icon='HIDE_ON')
        else:
            row.prop(socket, "default_value", text="", emboss=False,
                     icon='HIDE_OFF' if socket.default_value else 'HIDE_ON')
        icon = 'NONE'
        texture = decals.image_node(item)
        if layers.is_merged(item):
            icon = 'NODETREE'
        elif layers.is_group(item):
            icon = 'FILE_FOLDER'
        elif texture and text.settings(texture.image):
            icon = 'FONT_DATA'
        elif paths.is_path(item):
            icon = 'CURVE_DATA'
        elif filters.kind(item):
            icon = 'FILTER'
        elif texture or painting.image_node(item):
            icon = 'IMAGE_DATA'
        selected = (index == getattr(active_data, active_propname)
                    or item[layers.LAYER_ID] in merge.selection(active_data))
        row.operator_context = 'INVOKE_DEFAULT'
        row.operator("texture_studio.select_layer_row", text=item.label, icon=icon,
                     emboss=selected, depress=selected).layer_id = item[layers.LAYER_ID]


def draw_layer_context_menu(self, context):
    node = getattr(context, "texture_studio_layer_row", None)
    obj = context.object
    if node is None or not layers.is_layer(node) or obj is None or obj.type != 'MESH':
        return
    material = obj.active_material
    if not materials.is_managed(material):
        return
    selected = merge.selection(material)
    self.layout.separator()
    if len(selected) >= 2 and materials.can_edit(obj):
        row = self.layout.row()
        row.operator_context = 'EXEC_DEFAULT'
        row.operator("texture_studio.merge_layers", icon='NODETREE').use_selection = True
    elif bpy.ops.texture_studio.merge_layers.poll() and not layers.merge_locked(node):
        row = self.layout.row()
        row.operator_context = 'INVOKE_DEFAULT'
        row.operator("texture_studio.merge_layers", icon='NODETREE')
    row = self.layout.row()
    row.operator_context = 'INVOKE_DEFAULT'
    row.operator("texture_studio.rename_layer").layer_id = node[layers.LAYER_ID]
    if materials.can_edit(obj) and operators.can_import_layer_image(node):
        row = self.layout.row()
        row.operator_context = 'INVOKE_DEFAULT'
        row.operator("texture_studio.import_layer_image", icon='IMAGE_DATA').layer_id = node[layers.LAYER_ID]

    row = self.layout.row()
    row.enabled = materials.can_edit(obj)
    row.menu("TEXTURE_STUDIO_MT_layer_blend_modes", icon='NODETREE')


class TEXTURE_STUDIO_MT_layer_blend_modes(bpy.types.Menu):
    bl_label = "Blend Modes"
    bl_description = "Choose how the clicked layer combines its channels with the layers below"

    def draw(self, context):
        node = getattr(context, "texture_studio_layer_row", None)
        channels = layers.blend_channels(node)
        if not channels:
            self.layout.label(text="This layer has no editable blend modes", icon='INFO')
            return
        enabled = tuple(name for name in channels if node.inputs[f"Use {name}"].default_value)
        self.layout.operator_context = 'INVOKE_DEFAULT'
        for name in enabled or channels:
            _draw_blend_button(self.layout, node, name)


class TEXTURE_STUDIO_MT_move_to_group(bpy.types.Menu):
    bl_label = "Move to Group"
    bl_description = "Move the selected layer into a group or back to the top level."

    def draw(self, context):
        material = context.object.active_material
        _, stack, conflict = layers.inspect(material)
        if conflict or stack is None:
            return
        tree = stack.node_tree
        node = layers.active(material, tree)
        if node is None or layers.is_group(node):
            return
        parent = layers.parent_id(node)
        if parent:
            action = self.layout.operator("texture_studio.edit_layers", text="Top Level")
            action.action = 'REPARENT'
            action.destination = ""
        for group in reversed(layers.ordered(tree)):
            if layers.is_group(group) and group[layers.LAYER_ID] != parent:
                action = self.layout.operator("texture_studio.edit_layers", text=group.label, icon='FILE_FOLDER')
                action.action = 'REPARENT'
                action.destination = group[layers.LAYER_ID]


def _draw_base(layout, node):
    channels = layout.column(align=True)
    channels.use_property_split = True
    channels.use_property_decorate = False
    for label, _, maximum, _ in materials.CHANNELS:
        socket = node.inputs[label]
        if socket.is_linked:
            channels.label(text=f"{label} is linked", icon='LINKED')
        else:
            display = "Strength" if label == "Emission Strength" else label
            channels.prop(socket, "default_value", text=display, slider=maximum == 1.0)


class TEXTURE_STUDIO_MT_mask_combination(bpy.types.Menu):
    bl_label = "Combine Masks"
    bl_description = "Choose how masks A and B combine to control layer coverage."

    def draw(self, context):
        for operation, label, _ in masks.COMBINATIONS:
            action = self.layout.operator("texture_studio.edit_mask", text=label)
            action.action = 'COMBINE'
            action.operation = operation


class _MaskSourceMenu:
    bl_label = "Mask Source"

    def draw(self, context):
        mask = context.texture_studio_mask
        slot = self.slot
        for source, label, _ in masks.MASK_SOURCES:
            if source == 'PAINT' and masks.paint_node(mask, slot) is None:
                continue
            if source == 'WEAR':
                self.layout.separator()
            row = self.layout.row()
            row.enabled = source != 'IMAGE' or masks.source_nodes(mask, slot)[1].image is not None
            action = row.operator("texture_studio.edit_mask", text=label)
            action.action, action.slot, action.source = 'SOURCE', slot, source


class TEXTURE_STUDIO_MT_mask_source_a(_MaskSourceMenu, bpy.types.Menu):
    bl_description = "Choose the texture, image, or generated effect for mask A."
    slot = 'A'


class TEXTURE_STUDIO_MT_mask_source_b(_MaskSourceMenu, bpy.types.Menu):
    bl_description = "Choose the texture, image, or generated effect for mask B."
    slot = 'B'


def _draw_effect_capture(layout, context, mask, slot, effect, merged=False):
    fixed = masks.fixed_effect(effect)
    row = layout.row(align=True)
    row.enabled = context.object.mode == 'OBJECT' and not masks.is_applied(mask)
    if merged:
        label = next(name for kind, name, _ in masks.MASK_SOURCES if kind == effect.get(masks.EFFECT_KIND))
        row.label(text=f"{label} · {slot}")
    if fixed and not merged:
        row.label(text="Fixed UV mask", icon='IMAGE_DATA')
    action = row.operator(
        "texture_studio.edit_mask", text="Use Live Effect" if fixed else "Fix Effect in UV",
        icon='LOOP_BACK' if fixed else 'UV',
    )
    action.slot = slot
    action.action = 'LIVE_EFFECT' if fixed else 'FREEZE_EFFECT'
    if merged:
        action.merged_mask = mask.name


def _draw_masks(layout, context, material, node, mask, *, compact):
    header, body = layout.panel("texture_studio_masks", default_closed=compact)
    header.label(text="Masks")
    if body is None:
        return
    if mask is None:
        if node.inputs["Opacity"].is_linked:
            body.label(text="Opacity is linked.", icon='LINKED')
        else:
            row = body.row(align=True)
            row.operator("texture_studio.edit_mask", text="Add Mask", icon='MOD_MASK').action = 'ADD'
            row.operator("texture_studio.add_paint_mask", text="Add Paint Mask", icon='BRUSH_DATA').slot = 'A'
        return
    if not masks.owns_opacity(mask, node.inputs["Opacity"]):
        body.label(text="Mask wiring changed.", icon='ERROR')
        return
    try:
        members = masks.stack(mask)
    except ValueError as error:
        body.label(text=str(error), icon='ERROR')
        return
    applied_count = len(members) - (not masks.is_applied(mask))
    if applied_count:
        label = "Mask applied to layer coverage" if applied_count == 1 else f"{applied_count} applied masks"
        body.label(text=label, icon='CHECKMARK')
    if masks.is_applied(mask):
        row = body.row(align=True)
        if masks.preview_owner(material) != node[layers.LAYER_ID]:
            row.operator("texture_studio.edit_mask", text="Preview Mask", icon='HIDE_OFF').action = 'PREVIEW'
        restore = row.row(align=True)
        restore.enabled = context.object.mode == 'OBJECT'
        restore.operator("texture_studio.edit_mask", text="Restore Mask", icon='LOOP_BACK').action = 'RESTORE'
        body.operator("texture_studio.export_mask", icon='EXPORT')
        body.operator("texture_studio.mask_to_fill_layer", icon='ADD')
        row = body.row(align=True)
        row.enabled = context.object.mode == 'OBJECT'
        row.operator("texture_studio.edit_mask", text="Add Mask", icon='MOD_MASK').action = 'ADD'
        row.operator("texture_studio.add_paint_mask", text="Add Paint Mask", icon='BRUSH_DATA').slot = 'A'
        return
    for slot in masks.SLOTS:
        column = body.column(align=True)
        noise, image = masks.source_nodes(mask, slot)
        mode = masks.source_type(mask, slot)
        row = column.row(align=True)
        row.label(text=slot)
        painted = masks.paint_node(mask, slot)
        sources_row = row.row(align=True)
        sources_row.enabled = context.object.mode == 'OBJECT'
        sources_row.context_pointer_set("texture_studio_mask", mask)
        label = next((name for source, name, _ in masks.MASK_SOURCES if source == mode), mode)
        sources_row.menu(f"TEXTURE_STUDIO_MT_mask_source_{slot.lower()}", text=label)
        tools = column.row(align=True)
        tools.operator("texture_studio.load_mask_image", text="Load Image", icon='FILE_IMAGE').slot = slot
        if not painted:
            tools.operator("texture_studio.add_paint_mask", text="", icon='BRUSH_DATA').slot = slot
        eraser = masks.eraser_node(mask, slot)
        if mode not in {'NONE', 'PAINT'} and eraser is None:
            enable = tools.row(align=True)
            enable.enabled = context.object.mode == 'OBJECT'
            button = enable.operator("texture_studio.add_paint_mask", text="Enable Eraser")
            button.slot, button.eraser = slot, True
        if mode == 'NOISE':
            column.prop(noise.inputs["Scale"], "default_value", text="Scale")
        elif mode == 'IMAGE':
            column.label(text=image.image.name, icon='IMAGE_DATA')
        elif mode == 'PAINT' and painted:
            _draw_paint(column, context, painted.image, target=slot)
        else:
            effect = masks.effect_node(mask, slot, mode)
            if effect is not None:
                if not masks.fixed_effect(effect):
                    for socket in effect.inputs:
                        column.prop(socket, "default_value", text=socket.name)
                if mode in masks.effect_masks.DISTANCE:
                    _draw_effect_capture(column, context, mask, slot, effect)
        if mode not in {'NONE', 'PAINT'} and eraser:
            _draw_paint(column, context, eraser.image, target=slot, eraser=True)
        if mode != 'NONE':
            column.prop(mask.inputs[f"Invert {slot}"], "default_value", text="Invert")
    if all(masks.source_type(mask, slot) != 'NONE' for slot in masks.SLOTS):
        current = masks.combination_node(mask).operation
        row = body.row(align=True)
        row.enabled = context.object.mode == 'OBJECT'
        row.label(text="Combine")
        label = next((name for mode, name, _ in masks.COMBINATIONS if mode == current), current)
        row.menu("TEXTURE_STUDIO_MT_mask_combination", text=label)
    row = body.row(align=True)
    if masks.preview_owner(material) != node[layers.LAYER_ID]:
        row.operator("texture_studio.edit_mask", text="Preview Mask", icon='HIDE_OFF').action = 'PREVIEW'
    remove = row.row(align=True)
    remove.enabled = context.object.mode == 'OBJECT'
    remove.operator("texture_studio.edit_mask", text="Remove Mask", icon='X').action = 'REMOVE'
    row = body.row()
    row.enabled = context.object.mode == 'OBJECT'
    row.operator("texture_studio.edit_mask", text="Apply Mask", icon='CHECKMARK').action = 'APPLY'
    body.operator("texture_studio.export_mask", icon='EXPORT')
    body.operator("texture_studio.mask_to_fill_layer", icon='ADD')


def _draw_stack(layout, context, material, stack, compact):
    tree = stack.node_tree
    node = layers.active(material, tree)
    stack_box = layout.box()
    row = stack_box.row()
    row.template_list("TEXTURE_STUDIO_UL_fill_layers", "", tree, "nodes", material,
                      layers.ACTIVE_INDEX, rows=3, maxrows=6)
    tools = row.column(align=True)
    tools.operator("texture_studio.edit_layers", text="", icon='ADD').action = 'ADD'
    tools.operator("texture_studio.edit_layers", text="", icon='NEWFOLDER').action = 'ADD_GROUP'
    remove = tools.row(align=True)
    remove.enabled = node is not None and not node.get(layers.MERGED_INTO)
    remove.operator("texture_studio.edit_layers", text="", icon='REMOVE').action = 'REMOVE'
    selection = tools.column(align=True)
    selection.enabled = node is not None and not layers.merge_locked(node)
    selection.operator("texture_studio.edit_layers", text="", icon='DUPLICATE').action = 'DUPLICATE'
    selection.separator()
    order = layers.siblings(tree, node) if node is not None else []
    up = selection.row()
    up.enabled = node is not None and node != order[-1] and not layers.merge_locked(order[order.index(node) + 1])
    up.operator("texture_studio.edit_layers", text="", icon='TRIA_UP').action = 'UP'
    down = selection.row()
    down.enabled = node is not None and node != order[0] and not layers.merge_locked(order[order.index(node) - 1])
    down.operator("texture_studio.edit_layers", text="", icon='TRIA_DOWN').action = 'DOWN'

    if layers.is_merged(node):
        settings = layout.box().column(align=True)
        settings.prop(node.inputs["Opacity"], "default_value", text="Opacity", slider=True)
        for mask in node.node_tree.nodes:
            if mask.type != 'GROUP' or not mask.get(masks.OWNER) or masks.is_applied(mask):
                continue
            for slot in masks.SLOTS:
                mode = masks.source_type(mask, slot)
                if mode in masks.effect_masks.DISTANCE:
                    effect = masks.effect_node(mask, slot, mode)
                    if effect is not None:
                        _draw_effect_capture(settings, context, mask, slot, effect, merged=True)
        if layers.has_merge_originals(node):
            settings.operator("texture_studio.restore_merged_layers", icon='LOOP_BACK')
            actions = settings.row()
            actions.operator_context = 'INVOKE_DEFAULT'
            actions.operator("texture_studio.apply_merge", icon='CHECKMARK')
        else:
            actions = settings.row(align=True)
            actions.operator_context = 'INVOKE_DEFAULT'
            actions.operator("texture_studio.copy_layer_to_material")
            if bpy.ops.texture_studio.merge_layers.poll():
                actions.operator("texture_studio.merge_layers", icon='NODETREE')
        return
    if node is not None:
        settings = layout.box().column(align=True)
        actions = settings.row(align=True)
        actions.operator_context = 'INVOKE_DEFAULT'
        actions.operator("texture_studio.copy_layer_to_material")
        if not layers.merge_locked(node) and not layers.is_group(node) and any(
                layers.is_group(entry) for entry in layers.ordered(tree)):
            actions.menu("TEXTURE_STUDIO_MT_move_to_group", text="", icon='FILE_FOLDER')
        if node.get(layers.MERGED_INTO):
            settings.label(text="Original excluded from the active merge", icon='INFO')
        elif bpy.ops.texture_studio.merge_layers.poll():
            actions.operator("texture_studio.merge_layers", text="Merge Layers", icon='NODETREE')
        mask = masks.attached(node, node[layers.LAYER_ID])
        opacity = mask.inputs["Opacity"] if masks.owns_opacity(mask, node.inputs["Opacity"]) else node.inputs["Opacity"]
        if not opacity.is_linked:
            settings.prop(opacity, "default_value", text="Opacity", slider=True)
        _draw_masks(layout, context, material, node, mask, compact=compact)
        if texture := painting.image_node(node):
            channel = painting.channel(node)
            _draw_paint(layout, context, texture.image, channel=channel)
            if channel == "Emission Strength":
                scale = node.inputs[channel]
                if not scale.is_linked:
                    layout.prop(scale, "default_value", text="White Strength")
            mode = blends.mode(node.node_tree, channel)
            label = next(name for value, name, _ in blends.choices(channel) if value == mode)
            layout.operator("texture_studio.set_layer_blend", text=f"Blend · {label}").channel = channel
        elif decals.is_decal(node):
            texture = decals.image_node(node)
            text_data = text.settings(texture.image) if texture else None
            if text_data is not None:
                font = text_data.get("font")
                layout.label(text=font["filename"] if font else "Blender Font", icon='FONT_DATA')
                edit = layout.row(align=True)
                edit.operator_context = 'INVOKE_DEFAULT'
                edit.operator("texture_studio.edit_text").create = False
                edit.operator("texture_studio.load_text_font", icon='FILE_FOLDER')
                _draw_channel(layout, node, "Base Color", label="Text Color")
            layout.label(text="Use G to move, S to scale, R to rotate.")
            if decals.legacy_facing_gate(node) is not None:
                layout.operator("texture_studio.fix_decal_projection", icon='FILE_REFRESH')
            header, content = layout.panel("texture_studio_decal_transform", default_closed=True)
            header.label(text="Transform")
            if content is not None:
                controls = content.column(align=True)
                controls.use_property_split = True
                controls.use_property_decorate = False
                position = node.inputs["Decal Position"]
                for index, axis in enumerate("XYZ"):
                    controls.prop(position, "default_value", index=index, text=f"Position {axis}")
                for name in decals.SETTINGS[1:]:
                    controls.prop(node.inputs[name], "default_value", text="Projection Tilt" if name == "Decal Rotation" else name.removeprefix("Decal "))
            header, content = layout.panel("texture_studio_decal_channels", default_closed=True)
            header.label(text="Channels")
            if content is not None:
                _draw_channels(content, node, decal=True, text_layer=text_data is not None)
        elif paths.is_path(node):
            edit = layout.row()
            edit.operator_context = 'INVOKE_DEFAULT'
            edit.operator_menu_enum("texture_studio.edit_path", "shape", text="Edit Path", icon='CURVE_DATA')
            is_cached = path_cache.cached(node)
            cache_row = layout.row(align=True)
            cache_row.operator("texture_studio.cache_path", icon='FILE_REFRESH').remove = False
            if not node.get(path_cache.LIVE):
                cache_row.operator("texture_studio.cache_path", text="Use Live Path", icon='LOOP_BACK').remove = True
            hints = layout.box().column(align=True)
            hints.label(text="Click: Continue from selection")
            hints.label(text="Shift-click: Subdivide")
            hints.label(text="E: Extrude from selected point")
            hints.label(text="G: Move   S: Scale   C: Curve")
            hints.label(text="Ctrl+Z: Undo   Ctrl+Shift+Z: Redo")
            hints.label(text="Enter: Apply   Esc: Cancel")
            textured = paths.image_node(node) is not None
            if not textured:
                _draw_channel(layout, node, "Base Color", label="Color")
            controls = layout.column(align=True)
            controls.use_property_split = True
            controls.use_property_decorate = False
            for name, *_ in paths.SETTINGS:
                socket = node.inputs.get(name)
                if socket is not None and not socket.is_linked:
                    if name == "Width" and is_cached:
                        controls.operator("texture_studio.cached_path_width",
                                          text=f"Width  {socket.default_value:.4g}")
                    else:
                        controls.prop(socket, "default_value", text=name)
            header, content = layout.panel("texture_studio_path_channels", default_closed=True)
            header.label(text="Channels")
            if content is not None:
                _draw_channels(content, node, decal=textured, text_layer=not textured)
        elif selected_filter := filters.kind(node):
            _draw_filter(layout, node, selected_filter)
        elif not layers.is_group(node):
            if compact:
                header, content = layout.panel("texture_studio_channels", default_closed=True)
                header.label(text="Channels")
            else:
                content = layout
            if content is not None:
                _draw_channels(content, node)
    _draw_add_layer_actions(layout.box().column(align=True))


def _draw_filter(layout, node, selected):
    layout.label(text=f"{filters.label(selected)} · {node.node_tree[filters.TARGET]}", icon='FILTER')
    controls = layout.column()
    controls.use_property_split = True
    controls.use_property_decorate = False
    for name, *_ in filters.CONTROLS.get(selected, ()):
        socket = node.inputs[name]
        if socket.is_linked:
            controls.label(text=f"{name} is linked.", icon='LINKED')
        else:
            controls.prop(socket, "default_value", text=name)
    if selected == 'RAMP':
        ramp = node.node_tree.nodes.get(filters.RAMP)
        if ramp and ramp.type == 'VALTORGB':
            layout.template_color_ramp(ramp, "color_ramp", expand=True)
        else:
            layout.label(text="Color Ramp wiring changed.", icon='ERROR')


def _draw_add_layer_actions(layout):
    layout.operator("texture_studio.add_paint_layer", icon='IMAGE_DATA')
    row = layout.row(align=True)
    row.operator_context = 'INVOKE_DEFAULT'
    row.operator("texture_studio.add_decal", icon='IMAGE_DATA')
    row.operator("texture_studio.edit_text", text="Add Text", icon='FONT_DATA').create = True
    row = layout.row(align=True)
    row.operator_context = 'INVOKE_DEFAULT'
    row.operator_menu_enum("texture_studio.add_path", "shape", text="Add Path", icon='CURVE_DATA')
    row.operator("texture_studio.add_textured_path", text="", icon='IMAGE_DATA')
    layout.operator("texture_studio.add_filter", icon='FILTER')


def _draw_paint(layout, context, image, *, target='COLOR', channel=None, eraser=False):
    size = f"{image.size[0]} × {image.size[1]} px"
    label = "Eraser" if eraser else channel
    layout.label(text=f"{label} · {size}" if label else size, icon='IMAGE_DATA')
    row = layout.row(align=True)
    button = row.operator("texture_studio.paint_layer", text="Paint in 3D", icon='BRUSH_DATA')
    button.action, button.target = 'PAINT', target
    button = row.operator("texture_studio.paint_layer", text="Paint in 2D")
    button.action, button.target = 'IMAGE', target
    button = layout.operator("texture_studio.paint_layer", text="Pack Image", icon='PACKAGE')
    button.action, button.target = 'PACK', target
    material = context.object.active_material
    native = material.texture_paint_images
    index = material.paint_active_slot
    active = ((context.object.mode == 'TEXTURE_PAINT' and index < len(native) and native[index] == image)
              or any(editor.image == image for editor in painting.paint_editors(context.screen)))
    if active:
        paint = context.tool_settings.image_paint
        brush = paint.brush
        if brush is None:
            return
        if target != 'COLOR' and not eraser:
            colors = layout.row(align=True)
            for action, label in (('BLACK', "Black · Hide"), ('WHITE', "White · Reveal")):
                button = colors.operator("texture_studio.paint_layer", text=label)
                button.action, button.target = action, target
        elif channel == "Normal":
            layout.operator("texture_studio.paint_layer", text="Flat Normal").action = 'FLAT_NORMAL'
        row = layout.row(align=True)
        if eraser:
            row.prop_enum(brush, "blend", 'ERASE_ALPHA', text="Eraser")
            row.prop_enum(brush, "blend", 'ADD_ALPHA', text="Restore")
        else:
            row.prop_enum(brush, "blend", 'MIX', text="Brush")
            row.prop_enum(brush, "blend", 'ERASE_ALPHA', text="Eraser")
        unified = paint.unified_paint_settings
        for name in (("size", "strength") if eraser else ("color", "size", "strength")):
            settings = unified if getattr(brush, f"use_unified_{name}") else brush
            layout.prop(settings, name)
        layout.prop(brush, "curve_distance_falloff_preset", text="Falloff")
    if not eraser and context.object.mode == 'OBJECT':
        active_fill = bucket_tool.active_fill(context.window)
        active_here = active_fill is not None and active_fill.target == target
        layout.operator("texture_studio.bucket_fill", icon='BRUSH_DATA',
                        depress=active_here).target = target


def _draw_blend_button(layout, node, channel):
    mode = blends.mode(node.node_tree, channel)
    label = next(label for value, label, _ in blends.choices(channel) if value == mode)
    display = "Normal Map" if channel == "Normal" else channel
    operator = layout.operator("texture_studio.set_layer_blend", text=f"{display} · {label}")
    operator.channel = channel
    operator.layer_id = node[layers.LAYER_ID]


def _draw_channels(layout, node, *, decal=False, text_layer=False):
    header, body = layout.panel("texture_studio_blend_modes", default_closed=decal)
    header.label(text="Blend Modes")
    if body is not None:
        for name in layers.CHANNEL_NAMES:
            if node.inputs[f"Use {name}"].default_value:
                _draw_blend_button(body, node, name)
    for name in layers.CHANNEL_NAMES:
        if not (text_layer and name == "Base Color"):
            _draw_channel(layout, node, name, decal=decal)


def _draw_channel(layout, node, name, *, decal=False, label=None):
    channel = layout.row(align=True)
    enabled = node.inputs[f"Use {name}"]
    toggle = channel.row()
    toggle.enabled = not enabled.is_linked
    operator = toggle.operator(
        "texture_studio.set_layer_channel",
        text="Strength" if name == "Emission Strength" else (label or name),
        icon='CHECKBOX_HLT' if enabled.default_value else 'CHECKBOX_DEHLT',
        emboss=False,
    )
    operator.channel = name
    operator.enabled = not enabled.default_value
    value = channel.row()
    value.enabled = enabled.default_value or enabled.is_linked
    socket = node.inputs[name]
    if socket.is_linked:
        source = socket.links[0].from_node
        if source.get(pbr_maps.OWNER) == node[layers.LAYER_ID]:
            label = "Imported Map"
        else:
            label = "Procedural" if source.get(procedural.OWNER) == node[layers.LAYER_ID] else "Linked"
        value.label(text=label, icon='LINKED')
    else:
        if decal and name == "Base Color":
            value.label(text="Path Image" if paths.is_path(node) else "Decal Image")
        else:
            has_image_height = decal and name == "Height" and any(
                entry.get(blends.SCALAR_SOURCE) == "Height" for entry in node.node_tree.nodes
            )
            value.prop(socket, "default_value", text="Amount" if has_image_height else "")


def draw_workspace_image_header(self, context):
    if workspace.is_experimental(context.workspace):
        self.layout.operator("texture_studio.preview_2d", text="Base Color Preview", icon='FILE_REFRESH')


def draw_workspace_header(self, context):
    if not workspace.is_experimental(context.workspace):
        return
    obj = context.object
    if obj is None or obj.type != 'MESH':
        return
    row = self.layout.row(align=True)
    row.operator_context = 'INVOKE_REGION_WIN'
    row.popover(panel="TEXTURE_STUDIO_PT_layers", text="Layers")
    material = obj.active_material
    if obj.mode == 'TEXTURE_PAINT':
        row.operator("texture_studio.paint_layer", text="Exit Paint", icon='LOOP_BACK').action = 'EXIT'
    elif materials.can_edit(obj):
        if not materials.is_managed(material):
            row.operator("texture_studio.create_material", text="New PBR", icon='MATERIAL')
            return
        row.operator("texture_studio.edit_layers", text="Fill", icon='ADD').action = 'ADD'
        row.operator("texture_studio.add_paint_layer", text="Paint Layer", icon='TPAINT_HLT')
        row.operator("texture_studio.bake_pbr", text="Bake", icon_value=_section_icon("bake"))
    else:
        return
    _, stack, conflict = layers.inspect(material)
    layer = layers.active(material, stack.node_tree) if stack and not conflict else None
    if layers.paint_target(layer, 'COLOR'):
        if obj.mode == 'OBJECT':
            row.operator("texture_studio.paint_layer", text="3D", icon='BRUSH_DATA').action = 'PAINT'
        row.operator("texture_studio.paint_layer", text="2D", icon='IMAGE_DATA').action = 'IMAGE'


class LayersPanel:
    section_name = "layers"
    compact = False

    def draw(self, context):
        layout = self.layout
        if not workspace.is_texture_studio(context.workspace):
            icon = _section_icon("workspace")
            layout.operator("texture_studio.open_workspace", text="Open Workspace",
                            icon_value=icon).experimental = True
        obj = context.object
        if not materials.can_edit(obj) and not (obj and obj.mode == 'TEXTURE_PAINT'):
            layout.label(text="Select an editable mesh in Object Mode.", icon='INFO')
            return

        if self.compact and len(obj.material_slots) > 1:
            layout.template_list("MATERIAL_UL_matslots", "", obj, "material_slots",
                                 obj, "active_material_index", rows=2, maxrows=3)
        material = obj.active_material
        if obj.mode == 'TEXTURE_PAINT':
            layout.operator("texture_studio.paint_layer", text="Exit Texture Paint", icon='LOOP_BACK').action = 'EXIT'
        if not materials.is_managed(material):
            layout.operator("texture_studio.create_material", icon='MATERIAL')
            return

        layout.label(text=material.name, icon='MATERIAL')
        if masks.preview_owner(material):
            layout.operator("texture_studio.edit_mask", text="Return to Material", icon='LOOP_BACK').action = 'RETURN'
        shader, stack, conflict = layers.inspect(material)
        if conflict:
            layout.label(text=conflict, icon='ERROR')
        elif stack is None:
            creation = layout.box().column(align=True)
            row = creation.row(align=True)
            row.operator("texture_studio.edit_layers", text="Add Fill Layer", icon='ADD').action = 'ADD'
            row.operator("texture_studio.edit_layers", text="Add Group", icon='NEWFOLDER').action = 'ADD_GROUP'
            _draw_add_layer_actions(creation)
        else:
            if layers.needs_preview_optimization(stack.node_tree):
                layout.operator("texture_studio.optimize_preview", icon='FILE_REFRESH')
            cache_row = layout.row(align=True)
            if material.get(stack_cache.LIVE):
                cache_row.operator("texture_studio.stack_cache_live", text="Cache Below", icon='FILE_REFRESH')
            else:
                cache_row.operator("texture_studio.stack_cache_live", text="Use Live Below", icon='LOOP_BACK')
                if stack_cache.status(material, stack):
                    cache_row.label(text="Below: Cached")
            _draw_stack(layout, context, material, stack, self.compact)
        if shader is not None and stack is None:
            layout.label(text="Base Material")
            _draw_base(layout, shader)
        elif stack is not None:
            header, body = layout.panel("texture_studio_base_material", default_closed=True)
            header.label(text="Base Material")
            if body is not None:
                _draw_base(body, stack)
        if materials.restore_record(obj) is not None:
            layout.separator()
            layout.operator("texture_studio.restore_material", icon='LOOP_BACK')


def _draw_pattern_controls(controls, tree, pattern):
    key = pattern["pattern"]
    native = procedural.triplanar.native(pattern)
    names = procedural.PATTERNS[key][3]
    if key == 'SKIN' and native.type == 'TEX_VORONOI':
        names = ("Scale", "Detail", "Roughness", "Randomness")
    for name in names:
        socket = native.inputs.get(name)
        if socket is not None and socket.enabled:
            controls.prop(socket, "default_value", text=name)
    for name, label in procedural.TEXTURE_PROPERTIES.get(key, ()):
        controls.prop(native, name, text=label)
    if key == 'WHITE_NOISE':
        name = "Second Cell Scale" if pattern.name == procedural.SECOND_PATTERN else "Cell Scale"
        controls.prop(tree.nodes[name].inputs["Scale"], "default_value", text="Cells")


def _draw_imported_maps(layout, obj, layer, source):
    layout.label(text="Imported Maps", icon='IMAGE_DATA')
    try:
        pbr_maps.validate(source, layer)
    except ValueError as error:
        layout.label(text=str(error), icon='ERROR')
        return
    projection = source.node_tree.get(pbr_maps.PROJECTION)
    if not projection:
        layout.operator("texture_studio.enable_pbr_controls", icon='TOOL_SETTINGS')
        return
    name = next((label for key, label, _ in pbr_maps.PROJECTIONS if key == projection), "Projection")
    layout.operator_menu_enum("texture_studio.set_pbr_projection", "projection", text=name)
    if projection != 'UV' and source.outputs.get("Normal") is not None:
        layout.label(text="Normal map uses UV coordinates.", icon='INFO')
    if (projection == 'UV' or source.outputs.get("Normal") is not None) and not obj.data.uv_layers.active:
        layout.label(text="This mesh has no active UV map.", icon='ERROR')
    controls = layout.column(align=True)
    controls.use_property_split = True
    controls.use_property_decorate = False
    if scale := source.inputs.get(pbr_maps.SCALE):
        controls.prop(scale, "default_value", text="Scale")
    header, body = layout.panel("texture_studio_imported_strength", default_closed=False)
    header.label(text="Channel Strength")
    if body is not None:
        strengths = body.column(align=True)
        strengths.use_property_split = True
        strengths.use_property_decorate = False
        for channel in source.outputs:
            factor = source.inputs.get(pbr_maps.strength_name(channel.name))
            if factor is not None:
                row = strengths.row()
                row.enabled = layer.inputs[f"Use {channel.name}"].default_value
                row.prop(factor, "default_value", text="Opacity" if channel.name == "Alpha" else channel.name)


class ProceduralPanel:
    section_name = "procedural"

    def draw(self, context):
        layout = self.layout
        obj = context.object
        if not materials.can_edit(obj) or not materials.is_managed(obj.active_material):
            layout.label(text="Create a Maggioni Texture Studio material in Layers.", icon='INFO')
            return
        material = obj.active_material
        _, stack, conflict = layers.inspect(material)
        layer = layers.active(material, stack.node_tree) if stack is not None else None
        if not conflict and layers.is_merged(layer):
            layout.label(text="Merged procedural settings", icon='INFO')
            return
        if conflict or layer is None or layers.is_group(layer) or painting.image_node(layer) or decals.is_decal(layer) or paths.is_path(layer) or filters.kind(layer):
            layout.label(text=conflict or "Select a Fill Layer in Layers.", icon='INFO')
            return
        source = procedural.attached(layer, layer[layers.LAYER_ID])
        imported = pbr_maps.attached(layer, layer[layers.LAYER_ID])
        if imported is not None:
            _draw_imported_maps(layout, obj, layer, imported)
            if pbr_maps.owns_input(imported, layer.inputs["Base Color"]):
                return
            layout.separator()
        if error := procedural.inspect(source, layer):
            layout.label(text=error, icon='ERROR')
            return

        layout.label(text=layer.label, icon='MATERIAL')
        row = layout.row(align=True)
        row.menu("TEXTURE_STUDIO_MT_procedural_patterns",
                 text=source.node_tree.nodes["Pattern"].label if source else "Add Pattern",
                 icon='TEXTURE')
        if source is None:
            return
        if not layer.inputs["Use Base Color"].default_value:
            layout.label(text="Base Color is disabled in Layers.", icon='INFO')
        row.operator("texture_studio.edit_procedural", text="", icon='X').action = 'REMOVE'
        tree = source.node_tree
        controls = layout.column(align=True)
        controls.use_property_split = True
        controls.use_property_decorate = False
        _draw_pattern_controls(controls, tree, tree.nodes["Pattern"])
        controls.prop(tree.nodes["Contrast"].inputs[1], "default_value", text="Contrast")
        controls.prop(tree.nodes["Intensity"].inputs[1], "default_value", text="Intensity")
        mapping_header, body = layout.panel("texture_studio_procedural_mapping", default_closed=True)
        mapping_header.label(text="Mapping")
        if body is not None:
            body.menu("TEXTURE_STUDIO_MT_procedural_projection", text=procedural.projection(tree) or "Coordinates")
            mapping = tree.nodes["Mapping"]
            for name, label in (("Scale", "Scale"), ("Rotation", "Rotation"), ("Location", "Offset")):
                body.prop(mapping.inputs[name], "default_value", text=label)
            if procedural.projection(tree) == "UV" and not obj.data.uv_layers.active:
                body.label(text="This mesh has no active UV map.", icon='ERROR')
        header, body = layout.panel("texture_studio_procedural_colors", default_closed=True)
        header.label(text="Color Ramp")
        if body is not None:
            body.template_color_ramp(tree.nodes["Color Ramp"], "color_ramp")
        enabled = procedural.owns_input(source, layer.inputs["Height"])
        action = layout.operator("texture_studio.edit_procedural", text="Relief",
                                 icon='CHECKBOX_HLT' if enabled else 'CHECKBOX_DEHLT', emboss=False)
        action.action, action.enabled = 'RELIEF', not enabled
        if enabled:
            layout.prop(tree.nodes["Relief"].inputs[1], "default_value", text="Strength")

        secondary = tree.nodes.get(procedural.SECOND_PATTERN)
        header, body = layout.panel("texture_studio_procedural_combination", default_closed=secondary is None)
        header.label(text="Second Pattern")
        if body is not None:
            row = body.row(align=True)
            row.menu("TEXTURE_STUDIO_MT_second_pattern",
                     text=secondary.label if secondary else "Add Second Pattern", icon='TEXTURE')
            if secondary is not None:
                row.operator("texture_studio.edit_procedural", text="", icon='X').action = 'REMOVE_SECOND'
                mode = tree.nodes["Pattern Mix"]["mode"]
                label = next(label for key, label, _ in procedural.COMBINATIONS if key == mode)
                body.menu("TEXTURE_STUDIO_MT_pattern_combination", text=label)
                body.prop(procedural.mix_inputs(tree)["Factor"], "default_value", text="Amount", slider=True)
                controls = body.column(align=True)
                controls.use_property_split = True
                controls.use_property_decorate = False
                _draw_pattern_controls(controls, tree, secondary)


class TEXTURE_STUDIO_MT_procedural_patterns(bpy.types.Menu):
    bl_label = "Procedural Pattern"
    bl_description = "Choose the procedural texture that drives this layer."
    pattern_action = 'PATTERN'

    def draw(self, context):
        for key, info in procedural.PATTERNS.items():
            action = self.layout.operator("texture_studio.edit_procedural", text=info[0])
            action.action, action.pattern = self.pattern_action, key


class TEXTURE_STUDIO_MT_second_pattern(bpy.types.Menu):
    bl_label = "Second Pattern"
    bl_description = "Add or replace a second texture to combine with the main pattern."
    pattern_action = 'SECOND_PATTERN'
    draw = TEXTURE_STUDIO_MT_procedural_patterns.draw


class TEXTURE_STUDIO_MT_pattern_combination(bpy.types.Menu):
    bl_label = "Combine Patterns"
    bl_description = "Choose how the two procedural texture patterns combine."

    def draw(self, context):
        for key, label, _ in procedural.COMBINATIONS:
            action = self.layout.operator("texture_studio.edit_procedural", text=label)
            action.action, action.combination = 'COMBINE', key


class TEXTURE_STUDIO_MT_procedural_projection(bpy.types.Menu):
    bl_label = "Procedural Coordinates"
    bl_description = "Choose which coordinates place and orient the pattern on the mesh."

    def draw(self, context):
        for key in procedural.PROJECTIONS:
            row = self.layout.row()
            row.enabled = key != "UV" or bool(context.object.data.uv_layers.active)
            action = row.operator("texture_studio.edit_procedural", text=key)
            action.action, action.projection = 'PROJECTION', key


class TEXTURE_STUDIO_PT_layers(LayersPanel, TextureStudioSection, bpy.types.Panel):
    bl_label = "Layers"
    bl_description = "Create and edit material layers, channels, masks, and paint images."
    bl_order = 0


class TEXTURE_STUDIO_PT_procedural(ProceduralPanel, TextureStudioSection, bpy.types.Panel):
    bl_label = "Procedural"
    bl_description = "Create and adjust node-based patterns and height relief for the selected layer."
    bl_order = 1


class WorkspaceInspector(TextureStudioSection):
    bl_category = "Tool"

    @classmethod
    def poll(cls, context):
        return (context.area is not None and context.area.type == 'PROPERTIES'
                and workspace.is_texture_studio(context.workspace))


class TEXTURE_STUDIO_PT_workspace_layers(LayersPanel, WorkspaceInspector, bpy.types.Panel):
    bl_label = "Layers"
    bl_description = "Create and edit material layers, channels, masks, and paint images."
    bl_order = -50
    compact = True


class TEXTURE_STUDIO_PT_workspace_procedural(ProceduralPanel, WorkspaceInspector, bpy.types.Panel):
    bl_label = "Procedural"
    bl_description = "Create and adjust node-based patterns and height relief for the selected layer."
    bl_order = -49


class LibraryPanel:
    section_name = "library"

    def draw(self, context):
        layout = self.layout
        layout.operator_context = 'INVOKE_DEFAULT'
        imports = layout.box().column(align=True)
        row = imports.row(align=True)
        row.operator("texture_studio.import_pbr", text="Import PBR ZIP", icon='IMPORT')
        row.operator("texture_studio.import_pbr", text="Folder", icon='FILE_FOLDER').folder = True
        review = imports.row(align=True)
        review.operator("texture_studio.import_pbr", text="Review ZIP Channels").review = True
        operator = review.operator("texture_studio.import_pbr", text="Review Folder")
        operator.folder = operator.review = True
        actions = layout.box().column(align=True)
        for kind in ('MATERIAL', 'LAYER', 'MASK'):
            row = actions.row(align=True)
            row.operator("texture_studio.save_preset", text=f"Save {kind.title()} Preset").kind = kind
            row.operator("texture_studio.apply_preset", text="Apply", icon='ADD').kind = kind
        management = layout.box().column(align=True)
        management.operator("texture_studio.preset_manage", text="Duplicate Preset", icon='DUPLICATE')
        management.operator("texture_studio.preset_manage", text="Set Preset Category",
                            icon='BOOKMARKS').action = 'CATEGORY'
        management.operator("texture_studio.delete_preset", icon='TRASH')
        transfer = management.row(align=True)
        transfer.operator("texture_studio.preset_transfer", text="Import", icon='IMPORT').action = 'IMPORT'
        transfer.operator("texture_studio.preset_transfer", text="Export", icon='EXPORT')
        if workspace.is_texture_studio(context.workspace):
            layout.operator("texture_studio.show_presets", icon='FILEBROWSER')


class TEXTURE_STUDIO_PT_library(LibraryPanel, TextureStudioSection, bpy.types.Panel):
    bl_label = "Library"
    bl_description = "Import PBR maps and manage reusable local material, layer, and mask presets."
    bl_order = 2


class TEXTURE_STUDIO_PT_workspace_library(LibraryPanel, WorkspaceInspector, bpy.types.Panel):
    bl_label = "Library"
    bl_description = "Import PBR maps and manage reusable local material, layer, and mask presets."
    bl_order = -47
    bl_options = {'DEFAULT_CLOSED'}


class BakePanel:
    section_name = "bake"

    def draw(self, context):
        obj = context.object
        if not materials.can_edit(obj) or not materials.is_managed(obj.active_material):
            self.layout.label(text="Select a Maggioni Texture Studio mesh.", icon='INFO')
            return
        self.layout.operator_context = 'INVOKE_DEFAULT'
        self.layout.operator("texture_studio.bake_pbr", icon='RENDER_STILL')
        if baked := obj.active_material.get(bake_pbr.LAST_MATERIAL):
            self.layout.label(text=baked.name, icon='MATERIAL')
        self.layout.separator()
        self.layout.operator("texture_studio.bake_proof", icon='RENDER_STILL')
        if image := obj.active_material.get(bake_proof.LAST_PROOF):
            self.layout.label(text=image.name, icon='IMAGE_DATA')
            self.layout.label(text=f"{image.size[0]} × {image.size[1]} px")


class TEXTURE_STUDIO_PT_bake(BakePanel, TextureStudioSection, bpy.types.Panel):
    bl_label = "Bake"
    bl_description = "Bake material channels or the composed Base Color into texture images."
    bl_order = 3


class TEXTURE_STUDIO_PT_workspace_bake(BakePanel, WorkspaceInspector, bpy.types.Panel):
    bl_label = "Bake"
    bl_description = "Bake material channels or the composed Base Color into texture images."
    bl_order = -48
    bl_options = {'DEFAULT_CLOSED'}


PANELS = (
    TEXTURE_STUDIO_PT_layers,
    TEXTURE_STUDIO_PT_procedural,
    TEXTURE_STUDIO_PT_library,
    TEXTURE_STUDIO_PT_bake,
)

CLASSES = (
    TEXTURE_STUDIO_UL_fill_layers,
    TEXTURE_STUDIO_MT_layer_blend_modes,
    TEXTURE_STUDIO_MT_move_to_group,
    TEXTURE_STUDIO_MT_mask_combination,
    TEXTURE_STUDIO_MT_mask_source_a,
    TEXTURE_STUDIO_MT_mask_source_b,
    TEXTURE_STUDIO_MT_procedural_patterns,
    TEXTURE_STUDIO_MT_second_pattern,
    TEXTURE_STUDIO_MT_pattern_combination,
    TEXTURE_STUDIO_MT_procedural_projection,
    *PANELS,
    TEXTURE_STUDIO_PT_workspace_layers,
    TEXTURE_STUDIO_PT_workspace_procedural,
    TEXTURE_STUDIO_PT_workspace_bake,
    TEXTURE_STUDIO_PT_workspace_library,
)
