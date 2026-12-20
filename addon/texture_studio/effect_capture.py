# SPDX-License-Identifier: GPL-3.0-or-later
"""Capture an Eevee effect into a view-independent UV mask."""

from itertools import product
from pathlib import Path
from tempfile import TemporaryDirectory

import bpy
import numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree


SIZE = 1024
CAPTURE_SIZE = 768


def _uv_samples(mesh, uv, transform, slot, *, size=SIZE, face_normals=False):
    mesh.calc_loop_triangles()
    positions = np.array([tuple(transform @ vert.co) for vert in mesh.vertices])
    normal_matrix = transform.to_3x3().inverted_safe().transposed()
    normals = np.array([tuple(normal_matrix @ normal.vector) for normal in mesh.corner_normals])
    coords = np.array([tuple(item.vector) for item in uv.uv])
    if not np.isfinite(coords).all() or (coords < -1e-6).any() or (coords > 1.000001).any():
        raise ValueError("Use render UVs inside the 0–1 tile.")

    pixels = np.zeros((size, size, 3))
    directions = np.zeros_like(pixels)
    covered = np.zeros((size, size), dtype=bool)
    for triangle in mesh.loop_triangles:
        if mesh.polygons[triangle.polygon_index].material_index != slot:
            continue
        loops = list(triangle.loops)
        p = coords[loops] * size
        a, b = p[1:] - p[0]
        determinant = a[0] * b[1] - a[1] * b[0]
        if abs(determinant) < 1e-8:
            raise ValueError("The render UV has a face with no area.")
        left, bottom = np.maximum(np.ceil(p.min(axis=0) - .5).astype(int), 0)
        right, top = np.minimum(np.floor(p.max(axis=0) - .5).astype(int), size - 1)
        if right < left or top < bottom:
            continue
        y, x = np.mgrid[bottom:top + 1, left:right + 1]
        dx, dy = x + .5 - p[0, 0], y + .5 - p[0, 1]
        u = (dx * b[1] - dy * b[0]) / determinant
        v = (a[0] * dy - a[1] * dx) / determinant
        hit = (u >= -1e-7) & (v >= -1e-7) & (u + v <= 1 + 1e-7)
        y, x = y[hit], x[hit]
        weights = np.column_stack((1 - u[hit] - v[hit], u[hit], v[hit]))
        point = weights @ positions[list(triangle.vertices)]
        overlap = covered[y, x]
        if np.any(np.linalg.norm(pixels[y[overlap], x[overlap]] - point[overlap], axis=1) > 1e-6):
            raise ValueError("Separate overlapping render UV islands before capturing the mask.")
        covered[y, x] = True
        pixels[y, x] = point
        directions[y, x] = normal_matrix @ triangle.normal if face_normals else weights @ normals[loops]

    if not covered.any():
        raise ValueError("The render UV has no area at the capture resolution.")
    directions = directions[covered]
    directions /= np.maximum(np.linalg.norm(directions, axis=1, keepdims=True), 1e-12)
    return positions, covered, pixels[covered], directions


def _capture_material(effect):
    material = bpy.data.materials.new("Maggioni Texture Studio Mask Capture")
    material.use_nodes = True
    tree = material.node_tree
    tree.nodes.clear()
    output = tree.nodes.new('ShaderNodeOutputMaterial')
    emission = tree.nodes.new('ShaderNodeEmission')
    tree.links.new(emission.outputs[0], output.inputs["Surface"])
    if effect is not None:
        group = tree.nodes.new('ShaderNodeGroup')
        group.node_tree = effect.node_tree
        for socket in effect.inputs:
            group.inputs[socket.name].default_value = socket.default_value
        depth = tree.nodes.new('ShaderNodeCameraData')
        rgb = tree.nodes.new('ShaderNodeCombineColor')
        rgb.inputs["Blue"].default_value = 1
        tree.links.new(group.outputs["Mask"], rgb.inputs["Red"])
        tree.links.new(depth.outputs["View Z Depth"], rgb.inputs["Green"])
        tree.links.new(rgb.outputs[0], emission.inputs["Color"])
    else:
        emission.inputs["Color"].default_value = (0, 0, 0, 1)
    return material


