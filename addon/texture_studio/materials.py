# SPDX-License-Identifier: GPL-3.0-or-later

from uuid import uuid4

import bpy


ID_KEY = "texture_studio_id"
GROUP_KEY = "texture_studio_group_id"
SCHEMA_KEY = "texture_studio_schema"
SCHEMA = 1
MASK_PREVIEW = "texture_studio_mask_preview"

CHANNELS = (
    ("Base Color", (0.8, 0.8, 0.8, 1.0), None, "Surface color in scene-linear space"),
    ("Roughness", 0.5, 1.0, "Microsurface roughness"),
    ("Metallic", 0.0, 1.0, "Metallic contribution"),
    ("Normal", (0.5, 0.5, 1.0, 1.0), None, "Encoded tangent-space normal, OpenGL convention"),
    ("Height", 0.0, 1.0, "Bump height. Relief requires a spatially varying input."),
    ("AO", 1.0, 1.0, "Ambient occlusion multiplier for Base Color"),
    ("Emission", (0.0, 0.0, 0.0, 1.0), None, "Emission color in scene-linear space"),
    ("Emission Strength", 1.0, 100.0, "Multiplier for Emission"),
    ("Alpha", 1.0, 1.0, "Surface opacity"),
)


def is_managed(material):
    return material is not None and bool(material.get(ID_KEY))


def can_edit(obj):
    return obj is not None and obj.type == 'MESH' and obj.mode == 'OBJECT' and obj.is_editable


def editable_group(material):
    if not is_managed(material) or not material.is_editable or material.get(SCHEMA_KEY) != SCHEMA:
        return None
    tree = material.node_tree
    if not tree:
        return None
    group_id = material.get(GROUP_KEY)
    output = tree.get_output_node('ALL')
    if not group_id or not output or not output.inputs["Surface"].is_linked:
        return None
    if any(tree.get_output_node(engine) != output for engine in ('EEVEE', 'CYCLES')):
        return None
    link = output.inputs["Surface"].links[0]
    group = link.from_node
    if group.type == 'MIX_SHADER' and group.get(MASK_PREVIEW) and group.inputs[1].is_linked:
        group = group.inputs[1].links[0].from_node
    if group.type == 'GROUP' and group.node_tree and group.node_tree.get(ID_KEY) == group_id:
        if all(name in group.inputs for name, *_ in CHANNELS):
            return group
    return None


def _build_shader(tree):
    for name, default, maximum, description in CHANNELS:
        socket_type = 'NodeSocketColor' if maximum is None else 'NodeSocketFloat'
        socket = tree.interface.new_socket(name, in_out='INPUT', socket_type=socket_type)
        socket.default_value = default
        socket.description = description
        if maximum is not None:
            socket.min_value = 0.0
            socket.max_value = maximum
    tree.interface.new_socket("Surface", in_out='OUTPUT', socket_type='NodeSocketShader')
    nodes = tree.nodes
    link = tree.links.new

    channels = nodes.new('NodeGroupInput')
    channels.location = (-620, 220)
    channels.width = 190
    occlusion = nodes.new('ShaderNodeMixRGB')
    occlusion.label = "Base Color × AO"
    occlusion.blend_type = 'MULTIPLY'
    occlusion.inputs[0].default_value = 1.0
    occlusion.location = (-365, 260)
    link(channels.outputs["Base Color"], occlusion.inputs[1])
    link(channels.outputs["AO"], occlusion.inputs[2])

    normal = nodes.new('ShaderNodeNormalMap')
    normal.space = 'TANGENT'
    normal.location = (-365, 0)
    link(channels.outputs["Normal"], normal.inputs["Color"])
    bump = nodes.new('ShaderNodeBump')
    bump.location = (-160, 0)
    bump.inputs["Distance"].default_value = 0.02
    link(channels.outputs["Height"], bump.inputs["Height"])
    link(normal.outputs["Normal"], bump.inputs["Normal"])

    shader = nodes.new('ShaderNodeBsdfPrincipled')
    shader.location = (70, 260)
    link(occlusion.outputs[0], shader.inputs["Base Color"])
    link(bump.outputs["Normal"], shader.inputs["Normal"])
    for channel in ("Roughness", "Metallic", "Emission Strength", "Alpha"):
        link(channels.outputs[channel], shader.inputs[channel])
    link(channels.outputs["Emission"], shader.inputs["Emission Color"])
    output = nodes.new('NodeGroupOutput')
    output.location = (410, 260)
    link(shader.outputs["BSDF"], output.inputs["Surface"])


