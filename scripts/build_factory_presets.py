# SPDX-License-Identifier: GPL-3.0-or-later

"""Build native Blender assets with sphere previews in a graphical test profile."""

from pathlib import Path
import sys
import traceback
from uuid import NAMESPACE_URL, uuid5

import bpy

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "addon"))
from texture_studio import layers, library, masks, materials, procedural, register


# Colors are linear RGB. Mapping stretches along the length of wood and brushed metal.
MATERIALS = (
    ("walnut", "Walnut", "Wood", 'NOISE', 6, (2.6, 2.6, .12), 2.2,
     (.035, .012, .004), (.33, .13, .038), .43, 0, .024, None),
    ("concrete", "Cast Concrete", "Mineral", 'NOISE', 21, (1, 1, 1), 1.6,
     (.13, .123, .105), (.48, .46, .42), .79, 0, .044, ('VORONOI', 58, .24)),
    ("plastic", "Molded Plastic", "Polymer", 'NOISE', 48, (1, 1, 1), .9,
     (.009, .047, .15), (.025, .15, .39), .29, 0, .005, None),
    ("rubber", "Textured Rubber", "Polymer", 'NOISE', 87, (1, 1, 1), 1.5,
     (.007, .009, .01), (.045, .052, .06), .74, 0, .022, None),
    ("brushed", "Brushed Metal", "Metal", 'NOISE', 52, (3.2, 1.3, .07), 2.4,
     (.20, .23, .27), (.69, .73, .79), .34, .98, .012, None),
    ("painted", "Painted Metal", "Metal", 'NOISE', 31, (1, 1, 1), .9,
     (.26, .012, .022), (.46, .038, .055), .32, .38, .008, None),
    ("polished", "Polished Metal", "Metal", 'NOISE', 12, (1, 1, 1), .85,
     (.60, .64, .69), (.80, .83, .87), .11, 1, 0, None),
    ("rust", "Rust", "Mineral", 'NOISE', 14, (1, 1, 1), 2.0,
     (.08, .017, .004), (.58, .17, .035), .84, .05, .051, ('VORONOI', 41, .25)),
    ("stone", "Granite", "Mineral", 'VORONOI', 29, (1, 1, 1), 2.3,
     (.045, .053, .067), (.53, .54, .57), .62, 0, .027, ('NOISE', 44, .38)),
    ("fabric", "Woven Fabric", "Fabric", 'WAVE', 15, (1, 1, 1), 1.45,
     (.052, .024, .01), (.54, .35, .18), .88, 0, .034, ('WAVE', 15, .65)),
)
EFFECTS = (
    ("dust", "Dust", 'DUST', .48, 44),
    ("dirt", "Dirt", 'DIRT', .47, 12),
    ("scratches", "Scratches", 'SCRATCHES', .39, 23),
)


def material_asset(recipe):
    slug, title, category, pattern, scale, mapping, contrast, low, high, roughness, metal, relief, secondary = recipe
    material = materials.new_managed_material(f"Factory source - {slug}")
    layer = layers.edit(material, 'ADD')
    layer.label = title
    source = procedural.add(layer, layer[layers.LAYER_ID], pattern)
    tree = source.node_tree
    tree.nodes["Pattern"].inputs["Scale"].default_value = scale
    tree.nodes["Mapping"].inputs["Scale"].default_value = mapping
    tree.nodes["Contrast"].inputs[1].default_value = contrast
    ramp = tree.nodes["Color Ramp"].color_ramp
    ramp.elements[0].position = .14
    ramp.elements[1].position = .84
    ramp.elements[0].color = (*low, 1)
    ramp.elements[1].color = (*high, 1)
    if secondary:
        second_pattern, second_scale, factor = secondary
        procedural.set_pattern(tree, second_pattern, second=True)
        second = tree.nodes[procedural.SECOND_PATTERN]
        second.inputs["Scale"].default_value = second_scale
        procedural.set_combination(tree, 'MULTIPLY' if pattern == 'WAVE' else 'MIX')
        procedural.mix_inputs(tree)["Factor"].default_value = factor
        if pattern == 'WAVE':
            tree.nodes["Pattern"].bands_direction = 'X'
            second.bands_direction = 'Y'
    for name, value in (("Roughness", roughness), ("Metallic", metal)):
        layer.inputs[name].default_value = value
        layers.set_channel_enabled(material, name, True)
    if relief:
        tree.nodes["Relief"].inputs[1].default_value = relief
        layers.set_channel_enabled(material, "Height", True)
        procedural.set_relief(source, layer, True)
        source[procedural.AUTO_HEIGHT] = True
    return slug, title, 'MATERIAL', category, material


def effect_asset(recipe):
    slug, title, effect, coverage, scale = recipe
    material = materials.new_managed_material(f"Factory source - {slug}")
    materials.editable_group(material).inputs["Base Color"].default_value = (0, 0, 0, 1)
    layer = layers.edit(material, 'ADD')
    layer.inputs["Base Color"].default_value = (1, 1, 1, 1)
    mask = masks.add(layer, layer[layers.LAYER_ID], effect)
    mask.label = title
    controls = masks.effect_node(mask, "A", effect).inputs
    controls["Coverage"].default_value = coverage
    controls["Scale"].default_value = scale
    return slug, title, 'MASK', "Effects", material


def build(destination):
    for make, recipes in ((material_asset, MATERIALS), (effect_asset, EFFECTS)):
        for recipe in recipes:
            before = library._datablocks()
            try:
                slug, title, kind, category, material = make(recipe)
                asset = library._snapshot(material, title, kind, category)
                asset.name = title
                asset.asset_data.tags.new(library.FACTORY_TAG)
                asset.asset_generate_preview()
                yield
                while bpy.app.is_job_running('RENDER_PREVIEW'):
                    yield
                if asset.preview is None or min(asset.preview.image_size) < 64:
                    raise RuntimeError(f"Could not generate the {title} preview.")
                key = uuid5(NAMESPACE_URL, f"texture-studio/starter-presets/{kind}/{slug}").hex
                folder = destination / library.FOLDERS[kind]
                folder.mkdir(parents=True, exist_ok=True)
                path = folder / f"{key}--{title}.blend"
                library._write(asset, title, target=path)
                print(f"BUILT {kind} {title}", flush=True)
            finally:
                library._discard_unused(library._datablocks() - before)


def main():
    if bpy.app.background:
        raise RuntimeError("The graphical Blender session generates asset previews.")
    destination = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    register()
    steps = build(destination)

    def advance():
        try:
            next(steps)
        except StopIteration:
            bpy.ops.wm.quit_blender()
            return None
        except Exception:
            traceback.print_exc()
            import os
            os._exit(1)
        return .1

    bpy.app.timers.register(advance, first_interval=.2)


if __name__ == "__main__":
    main()
