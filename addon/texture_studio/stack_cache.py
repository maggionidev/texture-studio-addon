# SPDX-License-Identifier: GPL-3.0-or-later
"""Automatically cache the composed material layers beneath the active layer."""

import atexit
from collections import OrderedDict
from dataclasses import dataclass
from hashlib import blake2b
from mathutils import Matrix
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from time import monotonic

import bpy
import numpy as np
from bpy.app.handlers import persistent

from . import effect_capture, layers, materials, painting, path_cache

LIVE = "texture_studio_stack_preview_live"
RESOLUTION = 512
_DELAY = .65
_DISALLOWED = {'AMBIENT_OCCLUSION', 'CAMERA', 'FRESNEL', 'LAYER_WEIGHT', 'LIGHT_PATH', 'OBJECT_INFO',
               'SHADERTORGB'}
_PROPERTIES = ("operation", "blend_type", "data_type", "normalize", "clamp", "use_clamp",
               "clamp_factor", "clamp_result", "interpolation", "extension", "projection",
               "projection_blend", "noise_dimensions", "normalize_noise", "voronoi_dimensions",
               "distance", "feature", "musgrave_dimensions", "wave_type", "wave_profile",
               "bands_direction", "rings_direction", "gradient_type", "mapping", "vector_type",
               "convert_from", "convert_to", "rotation_type", "invert", "uv_map", "attribute_name",
               "attribute_type", "space", "direction_type", "color_mode")


@dataclass
class Prefix:
    obj: object
    material: object
    stack: object
    anchor: object
    ids: str
    uv: str
    slot: int
    sources: dict
    constants: dict
    key: str


@dataclass
class BakeJob:
    key: str
    channels: tuple
    directory: TemporaryDirectory
    process: subprocess.Popen
    started: float


_cache = OrderedDict()
_image_updates = {}
_attached = None
_job = None
_requested = None
_scheduled = 0.0
_failed = None
_rendering = False


def _value(value):
    if isinstance(value, (float, int, bool, str)) or value is None:
        return value
    if isinstance(value, bpy.types.ID):
        return value.name_full, value.as_pointer()
    return tuple(value)


def _inputs(tree):
    connections = {}
    for link in tree.links:
        connections.setdefault(link.to_node.name, []).append(link)
    return connections


def _upstream(sockets, inputs):
    pending = [socket.node for socket in sockets]
    seen = set()
    while pending:
        node = pending.pop()
        if node.name in seen:
            continue
        seen.add(node.name)
        yield node
        pending.extend(link.from_node for link in inputs.get(node.name, ()))


def _state(tree, sockets, memo):
    key = tree.as_pointer()
    if key in memo:
        return memo[key]
    if tree.animation_data is not None:
        raise ValueError("Animated shader inputs use live preview.")
    incoming = _inputs(tree)
    state = []
    for node in sorted(_upstream(sockets, incoming), key=lambda entry: entry.name):
        if node.type in _DISALLOWED or getattr(node, "object", None) is not None:
            raise ValueError("View-dependent shaders use live preview.")
        links = sorted((link.from_node.name, link.from_socket.identifier, link.to_socket.identifier)
                       for link in incoming.get(node.name, ()))
        if node.type == 'TEX_COORD' and any(socket.is_linked for socket in node.outputs
                                           if socket.name in {"Camera", "Window", "Reflection"}):
            raise ValueError("View-dependent coordinates use live preview.")
        sockets = [(socket.identifier, _value(socket.default_value))
                   for socket in node.inputs if hasattr(socket, "default_value") and not socket.is_linked]
        settings = [(name, _value(getattr(node, name))) for name in _PROPERTIES
                    if hasattr(node, name) and isinstance(getattr(node, name), (str, bool, int, float))]
        if ramp := getattr(node, "color_ramp", None):
            settings.append(("ramp", ramp.color_mode, ramp.hue_interpolation, ramp.interpolation,
                             [(stop.position, tuple(stop.color)) for stop in ramp.elements]))
        if node.type == 'CURVE_RGB' or node.type == 'CURVE_VEC':
            mapping = node.mapping
            settings.append(("curves", mapping.extend, mapping.use_clip, mapping.clip_min_x, mapping.clip_min_y,
                             mapping.clip_max_x, mapping.clip_max_y, tuple(mapping.black_level),
                             tuple(mapping.white_level),
                             [[(tuple(point.location), point.handle_type) for point in curve.points]
                              for curve in mapping.curves]))
        if image := getattr(node, "image", None):
            if image.source not in {'FILE', 'GENERATED'}:
                raise ValueError("Animated or tiled images use live preview.")
            settings.append(("image", image.as_pointer(), image.filepath, tuple(image.size),
                             image.colorspace_settings.name, image.alpha_mode, image.is_dirty,
                             _image_updates.get(image.as_pointer(), 0)))
        if node.type == 'GROUP' and node.node_tree:
            output = next((entry for entry in node.node_tree.nodes
                           if entry.type == 'GROUP_OUTPUT' and entry.is_active_output), None)
            if output is not None:
                settings.append(_state(node.node_tree, [output.inputs[0]], memo))
        state.append((node.name, node.bl_idname, node.mute, sockets, settings, links))
    result = blake2b(repr(state).encode(), digest_size=16).hexdigest()
    memo[key] = result
    return result


