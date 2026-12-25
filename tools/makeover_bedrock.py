"""The Femboy Kit and its outfit for Bedrock players, used by tools/build_bedrock.py."""
import io

import numpy as np
from PIL import Image

import build_makeover as K
from preview_xmas import render
from xmas_bedrock import cubes, geometry


def png(img):
    buf = io.BytesIO()
    img.save(buf, "PNG")
    return buf.getvalue()


def add(files, textures, items):
    def item(name, base, label, components, img):
        key = f"mobnet.makeover_{name}"
        files[f"textures/items/mobnet/makeover_{name}.png"] = png(img)
        textures[key] = {"textures": f"textures/items/mobnet/makeover_{name}"}
        items.setdefault(base, []).append({
            "type": "definition", "model": f"mobnet:makeover/{name}", "bedrock_identifier": f"mobnet:makeover_{name}", "display_name": label,
            "bedrock_options": {"icon": key, "display_handheld": False, "creative_category": "items"}, "components": components})

    ears = render(K.cat_ears(), (15, 200, 0), 256, tex=np.asarray(K.swatches(), float)).resize((64, 64), Image.Resampling.NEAREST)
    icons = {**{n: K.picture(rows) for n, rows in K.ICONS.items()}, "cat_ears": ears}
    item("kit", "minecraft:carrot_on_a_stick", "Femboy Kit", {"!minecraft:max_damage": {}, "minecraft:max_stack_size": 16}, icons["kit"])
    for name, (slot, label, _) in K.PIECES.items():
        item(name, K.KEY, label, {"minecraft:max_stack_size": 1, "minecraft:equippable": {"slot": slot}}, icons[name])

    # what it looks like when worn: the ears have their own shape (see the Santa hat in xmas_bedrock.py), the
    # clothes use the game's armor shapes, whose texture layout is the same as Java's
    files["models/entity/mobnet_cat_ears.geo.json"] = ears_shape = geometry("cat_ears", [
        {"name": "head", "pivot": [0, 24, 0], "cubes": cubes(K.cat_ears(), .625, 28)}])
    # cubes() works out texture positions for a 128 pixel sheet, whatever the size of the picture
    assert ears_shape["minecraft:geometry"][0]["description"]["texture_width"] == 128
    for name, img, shape, layer in (("cat_ears", K.swatches(), "geometry.mobnet.cat_ears", "helmet"),
                                    ("hoodie", K.hoodie(), "geometry.humanoid.armor.chestplate", "chest"),
                                    ("skirt", K.skirt(), "geometry.humanoid.armor.leggings", "leg")):
        files[f"textures/entity/mobnet/{name}.png"] = png(img)
        files[f"attachables/mobnet_{name}.json"] = {"format_version": "1.10.0", "minecraft:attachable": {"description": {
            "identifier": f"mobnet:makeover_{name}", "materials": {"default": "armor", "enchanted": "armor_enchanted"},
            "textures": {"default": f"textures/entity/mobnet/{name}", "enchanted": "textures/misc/enchanted_actor_glint"},
            "geometry": {"default": shape}, "scripts": {"parent_setup": f"variable.{layer}_layer_visible = 0.0;"},
            "render_controllers": ["controller.render.armor"]}}}