def _slot_key(material):
    return f"texture_studio_slot_{material[ID_KEY]}"


def restore_record(obj):
    material = obj.active_material
    if not is_managed(material) or not obj.material_slots:
        return None
    record = obj.get(_slot_key(material))
    slot = obj.material_slots[obj.active_material_index]
    if record and record.get("managed") == material and record.get("index") == slot.slot_index:
        if slot.link == 'OBJECT':
            return record
    return None


def new_managed_material(name):
    material = bpy.data.materials.new(name=name)
    group = None
    try:
        material[ID_KEY] = uuid4().hex
        material[SCHEMA_KEY] = SCHEMA
        group = bpy.data.node_groups.new("Maggioni Texture Studio PBR", 'ShaderNodeTree')
        group[ID_KEY] = uuid4().hex
        material[GROUP_KEY] = group[ID_KEY]
        _build_shader(group)

        tree = material.node_tree
        output = tree.get_output_node('ALL')
        tree.nodes.remove(next(node for node in tree.nodes if node.type == 'BSDF_PRINCIPLED'))
        node = tree.nodes.new('ShaderNodeGroup')
        node.node_tree = group
        node.label = "Maggioni Texture Studio PBR"
        node.location = (0, 220)
        node.width = 220
        output.location = (310, 220)
        tree.links.new(node.outputs["Surface"], output.inputs["Surface"])
        material.surface_render_method = 'DITHERED'
    except Exception:
        bpy.data.materials.remove(material)
        if group is not None:
            bpy.data.node_groups.remove(group)
        raise
    return material


def create_material(obj):
    if not can_edit(obj) or is_managed(obj.active_material):
        raise ValueError("Select a local mesh with an unmanaged material slot in Object Mode.")

    material = new_managed_material(f"{obj.name} · Maggioni Texture Studio")
    group = editable_group(material).node_tree
    try:
        assign_material(obj, material)
    except Exception:
        bpy.data.materials.remove(material)
        bpy.data.node_groups.remove(group)
        raise
    return material


def assign_material(obj, material):
    if not can_edit(obj) or editable_group(material) is None:
        raise ValueError("Select an editable mesh in Object Mode.")
    original_mesh = obj.data
    copied_mesh = None
    added_slot = False
    slot = None
    state = None
    key = None
    try:
        if not obj.material_slots:
            if original_mesh.users > 1 or not original_mesh.is_editable:
                copied_mesh = original_mesh.copy()
                obj.data = copied_mesh
            obj.data.materials.append(None)
            added_slot = True
        slot = obj.material_slots[obj.active_material_index]
        state = {"managed": material, "index": slot.slot_index, "link": slot.link,
                 "added_slot": added_slot}
        if slot.material is not None:
            state["previous"] = slot.material
        key = _slot_key(material)
        obj[key] = state
        slot.link = 'OBJECT'
        slot.material = material
    except Exception:
        if state is not None:
            slot.link = state["link"]
            if slot.link == 'OBJECT':
                slot.material = state.get("previous")
        if key is not None and key in obj:
            del obj[key]
        if added_slot:
            obj.data.materials.clear()
        if copied_mesh is not None:
            obj.data = original_mesh
            bpy.data.meshes.remove(copied_mesh)
        raise


def restore_material(obj):
    record = restore_record(obj) if can_edit(obj) else None
    if record is None:
        raise ValueError("A previous assignment is unavailable for the active slot.")

    material = obj.active_material
    slot = obj.material_slots[obj.active_material_index]
    previous = record.get("previous")
    slot.link = record["link"]
    if slot.link == 'OBJECT':
        slot.material = previous
    if (record["added_slot"] and obj.data.users == 1 and obj.data.is_editable
            and len(obj.material_slots) == 1 and obj.data.materials[0] is None):
        obj.data.materials.clear()
    del obj[_slot_key(material)]
