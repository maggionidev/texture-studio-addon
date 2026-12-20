# SPDX-License-Identifier: GPL-3.0-or-later
"""Bake a Base Color proof without changing the source shader."""

import bpy

from . import layers, materials


LAST_PROOF = "texture_studio_bake_proof"
RESOLUTIONS = tuple((str(size), str(size), f"{size} × {size} pixels")
                    for size in (64, 128, 256, 512, 1024, 2048))


def _prepare_material(material, group, image):
    graph = material.node_tree
    color = graph.nodes[group.name].inputs["Base Color"]
    emission = graph.nodes.new('ShaderNodeEmission')
    if color.is_linked:
        graph.links.new(color.links[0].from_socket, emission.inputs["Color"])
    else:
        emission.inputs["Color"].default_value = color.default_value
    output = graph.get_output_node('CYCLES')
    if output is None:
        raise ValueError("The material needs a Cycles output for the proof.")
    graph.links.new(emission.outputs[0], output.inputs["Surface"])
    target = graph.nodes.new('ShaderNodeTexImage')
    target.image = image
    target.select = True
    graph.nodes.active = target


def proof(context, resolution):
    from . import stack_cache

    stack_cache.restore_live()
    obj = context.object
    if not bpy.app.build_options.cycles:
        raise ValueError("Cycles is required for the bake proof.")
    if not materials.can_edit(obj) or not materials.is_managed(obj.active_material):
        raise ValueError("Select a mesh with a Maggioni Texture Studio material in Object Mode.")
    if not any(uv.active_render for uv in obj.data.uv_layers):
        raise ValueError("Mark a UV map for rendering before baking the proof.")
    material = obj.active_material
    shader, _, conflict = layers.inspect(material)
    if conflict:
        raise ValueError(conflict)
    mesh = scratch_material = scene = sample = image = None
    success = False
    try:
        context.view_layer.update()
        depsgraph = context.evaluated_depsgraph_get()
        evaluated = obj.evaluated_get(depsgraph)
        transform = evaluated.matrix_world.copy()
        mesh = bpy.data.meshes.new_from_object(evaluated, preserve_all_data_layers=True, depsgraph=depsgraph)
        if not mesh.polygons or not any(uv.active_render for uv in mesh.uv_layers):
            raise ValueError("The bake proof needs faces and a UV map marked for rendering.")
        if any(face.material_index != obj.active_material_index for face in mesh.polygons):
            raise ValueError("The bake proof requires every face to use the active material.")

        image = bpy.data.images.new(f"{material.name} · Base Color Proof", resolution, resolution, alpha=True)
        scratch_material = material.copy()
        _prepare_material(scratch_material, shader, image)
        mesh.materials.clear()
        mesh.materials.append(scratch_material)
        for face in mesh.polygons:
            face.material_index = 0
        scene = bpy.data.scenes.new("Maggioni Texture Studio Bake")
        scene.render.engine = 'CYCLES'
        scene.cycles.device = 'CPU'
        scene.cycles.samples = 1
        sample = bpy.data.objects.new("Maggioni Texture Studio Sample", mesh)
        sample.matrix_world = transform
        scene.collection.objects.link(sample)
        view_layer = scene.view_layers[0]
        view_layer.objects.active = sample
        sample.select_set(True, view_layer=view_layer)
        with context.temp_override(scene=scene, view_layer=view_layer, object=sample, active_object=sample,
                                   selected_objects=[sample], selected_editable_objects=[sample]):
            if bpy.ops.object.bake(type='EMIT', target='IMAGE_TEXTURES', margin=4) != {'FINISHED'}:
                raise RuntimeError("Cycles could not bake the proof.")
        image.pack()
        image.use_fake_user = True
        material[LAST_PROOF] = image
        success = True
        return image
    finally:
        if sample is not None:
            bpy.data.objects.remove(sample, do_unlink=True)
        if scene is not None:
            bpy.data.scenes.remove(scene)
        if mesh is not None:
            bpy.data.meshes.remove(mesh)
        if scratch_material is not None:
            bpy.data.materials.remove(scratch_material)
        if image is not None and not success:
            bpy.data.images.remove(image)


class TEXTURE_STUDIO_OT_bake_proof(bpy.types.Operator):
    bl_idname = "texture_studio.bake_proof"
    bl_label = "Bake Base Color Proof"
    bl_description = "Bake the active material's Base Color into a packed image"
    bl_options = {'UNDO'}

    resolution: bpy.props.EnumProperty(
        name="Resolution",
        description="Set the width and height of the texture in pixels.", items=RESOLUTIONS, default='2048',
    )

    @classmethod
    def poll(cls, context):
        obj = context.object
        return materials.can_edit(obj) and materials.is_managed(obj.active_material)

    def invoke(self, context, event):
        return context.window_manager.invoke_props_dialog(self)

    def execute(self, context):
        try:
            image = proof(context, int(self.resolution))
        except (ValueError, RuntimeError) as error:
            self.report({'WARNING'}, str(error))
            return {'CANCELLED'}
        self.report({'INFO'}, f"Packed image: {image.name}")
        return {'FINISHED'}
