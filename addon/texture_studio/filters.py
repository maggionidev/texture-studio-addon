# SPDX-License-Identifier: GPL-3.0-or-later

"""Native adjustments of the composed channel directly below a layer."""

from . import blends

KIND = "texture_studio_filter"
TARGET = "texture_studio_filter_channel"
RAMP = "Filter Color Ramp"
COLOR_CHANNELS = ("Base Color", "Emission")
CHANNELS = (*COLOR_CHANNELS, "Roughness", "Metallic", "Height", "AO", "Alpha")
ITEMS = (
    ('TONE', "Brightness / Contrast", "Adjust brightness and contrast"),
    ('SATURATION', "Saturation", "Adjust color saturation"),
    ('INVERT', "Invert", "Invert the channel"),
    ('RAMP', "Color Ramp", "Map luminance to the colors of a ramp"),
    ('REMAP', "Remap", "Remap the input range to an output range"),
    ('THRESHOLD', "Threshold", "Apply a threshold with optional edge softness"),
)
CONTROLS = {
    'TONE': (("Brightness", 0, -1, 1), ("Contrast", 0, -1, 1)),
    'SATURATION': (("Saturation", 1, 0, 2),),
    'REMAP': (("From Min", 0, 0, 1), ("From Max", 1, 0, 1),
              ("To Min", 0, 0, 1), ("To Max", 1, 0, 1)),
    'THRESHOLD': (("Threshold", .5, 0, 1), ("Softness", 0, 0, .5)),
}


CONTROL_DESCRIPTIONS = {
    "Brightness": "Lighten or darken the channel",
    "Contrast": "Increase or reduce the difference between low and high values",
    "Saturation": "Control the intensity of the colors",
    "From Min": "Set the low end of the input range",
    "From Max": "Set the high end of the input range",
    "To Min": "Set the output for the lowest input value",
    "To Max": "Set the output for the highest input value",
    "Threshold": "Set the value that separates the lower and upper output",
    "Softness": "Smooth the transition around the threshold",
}


def kind(layer):
    return layer.node_tree.get(KIND) if layer and layer.node_tree else None


def supports(selected, channel):
    return (selected in {item[0] for item in ITEMS} and channel in CHANNELS
            and (channel in COLOR_CHANNELS or selected not in {'SATURATION', 'RAMP'}))


def label(selected):
    return next(name for key, name, _ in ITEMS if key == selected)


def _add(nodes, links, node_type, location, **inputs):
    node = nodes.new(node_type)
    node.location = location
    for name, origin in inputs.items():
        links(origin, node.inputs[name])
    return node


def _math(nodes, link, operation, left, right, location):
    node = nodes.new('ShaderNodeMath')
    node.operation = operation
    node.location = location
    link(left, node.inputs[0])
    if isinstance(right, (int, float)):
        node.inputs[1].default_value = right
    else:
        link(right, node.inputs[1])
    return node.outputs[0]


def _range(nodes, link, value, bounds, *, color=False, smooth=False):
    node = nodes.new('ShaderNodeMapRange')
    node.location = (100, 540)
    node.data_type = 'FLOAT_VECTOR' if color else 'FLOAT'
    node.interpolation_type = 'SMOOTHSTEP' if smooth else 'LINEAR'
    node.clamp = True
    sockets = {socket.name: socket for socket in node.inputs if socket.enabled}
    link(value, sockets["Vector" if color else "Value"])
    for name, source in zip(("From Min", "From Max", "To Min", "To Max"), bounds):
        link(source, sockets[name])
    return next(socket for socket in node.outputs if socket.enabled)


def _threshold(nodes, link, value, threshold, softness):
    hard = _math(nodes, link, 'GREATER_THAN', value, threshold, (110, 750))
    low = _math(nodes, link, 'SUBTRACT', threshold, softness, (-140, 610))
    high = _math(nodes, link, 'ADD', threshold, softness, (-140, 450))
    soft = _range(nodes, link, value, (low, high), smooth=True)
    enabled = _math(nodes, link, 'GREATER_THAN', softness, 0, (110, 365))
    mix = nodes.new('ShaderNodeMix')
    mix.location = (315, 565)
    for origin, name in ((enabled, "Factor"), (hard, "A"), (soft, "B")):
        target = next(socket for socket in mix.inputs if socket.enabled and socket.name == name)
        link(origin, target)
    return next(socket for socket in mix.outputs if socket.enabled)


def make_template(template, selected, channel):
    if not supports(selected, channel):
        raise ValueError("This filter is unavailable for the selected channel.")
    tree = template.copy()
    tree.name = f"Maggioni Texture Studio Filter · {label(selected)}"
    tree[KIND], tree[TARGET] = selected, channel
    del tree[blends.DEFAULT_TEMPLATE]
    tree.interface.items_tree["Use Base Color"].default_value = channel == "Base Color"
    tree.interface.items_tree[f"Use {channel}"].default_value = True
    for name, default, minimum, maximum in CONTROLS.get(selected, ()):
        socket = tree.interface.new_socket(
            name, in_out='INPUT', socket_type='NodeSocketFloat', description=CONTROL_DESCRIPTIONS[name],
        )
        socket.default_value, socket.min_value, socket.max_value = default, minimum, maximum
    source = next(node for node in tree.nodes if node.type == 'GROUP_INPUT')
    nodes, link = tree.nodes, tree.links.new
    value = source.outputs[f"Under {channel}"]
    color = channel in COLOR_CHANNELS
    if selected == 'TONE':
        result = _add(nodes, link, 'ShaderNodeBrightContrast', (-140, 540),
                      Color=value, Bright=source.outputs["Brightness"],
                      Contrast=source.outputs["Contrast"]).outputs["Color"]
        if not color:
            result = _add(nodes, link, 'ShaderNodeClamp', (95, 540), Value=result).outputs["Result"]
    elif selected == 'SATURATION':
        result = _add(nodes, link, 'ShaderNodeHueSaturation', (-140, 540),
                      Color=value, Saturation=source.outputs["Saturation"]).outputs["Color"]
    elif selected == 'INVERT':
        result = _add(nodes, link, 'ShaderNodeInvert', (-140, 540), Color=value).outputs["Color"]
    elif selected == 'REMAP':
        bounds = (source.outputs[name] for name, *_ in CONTROLS[selected])
        result = _range(nodes, link, value, bounds, color=color)
    else:
        if color:
            value = _add(nodes, link, 'ShaderNodeRGBToBW', (-405, 540), Color=value).outputs[0]
        if selected == 'RAMP':
            ramp = _add(nodes, link, 'ShaderNodeValToRGB', (-140, 540), Fac=value)
            ramp.name = RAMP
            result = ramp.outputs["Color"]
        else:
            result = _threshold(nodes, link, value, source.outputs["Threshold"], source.outputs["Softness"])
    for edge in tuple(source.outputs[channel].links):
        link(result, edge.to_socket)
    return tree