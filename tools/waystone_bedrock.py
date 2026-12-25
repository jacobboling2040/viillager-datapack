"""The waystone and the Storage Heart for Bedrock players, used by tools/build_bedrock.py: 3D blocks and flat icons, made
from the Java models (tools/draw_waystone.py and tools/draw_storage.py)."""
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from preview_xmas import render
from xmas_bedrock import cubes, geometry

PACK = Path(__file__).resolve().parent.parent / "resourcepack/assets/mobnet"


def add(files, textures, items, name="waystone", title="Waystone", block="minecraft:mushroom_stem"):
    """Puts it into the pack being built, after the Christmas blocks; returns the block mapping."""
    elements = json.loads((PACK / f"models/block/{name}.json").read_text())["elements"]
    sheet = (PACK / f"textures/block/{name}.png").read_bytes()
    files[f"textures/blocks/mobnet/{name}.png"] = sheet
    files["textures/terrain_texture.json"]["texture_data"][f"mobnet_{name}"] = {"textures": f"textures/blocks/mobnet/{name}"}
    files[f"models/blocks/mobnet_{name}.geo.json"] = geometry(name, [{"name": "all", "pivot": [0, 0, 0], "cubes": cubes(elements, 1, 8)}])

    img = render(elements, (22, -28, 0), 384, tex=np.asarray(Image.open(io.BytesIO(sheet)).convert("RGBA"), float))
    img = img.convert("RGBa").resize((64, 64), Image.Resampling.BOX).convert("RGBA")
    img.putalpha(img.getchannel("A").point(lambda a: 255 if a > 90 else 0))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    files[f"textures/items/mobnet/{name}.png"] = buf.getvalue()
    textures[f"mobnet.{name}"] = {"textures": f"textures/items/mobnet/{name}"}
    items.setdefault(block, []).append({
        "type": "definition", "model": f"mobnet:{name}", "bedrock_identifier": f"mobnet:{name}", "display_name": title,
        "bedrock_options": {"icon": f"mobnet.{name}", "creative_category": "items"}, "components": {"minecraft:max_stack_size": 64}})

    state = ",".join(f"{side}=false" for side in ("down", "east", "north", "south", "up", "west"))
    return {block: {"name": f"mobnet_{name}", "only_override_states": True, "state_overrides": {state: {
        "geometry": f"geometry.mobnet.{name}", "display_name": title, "light_emission": 0, "light_dampening": 0,
        "material_instances": {"*": {"texture": f"mobnet_{name}", "render_method": "alpha_test", "ambient_occlusion": False}}}}}}