def prefix_for(obj):
    material = getattr(obj, "active_material", None)
    if not materials.can_edit(obj) or not materials.is_managed(material) or material.get(LIVE):
        return None
    _, stack, conflict = layers.inspect(material)
    if conflict or stack is None or material.animation_data is not None:
        return None
    tree = stack.node_tree
    order = layers.ordered(tree)
    active = layers.active(material, tree)
    roots = layers._hierarchy(order)[""]
    if active not in roots or active == roots[0] or layers.merge_locked(active):
        return None
    below = roots[:roots.index(active)]
    mesh, uv, slot = path_cache._surface(obj, material)
    if any(face.material_index != slot for face in mesh.polygons):
        raise ValueError("Stack caching requires a single material on the mesh.")
    if any(socket.is_linked for socket in stack.inputs):
        raise ValueError("External base material inputs use live preview.")

    names = {active.inputs[f"Under {name}"]: name for name in layers.CHANNEL_NAMES}
    sources, constants = {}, {}
    for source, target in layers._connections(tree, order, use_cache=False):
        if (name := names.get(target)) is not None:
            if source.node.type == 'GROUP_INPUT':
                constants[name] = _value(stack.inputs[name].default_value)
            else:
                sources[name] = source
    if not sources:
        return None
    base = [(socket.name, _value(socket.default_value)) for socket in stack.inputs]
    evaluated = obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data if obj.modifiers else mesh
    normals = np.empty(len(evaluated.corner_normals) * 3, dtype=np.float32)
    evaluated.corner_normals.foreach_get("vector", normals)
    normal_signature = blake2b(normals, digest_size=16).hexdigest()
    ids = "|".join(node[layers.LAYER_ID] for node in below)
    content = (
        obj.name_full, material.name_full, uv.name, path_cache._signature(mesh, uv, slot), normal_signature,
        tuple(value for row in obj.matrix_world for value in row), ids, base,
        tuple((name, socket.node.name, socket.identifier) for name, socket in sources.items()),
        _state(tree, sources.values(), {}),
    )
    key = blake2b(repr(content).encode(), digest_size=16).hexdigest()
    return Prefix(obj, material, stack, active, ids, uv.name, slot, sources, constants, key)


def _snapshot_images(tree, groups, images, memo, *, copy_tree):
    """Replace edited image buffers only in the worker's copy of the shader."""
    if copy_tree and tree in memo:
        return memo[tree]
    replacements = {}
    for node in tree.nodes:
        if node.type == 'TEX_IMAGE' and node.image:
            image = node.image
            if image.source in {'FILE', 'GENERATED'} and (
                image.is_dirty or (image.source == 'GENERATED' and not image.packed_file)
            ):
                if image not in images:
                    images[image] = painting.duplicate_image(image)
                replacements[node.name] = ("image", images[image])
        elif node.type == 'GROUP' and node.node_tree:
            group = _snapshot_images(node.node_tree, groups, images, memo, copy_tree=True)
            if group != node.node_tree:
                replacements[node.name] = ("node_tree", group)
    candidate = tree
    if replacements and copy_tree:
        candidate = tree.copy()
        groups.append(candidate)
    for name, (property_name, value) in replacements.items():
        setattr(candidate.nodes[name], property_name, value)
    if copy_tree:
        memo[tree] = candidate
    return candidate


