# SPDX-License-Identifier: GPL-3.0-or-later
"""Modal controls for editing a Path Layer on the active mesh."""

from math import cos, pi, sin

import bpy
import gpu
from bpy_extras import view3d_utils
from gpu_extras.batch import batch_for_shader
from mathutils import Vector
from mathutils.bvhtree import BVHTree

from . import layers, materials, path_cache, paths


_draw_handles = set()


_SHAPES = (
    ('FREE', "Free Draw / Edit Points", "Draw or edit the path point by point"),
    ('RECTANGLE', "Rectangle", "Drag opposite corners of a closed rectangular stroke"),
    ('TRIANGLE', "Triangle", "Drag to size a closed triangular stroke"),
    ('STAR', "Star", "Drag to size a closed five-point star stroke"),
    ('CIRCLE', "Circle", "Drag to size a closed circular stroke"),
)


def _shape_outline(shape, start, end):
    left, right = sorted((start.x, end.x))
    bottom, top = sorted((start.y, end.y))
    half_width, half_height = (right - left) / 2, (top - bottom) / 2
    if min(half_width, half_height) < 2:
        return ()
    if shape == 'RECTANGLE':
        return ((left, bottom), (right, bottom), (right, top), (left, top))
    center = Vector((left + half_width, bottom + half_height))
    if shape == 'TRIANGLE':
        return ((center.x, top), (left, bottom), (right, bottom))
    count = 10 if shape == 'STAR' else 32
    if shape == 'CIRCLE':
        half_width = half_height = min(half_width, half_height)
    outline = []
    for index in range(count):
        angle = pi / 2 + 2 * pi * index / count
        radius = 0.42 if shape == 'STAR' and index % 2 else 1
        outline.append((center.x + cos(angle) * half_width * radius,
                        center.y + sin(angle) * half_height * radius))
    return outline


def clear_draw_handlers():
    while _draw_handles:
        bpy.types.SpaceView3D.draw_handler_remove(_draw_handles.pop(), 'WINDOW')


def _active(context):
    obj = context.object
    if not materials.can_edit(obj) or not materials.is_managed(obj.active_material):
        return None
    material = obj.active_material
    _, stack, conflict = layers.inspect(material)
    layer = layers.active(material, stack.node_tree) if stack is not None and not conflict else None
    return layer if paths.is_path(layer) and not layers.merge_locked(layer) else None



