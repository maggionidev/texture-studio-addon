# SPDX-License-Identifier: GPL-3.0-or-later
"""Bake native PBR socket values in a disposable Blender process."""

from pathlib import Path
import sys

import bpy


def bake(folder, scene_name, uv_name, size):
    with bpy.data.libraries.load(str(folder / "input.blend")) as (_, target):
        target.scenes = [scene_name]
    scene, = target.scenes
    view_layer = scene.view_layers[0]
    obj, = scene.objects
    view_layer.objects.active = obj
    obj.select_set(True, view_layer=view_layer)
    scene.render.engine = 'CYCLES'
    scene.cycles.device = 'CPU'
    scene.cycles.samples = 1

    graph = obj.active_material.node_tree
    source = graph.nodes["Prefix Source"]
    emission = graph.nodes.new('ShaderNodeEmission')
    output = graph.nodes.new('ShaderNodeOutputMaterial')
    graph.links.new(emission.outputs[0], output.inputs["Surface"])
    texture = graph.nodes.new('ShaderNodeTexImage')
    graph.nodes.active = texture
    texture.select = True
    images = set()
    with bpy.context.temp_override(scene=scene, view_layer=view_layer, object=obj, active_object=obj,
                                   selected_objects=[obj], selected_editable_objects=[obj]):
        for socket in source.outputs:
            image = bpy.data.images.new(socket.name, size, size, alpha=False, float_buffer=True, is_data=True)
            texture.image = image
            graph.links.new(socket, emission.inputs["Color"])
            if bpy.ops.object.bake(type='EMIT', target='IMAGE_TEXTURES', margin=4, uv_layer=uv_name) != {'FINISHED'}:
                raise RuntimeError(f"Could not bake {socket.name}.")
            image.pack()
            texture.image = None
            images.add(image)
    bpy.data.libraries.write(str(folder / "images.blend"), images, fake_user=True, compress=True)


if __name__ == "__main__":
    arguments = sys.argv[sys.argv.index("--") + 1:]
    bake(Path(arguments[0]), arguments[1], arguments[2], int(arguments[3]))