def _write_input(prefix, path):
    original = prefix.stack.node_tree
    group = original.copy()
    scene = bpy.data.scenes.new("Maggioni Texture Studio Cache Input")
    material = bpy.data.materials.new("Maggioni Texture Studio Cache Input")
    depsgraph = bpy.context.evaluated_depsgraph_get()
    mesh = bpy.data.meshes.new_from_object(prefix.obj.evaluated_get(depsgraph),
                                          preserve_all_data_layers=True, depsgraph=depsgraph)
    obj = bpy.data.objects.new("Maggioni Texture Studio Cache Input", mesh)
    groups, images = [], {}
    try:
        keep = {node.name for node in _upstream(prefix.sources.values(), _inputs(original))}
        mesh.materials.clear()
        mesh.materials.append(material)
        for face in mesh.polygons:
            face.material_index = 0
        scene.collection.objects.link(obj)
        obj.matrix_world = prefix.obj.matrix_world.copy()

        for node in tuple(group.nodes):
            if node.name not in keep:
                group.nodes.remove(node)
        for socket in tuple(group.interface.items_tree):
            if socket.item_type == 'SOCKET' and socket.in_out == 'OUTPUT':
                group.interface.remove(socket)
        output = group.nodes.new('NodeGroupOutput')
        output.is_active_output = True
        for index, (name, socket) in enumerate(prefix.sources.items()):
            layers._socket(group.interface, next(channel for channel in materials.CHANNELS if channel[0] == name),
                           f"Cache {index}", 'OUTPUT')
            copied = next(entry for entry in group.nodes[socket.node.name].outputs
                          if entry.identifier == socket.identifier)
            group.links.new(copied, output.inputs[f"Cache {index}"])

        _snapshot_images(group, groups, images, {}, copy_tree=False)

        material.use_nodes = True
        material.node_tree.nodes.clear()
        source = material.node_tree.nodes.new('ShaderNodeGroup')
        source.name = "Prefix Source"
        source.node_tree = group
        for socket in prefix.stack.inputs:
            source.inputs[socket.name].default_value = socket.default_value
        bpy.data.libraries.write(str(path), {scene}, path_remap='ABSOLUTE', compress=True)
        return scene.name
    finally:
        bpy.data.objects.remove(obj, do_unlink=True)
        bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(scene)
        bpy.data.materials.remove(material)
        bpy.data.node_groups.remove(group)
        for copied in reversed(groups):
            bpy.data.node_groups.remove(copied)
        for image in images.values():
            bpy.data.images.remove(image)


def _start(prefix):
    # Detect projected UV overlap before starting the worker; the analytic material remains live.
    mesh = prefix.obj.data
    effect_capture._uv_samples(mesh, mesh.uv_layers[prefix.uv], Matrix.Identity(4), prefix.slot,
                               size=RESOLUTION, face_normals=True)
    folder = TemporaryDirectory(prefix="maggioni-stack-cache-", ignore_cleanup_errors=True)
    try:
        directory = Path(folder.name)
        scene = _write_input(prefix, directory / "input.blend")
        worker = Path(__file__).with_name("stack_cache_bake.py")
        command = [bpy.app.binary_path, "--background", "--factory-startup", "--disable-autoexec",
                   "--offline-mode", "--threads", "4", "--python-exit-code", "1", "--python",
                   str(worker), "--", str(directory), scene, prefix.uv, str(RESOLUTION)]
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        with (directory / "worker.log").open("wb") as log:
            process = subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=log, stderr=log,
                                       creationflags=flags)
        return BakeJob(prefix.key, tuple(prefix.sources), folder, process, monotonic())
    except Exception:
        folder.cleanup()
        raise


