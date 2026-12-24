"""The waystone for Bedrock players, used by tools/build_bedrock.py: a 3D block and a flat icon, both made from the
Java model (tools/draw_waystone.py)."""
import io
import json
from pathlib import Path

import numpy as np
from PIL import Image

from preview_xmas import render
from xmas_bedrock import cubes, geometry

PACK = Path(__file__).resolve().parent.parent / "resourcepack/assets/mobnet"


def add(files, textures, items):
    """Puts it into the pack being built, after the Christmas blocks; returns the block mapping."""
    elements = json.loads((PACK / "models/block/waystone.json").read_text())["elements"]
    sheet = (PACK / "textures/block/waystone.png").read_bytes()
    files["textures/blocks/mobnet/waystone.png"] = sheet
    files["textures/terrain_texture.json"]["texture_data"]["mobnet_waystone"] = {"textures": "textures/blocks/mobnet/waystone"}
    files["models/blocks/mobnet_waystone.geo.json"] = geometry("waystone", [{"name": "all", "pivot": [0, 0, 0], "cubes": cubes(elements, 1, 8)}])

    img = render(elements, (22, -28, 0), 384, tex=np.asarray(Image.open(io.BytesIO(sheet)).convert("RGBA"), float))
    img = img.convert("RGBa").resize((64, 64), Image.Resampling.BOX).convert("RGBA")
    img.putalpha(img.getchannel("A").point(lambda a: 255 if a > 90 else 0))
    buf = io.BytesIO()
    img.save(buf, "PNG")
    files["textures/items/mobnet/waystone.png"] = buf.getvalue()
    textures["mobnet.waystone"] = {"textures": "textures/items/mobnet/waystone"}
    items.setdefault("minecraft:mushroom_stem", []).append({
        "type": "definition", "model": "mobnet:waystone", "bedrock_identifier": "mobnet:waystone", "display_name": "Waystone",
        "bedrock_options": {"icon": "mobnet.waystone", "creative_category": "items"}, "components": {"minecraft:max_stack_size": 64}})

    state = ",".join(f"{side}=false" for side in ("down", "east", "north", "south", "up", "west"))
    return {"minecraft:mushroom_stem": {"name": "mobnet_waystone", "only_override_states": True, "state_overrides": {state: {
        "geometry": "geometry.mobnet.waystone", "display_name": "Waystone", "light_emission": 0, "light_dampening": 0,
        "material_instances": {"*": {"texture": "mobnet_waystone", "render_method": "alpha_test", "ambient_occlusion": False}}}}}}
