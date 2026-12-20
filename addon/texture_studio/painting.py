# SPDX-License-Identifier: GPL-3.0-or-later

import bpy
from bpy.app.handlers import persistent

from . import blends


IMAGE_NODE = "Texture Studio Paint Image"
UV_NODE = "Texture Studio Paint UV"
PAINT_IMAGE = "texture_studio_paint_image"
MASK_ERASER = "MASK_ERASER"
PAINT_CHANNEL = "texture_studio_paint_channel"
RESOLUTIONS = tuple((str(size), str(size), "") for size in (256, 512, 1024, 2048))


def image_node(layer):
    if layer is not None and layer.node_tree is not None:
        node = layer.node_tree.nodes.get(IMAGE_NODE)
        if node is not None and node.type == 'TEX_IMAGE' and node.image and node.image.get(PAINT_IMAGE):
            return node
    return None


def channel(layer):
    texture = image_node(layer)
    return texture.get(PAINT_CHANNEL, "Base Color") if texture else None


def new_image(name, resolution, *, mask=False, data=False):
    image = bpy.data.images.new(name, resolution, resolution, alpha=True)
    image[PAINT_IMAGE] = "MASK" if mask else True
    image.generated_color = (0, 0, 0, 1 if mask else 0)
    image.alpha_mode = 'STRAIGHT'
    image.colorspace_settings.name = 'Non-Color' if mask or data else 'sRGB'
    return image


def uv_name(texture):
    vector = texture.inputs["Vector"]
    origin = vector.links[0].from_node if vector.is_linked else None
    return origin.uv_map if origin and origin.type == 'UVMAP' else ""


def _paint_value(tree, texture, channel, maximum, y):
    color = texture.outputs["Color"]
    if maximum is None:
        return color
    luminance = tree.nodes.new('ShaderNodeRGBToBW')
    luminance.location = (-430, y)
    tree.links.new(color, luminance.inputs[0])
    output = luminance.outputs[0]
    if maximum > 1.0:
        # Reuse the layer's strength input as the scale of the painted map.
        controls = next(node for node in tree.nodes if node.type == 'GROUP_INPUT')
        scale = tree.nodes.new('ShaderNodeMath')
        scale.operation = 'MULTIPLY'
        scale.location = (-230, y - 130)
        tree.links.new(output, scale.inputs[0])
        tree.links.new(controls.outputs[channel], scale.inputs[1])
        output = scale.outputs[0]
    output.node[blends.SCALAR_SOURCE] = channel
    return output


def make_template(fill, resolution, uv_name, channel, maximum):
    tree = fill.copy()
    tree.name = "Maggioni Texture Studio Paint"
    del tree[blends.DEFAULT_TEMPLATE]
    image = None
    try:
        image = new_image(f"Paint Layer · {channel}", resolution,
                          data=channel not in {"Base Color", "Emission"})
        texture = tree.nodes.new('ShaderNodeTexImage')
        texture.name = IMAGE_NODE
        texture.label = "Maggioni Texture Studio Paint Image"
        texture[PAINT_CHANNEL] = channel
        texture.image = image
        texture.location = (-690, 530)
        uv = tree.nodes.new('ShaderNodeUVMap')
        uv.name = UV_NODE
        uv.label = "Maggioni Texture Studio Paint UV"
        uv.uv_map = uv_name
        uv.location = (-910, 530)
        tree.links.new(uv.outputs["UV"], texture.inputs["Vector"])

        mix = next(node for node in tree.nodes if node.get(blends.CHANNEL) == channel)
        inputs = {socket.name: socket for socket in mix.inputs if socket.enabled}
        weight = tree.nodes.new('ShaderNodeMath')
        weight.operation = 'MULTIPLY'
        weight.location = (-155, 530)
        tree.links.new(inputs["Factor"].links[0].from_socket, weight.inputs[0])
        tree.links.new(texture.outputs["Alpha"], weight.inputs[1])
        tree.links.new(weight.outputs[0], inputs["Factor"])

        target = inputs["B"]
        if channel == "Normal":
            controls = next(node for node in tree.nodes if node.type == 'GROUP_INPUT')
            target = next(link.to_socket for link in controls.outputs[channel].links
                          if link.to_node.parent == mix.parent)
        tree.links.new(_paint_value(tree, texture, channel, maximum, 520), target)
        return tree
    except Exception:
        bpy.data.node_groups.remove(tree)
        if image is not None:
            bpy.data.images.remove(image)
        raise