def _finish(job, prefix):
    path = Path(job.directory.name) / "images.blend"
    expected = [f"Cache {index}" for index in range(len(job.channels))]
    with bpy.data.libraries.load(str(path)) as (source, target):
        if any(name not in source.images for name in expected):
            raise ValueError("Incomplete stack cache.")
        target.images = expected
    images = target.images
    group = bpy.data.node_groups.new("Maggioni Texture Studio Stack Preview", 'ShaderNodeTree')
    try:
        for image in images:
            if image is None or not image.packed_file:
                raise ValueError("Unpacked stack cache image.")
            image.use_fake_user = False
        outputs = group.nodes.new('NodeGroupOutput')
        uv = group.nodes.new('ShaderNodeUVMap')
        uv.uv_map = prefix.uv
        for channel in materials.CHANNELS:
            layers._socket(group.interface, channel, channel[0], 'OUTPUT')
        for name, value in prefix.constants.items():
            outputs.inputs[name].default_value = value
        for name, image in zip(job.channels, images, strict=True):
            texture = group.nodes.new('ShaderNodeTexImage')
            texture.image = image
            texture.extension = 'CLIP'
            group.links.new(uv.outputs["UV"], texture.inputs["Vector"])
            group.links.new(texture.outputs["Color"], outputs.inputs[name])
        group[layers.PREVIEW_NORMAL] = ("Normal" in prefix.sources
                                        and layers._normal_is_processed(prefix.sources["Normal"].node))
        return group
    except Exception:
        bpy.data.node_groups.remove(group)
        for image in images:
            if image is not None and not image.users:
                bpy.data.images.remove(image)
        raise


def _release(group):
    if group.users:
        return
    images = {node.image for node in group.nodes if node.type == 'TEX_IMAGE' and node.image}
    bpy.data.node_groups.remove(group)
    for image in images:
        if not image.users:
            bpy.data.images.remove(image)


def _remove_node(tree, node):
    current = layers._tree_links(tree)
    links = [(target, source) for source, target in layers._connections(
        tree, layers.ordered(tree), use_cache=False,
    ) if target in current and current[target].from_node == node]
    tree.nodes.remove(node)
    for target, source in links:
        tree.links.new(source, target)


def _detach():
    global _attached
    if _attached is None:
        return
    tree, name, _, _ = _attached
    _attached = None
    try:
        node = tree.nodes.get(name)
        if node is not None:
            _remove_node(tree, node)
    except ReferenceError:
        pass


def _attach(prefix, group):
    global _attached
    anchor = prefix.anchor[layers.LAYER_ID]
    tree = prefix.stack.node_tree
    if _attached is not None and _attached[2:] == (prefix.key, anchor):
        node = tree.nodes.get(_attached[1])
        if node is not None and node.node_tree == group:
            return
    _detach()
    node = tree.nodes.new('ShaderNodeGroup')
    node.node_tree = group
    node.label = "Stack Preview Cache"
    node.location = (prefix.anchor.location.x - 210, -420)
    node[layers.PREVIEW_PREFIX] = prefix.ids
    node[layers.PREVIEW_ANCHOR] = anchor
    node[layers.PREVIEW_NORMAL] = group[layers.PREVIEW_NORMAL]
    _attached = tree, node.name, prefix.key, anchor
    layers._sync(tree, layers.ordered(tree))


def restore_live():
    _detach()


def selection_changed(material):
    if _attached is None:
        return
    _, stack, conflict = layers.inspect(material)
    if stack is not None and not conflict and _attached[0] == stack.node_tree:
        active = layers.active(material, stack.node_tree)
        if active is None or active.get(layers.LAYER_ID) != _attached[3]:
            _detach()


def status(material, stack=None):
    if _attached is None:
        return False
    if stack is None:
        _, stack, conflict = layers.inspect(material)
        if conflict:
            return False
    return stack is not None and _attached[0] == stack.node_tree


class TEXTURE_STUDIO_OT_stack_cache_live(bpy.types.Operator):
    bl_idname = "texture_studio.stack_cache_live"
    bl_label = "Toggle Lower Layer Cache"
    bl_description = "Switch between automatic cache and live shading for layers below the active layer"
    bl_options = {'UNDO'}

    @classmethod
    def poll(cls, context):
        obj = context.object
        return materials.can_edit(obj) and materials.is_managed(obj.active_material)

    def execute(self, context):
        material = context.object.active_material
        if material.get(LIVE):
            del material[LIVE]
        else:
            material[LIVE] = True
            restore_live()
        return {'FINISHED'}


def _close_job():
    global _job
    if _job is not None:
        job, _job = _job, None
        if job.process.poll() is None:
            job.process.terminate()
            try:
                job.process.wait(timeout=.5)
            except subprocess.TimeoutExpired:
                job.process.kill()
                job.process.wait()
        job.directory.cleanup()