def _complete_mask(covered, points, normals, totals, weights):
    seen = weights > 1e-6
    if not seen.any():
        raise ValueError("The effect surface was hidden in all capture views.")
    samples = np.divide(totals, weights, out=np.zeros_like(totals), where=seen)
    if not seen.all():
        indices = np.flatnonzero(seen)[::3]
        nearest = KDTree(len(indices))
        for index in indices:
            nearest.insert(points[index], int(index))
        nearest.balance()
        for index in np.flatnonzero(~seen):
            neighbors = nearest.find_n(points[index], min(12, len(indices)))
            ids = [item[1] for item in neighbors]
            distance = np.array([item[2] for item in neighbors])
            facing = np.maximum(.05, normals[ids] @ normals[index])
            samples[index] = np.average(samples[ids], weights=facing**6 / np.maximum(distance, 1e-5)**2)

    values = np.zeros_like(covered, dtype=np.float32)
    values[covered] = np.clip(samples, 0, 1)
    known = covered.copy()
    for _ in range(8):
        totals = np.zeros_like(values)
        counts = np.zeros_like(values)
        for axis, offset in product((0, 1), (-1, 1)):
            neighbor = np.roll(known, offset, axis)
            edge = [slice(None), slice(None)]
            edge[axis] = 0 if offset == 1 else -1
            neighbor[tuple(edge)] = False
            totals += np.roll(values, offset, axis) * neighbor
            counts += neighbor
        fill = ~known & (counts > 0)
        values[fill] = totals[fill] / counts[fill]
        known |= fill
    return values


