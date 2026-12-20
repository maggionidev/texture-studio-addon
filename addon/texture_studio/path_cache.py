# SPDX-License-Identifier: GPL-3.0-or-later
"""Rasterize Path projection into native, packed shader data."""

from hashlib import blake2b

import bpy
import numpy as np
from bpy.app.handlers import persistent
from mathutils import Matrix

from . import effect_capture, paths, triplanar

RESOLUTION = 1024
OWNER = "texture_studio_cache_owner"
WIDTH = "texture_studio_cache_width"
UV_MAP = "texture_studio_cache_uv"
MATERIAL = "texture_studio_cache_material"
SIGNATURE = "texture_studio_cache_signature"
LIVE = "texture_studio_path_live"

_SMOOTH_NODES = {
    'NodeGroupInput', 'NodeGroupOutput', 'NodeReroute', 'NodeFrame',
    'FunctionNodeBooleanMath', 'FunctionNodeCompare',
    'GeometryNodeInputEdgeSmooth', 'GeometryNodeInputMeshEdgeAngle',
    'GeometryNodeInputShadeSmooth', 'GeometryNodeSetShadeSmooth',
}

_cache_names = set()


def ribbon_group(layer):
    if paths.is_path(layer):
        ribbon = layer.node_tree.nodes.get(paths.RIBBON)
        if ribbon and ribbon.type == 'GROUP':
            return ribbon.node_tree
    return None


def cached(layer):
    ribbon = ribbon_group(layer)
    return ribbon is not None and paths.cache_source(ribbon) is not None


def _smooth_only(modifier):
    group = modifier.node_group if modifier.type == 'NODES' else None
    if group is None or group.bl_idname != 'GeometryNodeTree':
        return False
    kinds = {node.bl_idname for node in group.nodes}
    return 'GeometryNodeSetShadeSmooth' in kinds and kinds <= _SMOOTH_NODES


def _surface(obj, material):
    mesh = obj.data
    if mesh.shape_keys or any(not _smooth_only(modifier) for modifier in obj.modifiers):
        raise ValueError("Path caching supports static meshes and Smooth by Angle.")
    owners = [candidate for candidate in bpy.data.objects
              if any(slot.material == material for slot in candidate.material_slots)]
    if len(owners) != 1 or owners[0] != obj:
        raise ValueError("Path caching requires a material used by just this object.")
    slots = [i for i, slot in enumerate(obj.material_slots) if slot.material == material]
    if len(slots) != 1:
        raise ValueError("Use the material in one slot on this object before caching Paths.")
    uv = next((layer for layer in mesh.uv_layers if layer.active_render), None)
    if uv is None:
        raise ValueError("Mark a non-overlapping UV map for rendering before caching Paths.")
    return mesh, uv, slots[0]


def _signature(mesh, uv, slot):
    digest = blake2b(digest_size=16)
    digest.update(str(slot).encode())
    for collection, prop, components, dtype in (
        (mesh.vertices, "co", 3, np.float32),
        (mesh.loops, "vertex_index", 1, np.int32),
        (mesh.polygons, "loop_start", 1, np.int32),
        (mesh.polygons, "loop_total", 1, np.int32),
        (mesh.polygons, "material_index", 1, np.int32),
        (uv.uv, "vector", 2, np.float32),
    ):
        values = np.empty(len(collection) * components, dtype=dtype)
        collection.foreach_get(prop, values)
        digest.update(len(values).to_bytes(8, "little"))
        digest.update(values)
    return digest.hexdigest()


def samples(obj):
    mesh, uv, slot = _surface(obj, obj.active_material)
    samples = effect_capture._uv_samples(
        mesh, uv, Matrix.Identity(4), slot, size=RESOLUTION, face_normals=True,
    )[1:]
    return uv.name, _signature(mesh, uv, slot), samples