def _tick():
    global _requested, _scheduled, _failed, _job
    context = bpy.context
    screen = context.screen
    if (_rendering or not screen or screen.is_animation_playing or not bpy.app.build_options.cycles
            or not any(area.type == 'VIEW_3D' and area.spaces.active.shading.type == 'MATERIAL'
                       for area in screen.areas)):
        _detach()
        _close_job()
        return .5
    try:
        prefix = prefix_for(context.object)
    except (RuntimeError, ValueError, ReferenceError, KeyError, TypeError):
        prefix = None
    key = prefix.key if prefix is not None else None
    if key != _requested:
        _requested = key
        _scheduled = monotonic() + _DELAY
    if key is None:
        _detach()
        _close_job()
        return .5
    if _attached is not None and _attached[2] != key:
        _detach()
    if _job is not None and _job.key != key:
        _close_job()
    if key in _cache:
        _cache.move_to_end(key)
        _attach(prefix, _cache[key])
    elif _job is not None:
        if (status := _job.process.poll()) is not None:
            try:
                if status != 0:
                    raise ValueError("The stack bake failed.")
                group = _finish(_job, prefix)
                _cache[key] = group
                _attach(prefix, group)
                if len(_cache) > 3:
                    _, unused = _cache.popitem(last=False)
                    _release(unused)
            except (OSError, RuntimeError, ValueError) as error:
                print(f"Maggioni Texture Studio Stack Cache: {error}", flush=True)
                _failed = key
            finally:
                _close_job()
        elif monotonic() - _job.started > 180:
            _failed = key
            _close_job()
    elif key != _failed and monotonic() >= _scheduled:
        try:
            _job = _start(prefix)
        except (OSError, RuntimeError, ValueError) as error:
            print(f"Maggioni Texture Studio Stack Cache: {error}", flush=True)
            _failed = key
    return .3


@persistent
def _changes(_scene, depsgraph):
    for update in depsgraph.updates:
        if isinstance(update.id, bpy.types.Image):
            key = update.id.original.as_pointer()
            _image_updates[key] = _image_updates.get(key, 0) + 1


@persistent
def _save(_unused):
    _detach()


@persistent
def _reset(_unused):
    global _requested, _failed
    _detach()
    _close_job()
    for group in _cache.values():
        _release(group)
    _cache.clear()
    _image_updates.clear()
    _requested = _failed = None


@persistent
def _remove_restored(_unused):
    for tree in tuple(bpy.data.node_groups):
        if tree.bl_idname != 'ShaderNodeTree' or layers.STACK_KEY not in tree:
            continue
        for node in tuple(tree.nodes):
            if layers.PREVIEW_PREFIX in node:
                group = node.node_tree
                _remove_node(tree, node)
                if group is not None:
                    _release(group)


@persistent
def _render_begin(_unused):
    global _rendering
    _rendering = True
    _detach()
    _close_job()


@persistent
def _render_end(_unused):
    global _rendering
    _rendering = False


def _handlers():
    return ((bpy.app.handlers.save_pre, _save), (bpy.app.handlers.load_pre, _reset),
            (bpy.app.handlers.undo_pre, _reset), (bpy.app.handlers.redo_pre, _reset),
            (bpy.app.handlers.load_post, _remove_restored), (bpy.app.handlers.undo_post, _remove_restored),
            (bpy.app.handlers.redo_post, _remove_restored),
            (bpy.app.handlers.depsgraph_update_post, _changes), (bpy.app.handlers.render_init, _render_begin),
            (bpy.app.handlers.render_complete, _render_end), (bpy.app.handlers.render_cancel, _render_end))


def register():
    if bpy.app.background:
        return
    for handlers, callback in _handlers():
        if callback not in handlers:
            handlers.append(callback)
    if not bpy.app.timers.is_registered(_tick):
        bpy.app.timers.register(_tick, first_interval=.5, persistent=True)
        atexit.register(_close_job)


def unregister():
    atexit.unregister(_close_job)
    if bpy.app.timers.is_registered(_tick):
        bpy.app.timers.unregister(_tick)
    for handlers, callback in _handlers():
        if callback in handlers:
            handlers.remove(callback)
    _reset(None)