def capture(context, effect, kind):
    if any(socket.is_linked for socket in effect.inputs):
        raise ValueError("Disconnect externally driven effect controls before capturing.")
    source = context.object
    depsgraph = context.evaluated_depsgraph_get()
    scene = bpy.data.scenes.new("Maggioni Texture Studio Effect Capture")
    meshes, objects, materials = [], [], []
    camera = image = None
    success = False
    manager = context.window_manager
    manager.progress_begin(0, 27)

    def copy_mesh(obj, material, blocker, slot=None):
        evaluated = obj.evaluated_get(depsgraph)
        mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=depsgraph)
        meshes.append(mesh)
        selected_faces = [polygon.material_index == slot for polygon in mesh.polygons] if slot is not None else None
        mesh.materials.clear()
        mesh.materials.append(material)
        if selected_faces is not None:
            mesh.materials.append(blocker)
            for polygon, selected in zip(mesh.polygons, selected_faces, strict=True):
                polygon.material_index = 0 if selected else 1
        copy = bpy.data.objects.new("Maggioni Texture Studio Capture Mesh", mesh)
        objects.append(copy)
        scene.collection.objects.link(copy)
        copy.matrix_world = evaluated.matrix_world
        return copy

    try:
        material = _capture_material(effect)
        materials.append(material)
        blocker = _capture_material(None)
        materials.append(blocker)
        sample = copy_mesh(source, material, blocker, source.active_material_index)
        uv = next((item for item in sample.data.uv_layers if item.active_render), None)
        if uv is None:
            raise ValueError("Mark a UV map for rendering before capturing the effect.")
        positions, covered, points, normals = _uv_samples(sample.data, uv, sample.matrix_world, 0)
        if kind == 'CAVITY':
            distance = effect.inputs["Distance"].default_value
            minimum = positions.min(axis=0) - distance
            maximum = positions.max(axis=0) + distance
            for obj in context.view_layer.objects:
                if obj == source or obj.type != 'MESH' or not obj.visible_get(view_layer=context.view_layer):
                    continue
                evaluated = obj.evaluated_get(depsgraph)
                bounds = np.array([list(evaluated.matrix_world @ Vector(corner)) for corner in evaluated.bound_box])
                if (bounds.max(axis=0) >= minimum).all() and (bounds.min(axis=0) <= maximum).all():
                    copy_mesh(obj, blocker, blocker)

        center = (positions.min(axis=0) + positions.max(axis=0)) / 2
        points -= center
        span = max(np.linalg.norm(positions - center, axis=1).max() * 2.2, .001)
        scene.render.engine = 'BLENDER_EEVEE'
        scene.render.resolution_x = scene.render.resolution_y = CAPTURE_SIZE
        scene.render.resolution_percentage = 100
        scene.render.film_transparent = True
        scene.render.image_settings.file_format = 'OPEN_EXR'
        scene.render.image_settings.color_mode = 'RGBA'
        scene.render.image_settings.color_depth = '32'
        camera = bpy.data.cameras.new("Maggioni Texture Studio Effect Camera")
        camera.type = 'ORTHO'
        camera.ortho_scale = span
        camera.clip_start = span * .001
        camera.clip_end = span * 20
        camera_object = bpy.data.objects.new(camera.name, camera)
        objects.append(camera_object)
        scene.collection.objects.link(camera_object)
        scene.camera = camera_object

        rotations = [(Vector(direction).to_track_quat('Z', 'Y'), 1.0)
                     for direction in product((-1, 0, 1), repeat=3) if any(direction)]
        area = next((area for area in context.screen.areas if area.type == 'VIEW_3D'), None) if context.screen else None
        if area is not None:
            rotations.append((area.spaces.active.region_3d.view_rotation.copy(), 1.5))
        totals = np.zeros(len(points))
        weights = np.zeros_like(totals)
        with TemporaryDirectory(prefix="texture-studio-effect-") as directory:
            path = Path(directory) / "capture.exr"
            scene.render.filepath = str(path)
            for index, (rotation, priority) in enumerate(rotations):
                axes = np.array(rotation.to_matrix())
                direction = axes[:, 2]
                camera_object.rotation_euler = rotation.to_euler()
                camera_object.location = Vector(center + direction * span * 2)
                if bpy.ops.render.render(write_still=True, scene=scene.name) != {'FINISHED'}:
                    raise RuntimeError("Eevee could not render the effect capture.")
                frame = bpy.data.images.load(str(path), check_existing=False)
                try:
                    pixels = np.empty(len(frame.pixels), dtype=np.float32)
                    frame.pixels.foreach_get(pixels)
                    pixels = pixels.reshape(CAPTURE_SIZE, CAPTURE_SIZE, 4)
                finally:
                    bpy.data.images.remove(frame)
                local = points @ axes
                x, y = np.floor((local[:, :2] / span + .5) * CAPTURE_SIZE).astype(int).T
                observed = pixels[y, x]
                depth = span * 2 - local[:, 2]
                visible = (observed[:, 2] > .95) & (observed[:, 3] > .95)
                visible &= np.abs(observed[:, 1] - depth) < (span / CAPTURE_SIZE) * 1.8
                contribution = visible * np.maximum(0, normals @ direction)**6 * priority
                totals += contribution * observed[:, 0]
                weights += contribution
                manager.progress_update(index + 1)

        values = _complete_mask(covered, points, normals, totals, weights)
        name = f"{source.name} · {effect.label} · UV"
        image = bpy.data.images.new(name, SIZE, SIZE, alpha=False)
        image.colorspace_settings.name = "Non-Color"
        rgba = np.ones((SIZE, SIZE, 4), dtype=np.float32)
        rgba[:, :, :3] = values[:, :, None]
        image.pixels.foreach_set(rgba.ravel())
        image.update()
        image.pack()
        success = True
        return image, uv.name
    finally:
        manager.progress_end()
        for obj in objects:
            bpy.data.objects.remove(obj, do_unlink=True)
        for mesh in meshes:
            bpy.data.meshes.remove(mesh)
        bpy.data.scenes.remove(scene)
        if camera is not None:
            bpy.data.cameras.remove(camera)
        for material in materials:
            bpy.data.materials.remove(material)
        if image is not None and not success:
            bpy.data.images.remove(image)