def _projection(source, width, sampling):
    covered, positions, normals = sampling
    data = np.zeros((len(positions), 3), dtype=np.float32)
    nearest = np.full(len(positions), np.inf)
    half = width * .5
    for segment in paths._segment_nodes(source):
        inputs = segment.inputs
        start, tangent, normal, side = (
            np.array(inputs[key].default_value) for key in ("Start", "Tangent", "Normal", "Side")
        )
        length, offset, rate = (inputs[key].default_value for key in ("Length", "U Start", "U Rate"))
        end = start + tangent * length
        low, high = np.minimum(start, end) - half, np.maximum(start, end) + half
        indices = np.flatnonzero(((positions >= low) & (positions <= high)).all(axis=1))
        if not len(indices):
            continue
        relative = positions[indices] - start
        along = np.clip(relative @ tangent, 0, length)
        delta = relative - along[:, None] * tangent
        distance = np.sum(delta * delta, axis=1)
        hit = ((distance < half * half) & (distance < nearest[indices])
               & (normals[indices] @ normal > .25) & (np.abs(delta @ normal) < half * .65))
        indices = indices[hit]
        nearest[indices] = distance[hit]
        data[indices, 0] = offset + along[hit] * rate
        data[indices, 1] = .5 + (delta[hit] @ side) / width
        data[indices, 2] = 1
    if not data[:, 2].any():
        raise ValueError("The Path is too small or outside the UV surface at the cache resolution.")
    pixels = np.zeros((*covered.shape, 4), dtype=np.float32)
    pixels[:, :, 3] = 1
    pixels[covered, :3] = data
    return pixels


def _shader(source, image, obj, uv_name, width, signature):
    cache = bpy.data.node_groups.new("Maggioni Texture Studio Path Cache", 'ShaderNodeTree')
    try:
        cache[paths.SEGMENT_COUNT] = source[paths.SEGMENT_COUNT]
        cache[OWNER], cache[WIDTH], cache[UV_MAP] = obj.name, width, uv_name
        cache[MATERIAL] = obj.active_material.name
        cache[SIGNATURE] = signature
        paths._interface(cache, "Width")
        paths._interface(cache, "UV", "Vector", output=True)
        paths._interface(cache, "Coverage", output=True)
        original = cache.nodes.new('ShaderNodeGroup')
        original.name = paths.CACHE_SOURCE
        original.node_tree = source
        uv = cache.nodes.new('ShaderNodeUVMap')
        uv.uv_map = uv_name
        texture = cache.nodes.new('ShaderNodeTexImage')
        texture.name = paths.CACHE_IMAGE
        texture.image = image
        texture.extension = 'CLIP'
        texture.interpolation = 'Closest'
        paths._input(cache, texture.inputs["Vector"], uv.outputs["UV"])
        channels = cache.nodes.new('ShaderNodeSeparateColor')
        paths._input(cache, channels.inputs["Color"], texture.outputs["Color"])
        coords = cache.nodes.new('ShaderNodeCombineXYZ')
        paths._input(cache, coords.inputs["X"], channels.outputs["Red"])
        paths._input(cache, coords.inputs["Y"], channels.outputs["Green"])
        geometry = cache.nodes.new('ShaderNodeNewGeometry')
        front = paths._math(cache, 'SUBTRACT', 1.0, geometry.outputs["Backfacing"])
        output = cache.nodes.new('NodeGroupOutput').inputs
        paths._input(cache, output["UV"], coords.outputs[0])
        paths._input(cache, output["Coverage"],
                     paths._math(cache, 'MULTIPLY', front, channels.outputs["Blue"]))
        cache[paths.WIRING] = triplanar._wiring(cache)
        return cache
    except Exception:
        bpy.data.node_groups.remove(cache)
        raise


def uncached_template(layer):
    candidate = layer.node_tree.copy()
    ribbon = candidate.nodes[paths.RIBBON]
    ribbon.node_tree = paths.cache_source(ribbon.node_tree)
    return candidate


def build(layer, obj, sample_data=None):
    paths.validate(layer)
    width_socket = layer.inputs["Width"]
    width = width_socket.default_value
    if width_socket.is_linked or not np.isfinite(width) or width <= 0:
        raise ValueError("Path caching requires a positive, unlinked width.")
    group = ribbon_group(layer)
    source = paths.cache_source(group) or group
    if not source[paths.SEGMENT_COUNT]:
        raise ValueError("Draw a Path before building its cache.")
    uv, signature, surface = samples(obj) if sample_data is None else sample_data
    pixels = _projection(source, width, surface)
    image = bpy.data.images.new("Maggioni Texture Studio Path Data", RESOLUTION, RESOLUTION,
                                alpha=True, float_buffer=True)
    cache = candidate = None
    try:
        image.colorspace_settings.name = 'Non-Color'
        image.alpha_mode = 'CHANNEL_PACKED'
        image.pixels.foreach_set(pixels.ravel())
        image.update()
        image.pack()
        cache = _shader(source, image, obj, uv, width, signature)
        candidate = layer.node_tree.copy()
        candidate.nodes[paths.RIBBON].node_tree = cache
        _cache_names.add(cache.name)
        return candidate
    except Exception:
        if candidate is not None:
            bpy.data.node_groups.remove(candidate)
        if cache is not None:
            bpy.data.node_groups.remove(cache)
        bpy.data.images.remove(image)
        raise