class TEXTURE_STUDIO_OT_cache_path(bpy.types.Operator):
    bl_idname = "texture_studio.cache_path"
    bl_label = "Cache Paths"
    bl_description = "Build packed projection data for Paths on a static mesh with unique UVs"
    bl_options = {'UNDO'}

    remove: bpy.props.BoolProperty(options={'HIDDEN', 'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        return not _draw_handles and _active(context) is not None

    def execute(self, context):
        layer = _active(context)
        if self.remove:
            if path_cache.cached(layer):
                path_cache.bind(layer, path_cache.uncached_template(layer))
            layer[path_cache.LIVE] = True
            return {'FINISHED'}
        obj = context.object
        candidates = {}
        try:
            sample_data = path_cache.samples(obj)
            for node in layers.ordered(layer.id_data):
                group = path_cache.ribbon_group(node)
                if (group and group.get(paths.SEGMENT_COUNT) and not path_cache.cached(node)
                        and not layers.merge_locked(node) and not node.inputs["Width"].is_linked
                        and (node == layer or not node.get(path_cache.LIVE))):
                    candidates[node] = path_cache.build(node, obj, sample_data)
            while candidates:
                node = next(iter(candidates))
                path_cache.bind(node, candidates.pop(node))
                if path_cache.LIVE in node:
                    del node[path_cache.LIVE]
        except (RuntimeError, ValueError) as error:
            for candidate in candidates.values():
                paths.discard(candidate)
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_cached_path_width(bpy.types.Operator):
    bl_idname = "texture_studio.cached_path_width"
    bl_label = "Path Width"
    bl_description = "Set the Path width and rebuild its cached projection"
    bl_options = {'UNDO'}

    width: bpy.props.FloatProperty(name="Width", min=.0001, max=100000, precision=4)

    @classmethod
    def poll(cls, context):
        return not _draw_handles and path_cache.cached(_active(context))

    def invoke(self, context, event):
        self.width = _active(context).inputs["Width"].default_value
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        node = _active(context)
        if node.inputs["Width"].default_value == self.width:
            return {'FINISHED'}
        path_cache.bind(node, path_cache.uncached_template(node))
        node.inputs["Width"].default_value = self.width
        try:
            path_cache.bind(node, path_cache.build(node, context.object))
        except (RuntimeError, ValueError) as error:
            self.report({'WARNING'}, f"Width applied with live projection. {error}")
        return {'FINISHED'}


class TEXTURE_STUDIO_OT_add_path(bpy.types.Operator):
    bl_idname = "texture_studio.add_path"
    bl_label = "Add Path"
    bl_description = "Draw a solid stroke on the active mesh using a color and width"
    bl_options = {'UNDO'}

    filepath: bpy.props.StringProperty(subtype='FILE_PATH', options={'HIDDEN', 'SKIP_SAVE'})
    shape: bpy.props.EnumProperty(name="Shape", items=_SHAPES, default='FREE', options={'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        obj = context.object
        return materials.can_edit(obj) and materials.is_managed(obj.active_material)

    def execute(self, context):
        if self.filepath:
            return bpy.ops.texture_studio.add_textured_path(filepath=self.filepath)
        obj = context.object
        try:
            layer = layers.edit(obj.active_material, 'ADD_PATH')
            layer.inputs["Base Color"].default_value = (0.8, 0.12, 0.025, 1.0)
        except (RuntimeError, ValueError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        return {'FINISHED'}

    def invoke(self, context, event):
        result = self.execute(context)
        if result == {'FINISHED'} and bpy.ops.texture_studio.edit_path.poll():
            bpy.ops.texture_studio.edit_path('INVOKE_DEFAULT', shape=self.shape)
        return result


class TEXTURE_STUDIO_OT_edit_path(bpy.types.Operator):
    bl_idname = "texture_studio.edit_path"
    bl_label = "Edit Path"
    bl_description = "Draw a free path or place a preset on the active mesh"
    bl_options = {'UNDO'}

    shape: bpy.props.EnumProperty(name="Shape", items=_SHAPES, default='FREE', options={'SKIP_SAVE'})

    @classmethod
    def poll(cls, context):
        return (not _draw_handles and _active(context) is not None and context.screen is not None
                and any(area.type == 'VIEW_3D' for area in context.screen.areas))

    def invoke(self, context, event):
        self._area = (context.area if context.area and context.area.type == 'VIEW_3D' else
                      max((area for area in context.screen.areas if area.type == 'VIEW_3D'),
                          key=lambda area: area.width * area.height))
        self._region = next(region for region in self._area.regions if region.type == 'WINDOW')
        self._view = self._area.spaces.active.region_3d
        self._workspace = context.workspace
        self._object = context.object
        self._layer = _active(context)
        self._selected = None
        self._shape_origin = None
        self._placing_shape = self.shape != 'FREE'
        self._dragging = False
        self._stroke_drag = None
        self._transform = None
        self._extruding = False
        self._preview_batch = None
        self._preview_width = None
        try:
            paths.validate(self._layer)
            self._points = paths.points(self._layer)
            self._chains = paths.chains(self._layer, self._points)
            self._original = self._snapshot()
            self._history = [self._original]
            self._history_index = 0
            self._surface = BVHTree.FromObject(self._object, context.evaluated_depsgraph_get())
            self._samples = paths.sample_chains(self._points, self._chains, self._surface)
        except (RuntimeError, ValueError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        self._handles = (
            bpy.types.SpaceView3D.draw_handler_add(self._draw_surface, (), 'WINDOW', 'POST_VIEW'),
            bpy.types.SpaceView3D.draw_handler_add(self._draw, (), 'WINDOW', 'POST_PIXEL'),
        )
        _draw_handles.update(self._handles)
        self._set_status()
        context.window_manager.modal_handler_add(self)
        self._area.tag_redraw()
        return {'RUNNING_MODAL'}

    def _set_status(self):
        if self._placing_shape:
            self._workspace.status_text_set(
                "Path · Drag to place a shape on the mesh · Esc to cancel"
            )
            return
        if self._extruding:
            self._workspace.status_text_set("Path · Extrude · Click the mesh to place a branch point · Esc to cancel")
            return
        self._workspace.status_text_set(
            "Path · Click/add or drag point · Shift-click insert · E extrude · C curve · Del delete · G move · S scale"
            " · Ctrl-Z undo · Ctrl-Shift-Z redo · Enter apply · Esc cancel"
        )

    def _screen_point(self, point):
        return view3d_utils.location_3d_to_region_2d(
            self._region, self._view, self._object.matrix_world @ Vector(point[:3]),
        )

    def _draw_surface(self):
        if bpy.context.region != self._region or not any(self._samples):
            return
        width = self._layer.inputs["Width"].default_value
        shader = gpu.shader.from_builtin('UNIFORM_COLOR')
        if self._preview_batch is None or self._preview_width != width:
            triangles = [vertex for run in self._samples
                         for vertex in paths.preview_triangles(run, self._surface, width)]
            self._preview_batch = batch_for_shader(shader, 'TRIS', {"pos": triangles})
            self._preview_width = width
        color = self._layer.inputs["Base Color"].default_value[:3]
        if paths.image_node(self._layer) is not None:
            color = (0.15, 0.64, 0.95)
        depth = gpu.state.depth_test_get()
        blend = gpu.state.blend_get()
        try:
            gpu.state.depth_test_set('LESS_EQUAL')
            gpu.state.blend_set('ALPHA')
            with gpu.matrix.push_pop():
                gpu.matrix.multiply_matrix(self._object.matrix_world)
                shader.bind()
                shader.uniform_float("color", (*color, 0.82))
                self._preview_batch.draw(shader)
        finally:
            gpu.state.blend_set(blend)
            gpu.state.depth_test_set(depth)

    def _draw(self):
        if bpy.context.region != self._region or not self._points:
            return
        shader = gpu.shader.from_builtin('UNIFORM_COLOR')
        lines = []
        for run in self._samples:
            screen = [self._screen_point(position) for position, _ in run]
            lines.extend(point for a, b in zip(screen, screen[1:]) if a is not None and b is not None
                         for point in (a, b))
        shader.bind()
        if lines:
            shader.uniform_float("color", (0.1, 0.76, 1.0, 1))
            batch_for_shader(shader, 'LINES', {"pos": lines}).draw(shader)
        try:
            gpu.state.point_size_set(11.0)
            for index, point in enumerate(self._points):
                position = self._screen_point(point)
                if position is not None:
                    color = (1, 0.58, 0.15, 1) if index == self._selected else (0.84, 0.96, 1, 1)
                    shader.uniform_float("color", color)
                    batch_for_shader(shader, 'POINTS', {"pos": [position]}).draw(shader)
        finally:
            gpu.state.point_size_set(1.0)

    def _hit(self, mouse):
        origin = view3d_utils.region_2d_to_origin_3d(self._region, self._view, mouse)
        direction = view3d_utils.region_2d_to_vector_3d(self._region, self._view, mouse)
        inverse = self._object.matrix_world.inverted_safe()
        location, normal, _, _ = self._surface.ray_cast(
            inverse @ origin, (inverse.to_3x3() @ direction).normalized(),
        )
        return [*location, *normal, False] if location is not None else None

    def _nearest_point(self, mouse, ui_scale):
        closest = (20 * ui_scale, None)
        for index, point in enumerate(self._points):
            position = self._screen_point(point)
            if position is not None and (distance := (mouse - position).length) < closest[0]:
                closest = (distance, index)
        return closest[1]

    def _insertion_slot(self, mouse):
        closest = (float('inf'), self._chains[0], len(self._chains[0]))
        screen = [self._screen_point(point) for point in self._points]
        for chain in self._chains:
            for position, (a, b) in enumerate(zip(chain, chain[1:]), start=1):
                start, end = screen[a], screen[b]
                if start is None or end is None:
                    continue
                delta = end - start
                length_squared = delta.length_squared
                fraction = min(1.0, max(0.0, (mouse - start).dot(delta) / length_squared)) if length_squared else 0
                distance = (mouse - (start + fraction * delta)).length_squared
                if distance < closest[0]:
                    closest = (distance, chain, position)
        return closest[1:]

    def _closed(self, chain):
        return len(chain) > 2 and self._points[chain[0]][:3] == self._points[chain[-1]][:3]

    def _point_slot(self, index):
        chain = next(chain for chain in self._chains if index in chain)
        return chain, chain.index(index)

    def _continuation_slot(self):
        if self._selected is None:
            return self._chains[0], len(self._chains[0])
        chain, position = self._point_slot(self._selected)
        if position == 0 and chain is self._chains[0] and len(chain) > 1 and not self._closed(chain):
            return chain, 0
        return chain, position + 1

    def _insert_point(self, chain, position, point):
        if 0 < position < len(chain):
            point[6] = self._points[chain[position - 1]][6]
        index = position if self._chains == [list(range(len(self._points)))] else len(self._points)
        if index == len(self._points):
            self._points.append(point)
        else:
            self._points.insert(index, point)
            chain[:] = [i + (i >= index) for i in chain]
        chain.insert(position, index)
        self._selected = index
        self._dragging = True
        self._drag_offset = Vector((0, 0))
        self._refresh()

    def _delete_point(self, index):
        self._points.pop(index)
        for chain in self._chains:
            chain[:] = [i - (i > index) for i in chain if i != index]
        used = {i for chain in self._chains if len(chain) > 1 for i in chain}
        remaining = []
        for chain in self._chains:
            if len(chain) > 1 or (chain and chain[0] not in used):
                remaining.append(chain)
                used.update(chain)
        self._chains = remaining or [[]]
        self._selected = None

    def _over_navigation_gizmo(self, context, mouse):
        space = self._area.spaces.active
        if not (space.show_gizmo and space.show_gizmo_navigate):
            return False
        preferences = context.preferences.view
        scale = context.preferences.system.ui_scale
        right, top = self._region.width - 1, self._region.height - 1
        for region in self._area.regions:
            offset_x = region.x - self._region.x
            offset_y = region.y - self._region.y
            if region.type == 'UI' and region.width > 1 and offset_x > self._region.width / 2:
                right = min(right, offset_x)
            if (region.type in {'HEADER', 'TOOL_HEADER'} and region.height > 1
                    and offset_y > self._region.height / 2):
                top = min(top, offset_y)
        from_corner = Vector((right - mouse.x, top - mouse.y)) / scale
        if min(from_corner) < 0:
            return False
        # Blender places the navigation buttons relative to the visible viewport corner.
        axis_center = 10 + preferences.gizmo_size_navigate_v3d / 2
        if preferences.mini_axis_type == 'GIZMO':
            if (from_corner - Vector((axis_center, axis_center))).length <= axis_center - 6:
                return True
            first_button = axis_center * 2.2
        elif preferences.mini_axis_type == 'MINIMAL':
            first_button = 40 + preferences.mini_axis_size * 1.6
        else:
            first_button = 22.5
        return preferences.show_gizmo and any(
            (from_corner - Vector((22.5, first_button + 30 * index))).length <= 14
            for index in range(4)
        )

    def _refresh(self):
        self._samples = paths.sample_chains(self._points, self._chains, self._surface)
        self._preview_batch = None
        self._area.tag_redraw()

    def _snapshot(self):
        return [point.copy() for point in self._points], [chain.copy() for chain in self._chains]

    def _checkpoint(self):
        state = self._snapshot()
        if state == self._history[self._history_index]:
            return
        del self._history[self._history_index + 1:]
        self._history.append(state)
        self._history_index += 1

    def _restore(self, state):
        points, chains = state
        self._points = [point.copy() for point in points]
        self._chains = [chain.copy() for chain in chains]
        self._selected = None
        self._refresh()

    def _step_history(self, redo):
        index = self._history_index + (1 if redo else -1)
        if 0 <= index < len(self._history):
            self._history_index = index
            self._restore(self._history[index])

    def _reproject(self, positions):
        moved = [self._hit(position) for position in positions]
        if all(point is not None for point in moved):
            for point, previous in zip(moved, self._points, strict=True):
                point[6] = previous[6]
            if moved != self._points:
                self._points = moved
                self._refresh()

    def _start_transform(self, key, mouse):
        screen = [self._screen_point(point) for point in self._points]
        if not screen or (key == 'S' and len(screen) < 2) or any(point is None for point in screen):
            return
        if key == 'S' and all(point == screen[0] for point in screen):
            return
        pivot = Vector(tuple((min(point[axis] for point in screen) +
                              max(point[axis] for point in screen)) / 2 for axis in range(2)))
        self._transform = (key, mouse, screen, pivot)
        label = "Scale" if key == 'S' else "Move"
        self._workspace.status_text_set(f"Path · {label} · Click or Enter to confirm · Esc to cancel")

    def _transform_path(self, event, mouse, inside):
        if event.value == 'PRESS':
            if event.type in {'ESC', 'RIGHTMOUSE'}:
                self._restore(self._history[self._history_index])
                self._transform = None
                self._set_status()
            elif event.type in {'RET', 'NUMPAD_ENTER'} or (event.type == 'LEFTMOUSE' and inside):
                self._checkpoint()
                self._transform = None
                self._set_status()
        elif event.type == 'MOUSEMOVE' and inside:
            key, origin, screen, pivot = self._transform
            delta = mouse - origin
            if not delta.length_squared:
                self._restore(self._history[self._history_index])
            elif key == 'G':
                self._reproject([point + delta for point in screen])
            else:
                radius = (origin - pivot).length
                scale = (mouse - pivot).length / radius if radius >= 8 else 1 + delta.x / 64
                self._reproject([pivot + (point - pivot) * max(0.01, scale) for point in screen])
        return {'RUNNING_MODAL'}

    def _commit(self):
        original = self._layer.node_tree
        was_cached = path_cache.cached(self._layer)
        working = path_cache.uncached_template(self._layer) if was_cached else original.copy()
        try:
            layers._rebind_fill(self._layer, working)
            paths.update(self._layer, self._points, self._samples[0], chains_data=self._chains,
                         branch_samples=self._samples[1:])
        except Exception:
            if self._layer.node_tree == working:
                layers._rebind_fill(self._layer, original)
            paths.discard(working)
            raise
        paths.discard(original)
        if not self._layer.get(path_cache.LIVE) and path_cache.ribbon_group(self._layer)[paths.SEGMENT_COUNT]:
            try:
                path_cache.bind(self._layer, path_cache.build(self._layer, self._object))
            except (RuntimeError, ValueError) as error:
                self.report({'WARNING'}, f"Path saved with live projection. {error}")

    def _finish(self):
        for handle in self._handles:
            if handle in _draw_handles:
                _draw_handles.remove(handle)
                bpy.types.SpaceView3D.draw_handler_remove(handle, 'WINDOW')
        self._workspace.status_text_set(None)
        try:
            self._area.tag_redraw()
        except ReferenceError:
            pass

    def cancel(self, context):
        self._finish()

    def modal(self, context, event):
        if context.workspace != self._workspace or context.object != self._object or _active(context) != self._layer:
            self._finish()
            return {'CANCELLED'}
        x, y = event.mouse_x, event.mouse_y
        mouse = Vector((x - self._region.x, y - self._region.y))
        inside = (0 <= mouse.x < self._region.width and 0 <= mouse.y < self._region.height
                  and not any(region.type in {'UI', 'TOOLS', 'HEADER', 'TOOL_HEADER'}
                              and min(region.width, region.height) > 1
                              and region.x <= x < region.x + region.width
                              and region.y <= y < region.y + region.height for region in self._area.regions))
        try:
            return self._handle_event(context, event, mouse, inside)
        except (RuntimeError, ValueError) as error:
            self.report({'WARNING'}, str(error))
            self._finish()
            return {'CANCELLED'}

    def _handle_event(self, context, event, mouse, inside):
        if self._transform is not None:
            return self._transform_path(event, mouse, inside)
        if event.ctrl and event.type == 'Z':
            if (event.value == 'PRESS' and not self._placing_shape and not self._extruding
                    and not self._dragging and self._stroke_drag is None):
                self._step_history(event.shift)
            return {'RUNNING_MODAL'}
        if self._extruding and event.value == 'PRESS' and event.type in {'ESC', 'RIGHTMOUSE'}:
            self._extruding = False
            self._set_status()
            return {'RUNNING_MODAL'}
        if event.type == 'ESC' and event.value == 'PRESS':
            self._finish()
            return {'CANCELLED'}
        if event.type in {'RET', 'NUMPAD_ENTER'} and event.value == 'PRESS':
            if self._placing_shape or self._extruding:
                return {'RUNNING_MODAL'}
            changed = (self._points, self._chains) != self._original or len(self._points) > 1
            if changed:
                self._commit()
            self._finish()
            return {'FINISHED'} if changed else {'CANCELLED'}

        if event.type == 'LEFTMOUSE' and event.value == 'RELEASE' and (self._dragging or self._stroke_drag):
            self._dragging = False
            self._stroke_drag = None
            self._checkpoint()
            return {'RUNNING_MODAL'}
        if not inside:
            if self._shape_origin is not None and event.type == 'LEFTMOUSE' and event.value == 'RELEASE':
                self._shape_origin = None
                self._restore(self._original)
                return {'RUNNING_MODAL'}
            return {'PASS_THROUGH'}
        if (event.type == 'LEFTMOUSE' and self._shape_origin is None
                and self._over_navigation_gizmo(context, mouse)):
            return {'PASS_THROUGH'}
        if self._placing_shape:
            return self._place_shape(event, mouse)
        return self._edit(context, event, mouse)

    def _place_shape(self, event, mouse):
        if event.type == 'LEFTMOUSE' and event.value == 'PRESS':
            if self._hit(mouse) is not None:
                self._shape_origin = mouse
            return {'RUNNING_MODAL'}
        if self._shape_origin is None or event.type not in {'MOUSEMOVE', 'LEFTMOUSE'}:
            return {'PASS_THROUGH'}
        outline = _shape_outline(self.shape, self._shape_origin, mouse)
        projected = [self._hit(point) for point in outline]
        valid = bool(projected) and all(point is not None for point in projected)
        if valid:
            points = [*projected, projected[0].copy()]
            chains = [list(range(len(points)))]
            if (points, chains) != (self._points, self._chains):
                self._points = points
                self._chains = chains
                self._refresh()
        elif (self._points, self._chains) != self._original:
            self._restore(self._original)
        if event.type == 'LEFTMOUSE' and event.value == 'RELEASE':
            self._shape_origin = None
            if valid:
                self._placing_shape = False
                self._checkpoint()
                self._set_status()
            else:
                self.report({'WARNING'}, "Drag a shape whose outline fits on the active mesh.")
        return {'RUNNING_MODAL'}

    def _edit(self, context, event, mouse):
        if self._extruding:
            if event.type == 'LEFTMOUSE' and event.value == 'PRESS':
                point = self._hit(mouse)
                if point is not None and (Vector(point[:3]) - Vector(self._points[self._selected][:3])).length > 1e-7:
                    chain = [self._selected]
                    self._chains.append(chain)
                    self._extruding = False
                    self._insert_point(chain, 1, point)
                    self._set_status()
                return {'RUNNING_MODAL'}
            return {'PASS_THROUGH'} if event.type in {'MOUSEMOVE', 'MIDDLEMOUSE', 'WHEELUPMOUSE', 'WHEELDOWNMOUSE'} else {'RUNNING_MODAL'}
        if (event.type == 'E' and event.value == 'PRESS'
                and not (event.ctrl or event.alt or event.shift or event.oskey)):
            if self._selected is not None and not self._dragging and self._stroke_drag is None:
                if len(self._points) >= paths.MAX_POINTS:
                    self.report({'WARNING'}, f"A path supports up to {paths.MAX_POINTS} control points.")
                else:
                    self._extruding = True
                    self._set_status()
            return {'RUNNING_MODAL'}
        if (event.type in {'G', 'S'} and event.value == 'PRESS'
                and not (event.ctrl or event.alt or event.shift or event.oskey)):
            if not self._dragging and self._stroke_drag is None:
                self._start_transform(event.type, mouse)
            return {'RUNNING_MODAL'}
        if event.type == 'LEFTMOUSE' and event.value == 'PRESS':
            if event.alt and self._points:
                screen = [self._screen_point(point) for point in self._points]
                if all(position is not None for position in screen):
                    self._stroke_drag = (mouse, screen)
                return {'RUNNING_MODAL'}
            nearest = self._nearest_point(mouse, context.preferences.system.ui_scale)
            if nearest is not None and not event.shift:
                self._selected = nearest
                self._dragging = True
                self._drag_offset = self._screen_point(self._points[self._selected]) - mouse
                self._area.tag_redraw()
                return {'RUNNING_MODAL'}
            if (point := self._hit(mouse)) is not None:
                if len(self._points) >= paths.MAX_POINTS:
                    self.report({'WARNING'}, f"A path supports up to {paths.MAX_POINTS} control points.")
                    return {'RUNNING_MODAL'}
                chain, position = self._insertion_slot(mouse) if event.shift else self._continuation_slot()
                self._insert_point(chain, position, point)
            return {'RUNNING_MODAL'}
        if event.type == 'MOUSEMOVE' and self._stroke_drag:
            origin, screen = self._stroke_drag
            delta = mouse - origin
            if delta.length_squared:
                self._reproject([position + delta for position in screen])
            else:
                self._restore(self._history[self._history_index])
            return {'RUNNING_MODAL'}
        if event.type == 'MOUSEMOVE' and self._dragging:
            if (point := self._hit(mouse + self._drag_offset)) is not None:
                point[6] = self._points[self._selected][6]
                for chain in self._chains:
                    if self._closed(chain) and self._selected in (chain[0], chain[-1]):
                        other_end = chain[-1] if self._selected == chain[0] else chain[0]
                        self._points[other_end][:6] = point[:6]
                self._points[self._selected] = point
                self._refresh()
            return {'RUNNING_MODAL'}
        if event.value == 'PRESS' and event.type in {'DEL', 'X', 'C'}:
            if self._dragging or self._stroke_drag is not None:
                return {'RUNNING_MODAL'}
            index = self._nearest_point(mouse, context.preferences.system.ui_scale)
            if index is None:
                index = self._selected
            if index is not None:
                if event.type == 'C':
                    chain, position = self._point_slot(index)
                    if len(chain) < 2:
                        return {'RUNNING_MODAL'}
                    source = chain[min(position, len(chain) - 2)]
                    self._points[source][6] = not self._points[source][6]
                else:
                    self._delete_point(index)
                self._refresh()
                self._checkpoint()
            return {'RUNNING_MODAL'}
        return {'PASS_THROUGH'}