def duplicate(tree):
    copied = tree.copy()
    texture = copied.nodes[IMAGE_NODE]
    texture.image = duplicate_image(texture.image)
    return copied


def duplicate_image(source):
    copied_image = source.copy()
    # Image.copy() may read the packed source instead of the edited pixel buffer.
    if source.is_dirty or not source.packed_file:
        from array import array

        pixels = array('f', [0.0]) * len(source.pixels)
        source.pixels.foreach_get(pixels)
        copied_image.pixels.foreach_set(pixels)
        copied_image.update()
        copied_image.pack()
    return copied_image


def pack(image):
    if image.source == 'GENERATED' and not image.is_dirty and not image.packed_file:
        # Blender skips clean generated buffers during packing.
        image.pixels[0] = image.pixels[0]
    if image.is_dirty or not image.packed_file:
        image.pack()
        if not image.packed_file:
            raise RuntimeError(f"Could not pack {image.name}.")


@persistent
def pack_on_save(_filepath):
    for image in bpy.data.images:
        if image.users and image.get(PAINT_IMAGE):
            try:
                pack(image)
            except RuntimeError as error:
                print(f"Maggioni Texture Studio could not pack {image.name}: {error}")


def can_paint_mesh(obj):
    # Material paint projects onto each visible face's material paint slot.
    return all(face.material_index == obj.active_material_index for face in obj.data.polygons)


def select_target(context, material, stack, texture):
    if texture is None or stack is None:
        return False
    obj = context.object
    if obj is None or obj.active_material != material or not can_paint_mesh(obj):
        return False
    uv = obj.data.uv_layers.get(uv_name(texture))
    if uv is None or (texture.get(PAINT_CHANNEL) == "Normal" and not uv.active_render):
        return False
    index = next((i for i, image in enumerate(material.texture_paint_images)
                  if image == texture.image), None)
    if index is None:
        return False
    # Blender rebuilds paint slots from the active nodes after shader updates.
    group = next((node for node in stack.node_tree.nodes
                  if node.type == 'GROUP' and node.node_tree == texture.id_data), None)
    if group is None:
        return False
    material.node_tree.nodes.active = stack
    stack.node_tree.nodes.active = group
    group.node_tree.nodes.active = texture
    context.tool_settings.image_paint.mode = 'MATERIAL'
    material.paint_active_slot = index
    return True


def paint_editors(screen):
    if screen is not None:
        for area in screen.areas:
            if area.type == 'IMAGE_EDITOR':
                editor = area.spaces.active
                if editor.mode == 'PAINT' and editor.image and editor.image.get(PAINT_IMAGE):
                    yield editor


def selection_changed(material, context, stack, targets, editors):
    obj = context.object
    native = material.texture_paint_images
    current = native[material.paint_active_slot] if material.paint_active_slot < len(native) else None
    if obj.mode != 'TEXTURE_PAINT' and editors:
        current = editors[0].image
    preferred = current.get(PAINT_IMAGE) if current else None
    texture = next((target for target in targets if target.image == current), None)
    if texture is None and targets:
        texture = next((target for target in targets if target.image.get(PAINT_IMAGE) == preferred), targets[0])
    if obj.mode == 'TEXTURE_PAINT' and not select_target(context, material, stack, texture):
        bpy.ops.object.mode_set(mode='OBJECT')
    for editor in editors:
        if texture:
            editor.image = texture.image
        else:
            editor.mode = 'VIEW'