def bind(layer, candidate):
    from . import layers

    previous = layer.node_tree
    try:
        layers._rebind_fill(layer, candidate)
    except Exception:
        paths.discard(candidate)
        raise
    paths.discard(previous)


def reconcile():
    """Restore native projection when the cached object or UV layout changes."""
    from . import layers

    surfaces = {}
    material_nodes = {}
    for name in tuple(_cache_names):
        group = bpy.data.node_groups.get(name)
        if not group or not group.users or OWNER not in group:
            _cache_names.discard(name)
            continue
        key = (group[OWNER], group[MATERIAL])
        obj = bpy.data.objects.get(key[0])
        material = bpy.data.materials.get(key[1])
        if key not in surfaces:
            surfaces[key] = None
            if obj is not None and obj.type == 'MESH' and material is not None:
                try:
                    mesh, uv, slot = _surface(obj, material)
                    surfaces[key] = (uv.name, _signature(mesh, uv, slot))
                except ValueError:
                    pass
        if surfaces[key] != (group[UV_MAP], group[SIGNATURE]):
            for wrapper in tuple(bpy.data.node_groups):
                ribbon = wrapper.nodes.get(paths.RIBBON)
                if ribbon and ribbon.type == 'GROUP' and ribbon.node_tree == group:
                    ribbon.node_tree = paths.cache_source(group)
            paths._discard_ribbon(group)
            _cache_names.discard(name)
        elif material is not None:
            material_name = key[1]
            if material_name not in material_nodes:
                _, stack, conflict = layers.inspect(material)
                material_nodes[material_name] = layers.ordered(stack.node_tree) if stack and not conflict else ()
            width = group[WIDTH]
            for node in [entry for entry in material_nodes[material_name] if ribbon_group(entry) == group]:
                socket = node.inputs["Width"]
                if socket.is_linked or socket.default_value != width:
                    bind(node, uncached_template(node))


@persistent
def rebuild_index(_unused):
    _cache_names.clear()
    _cache_names.update(tree.name for tree in bpy.data.node_groups if OWNER in tree)
    reconcile()


@persistent
def on_save(_unused):
    rebuild_index(None)


@persistent
def on_depsgraph(_scene, depsgraph):
    if (_cache_names and depsgraph.mode == 'VIEWPORT'
            and any(isinstance(update.id, (bpy.types.Mesh, bpy.types.Object))
                    for update in depsgraph.updates)
            and not bpy.app.timers.is_registered(reconcile)):
        bpy.app.timers.register(reconcile, first_interval=.1)


def _initialize():
    rebuild_index(None)


def register():
    for handlers, callback in (
        (bpy.app.handlers.load_post, rebuild_index), (bpy.app.handlers.undo_post, rebuild_index),
        (bpy.app.handlers.redo_post, rebuild_index), (bpy.app.handlers.save_pre, on_save),
        (bpy.app.handlers.depsgraph_update_post, on_depsgraph),
    ):
        if callback not in handlers:
            handlers.append(callback)
    if not bpy.app.timers.is_registered(_initialize):
        bpy.app.timers.register(_initialize, first_interval=0)


def unregister():
    for handlers, callback in (
        (bpy.app.handlers.load_post, rebuild_index), (bpy.app.handlers.undo_post, rebuild_index),
        (bpy.app.handlers.redo_post, rebuild_index), (bpy.app.handlers.save_pre, on_save),
        (bpy.app.handlers.depsgraph_update_post, on_depsgraph),
    ):
        if callback in handlers:
            handlers.remove(callback)
    for timer in (_initialize, reconcile):
        if bpy.app.timers.is_registered(timer):
            bpy.app.timers.unregister(timer)
    _cache_names.clear()
