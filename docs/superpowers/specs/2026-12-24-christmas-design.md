# Christmas decorations and items

**Why:** a craftable Christmas set for the co-op server (Paper on a Raspberry Pi, Java and Bedrock players), ready for 25 December 2026.

**In:** tree, string lights, presents, Santa hat, wreath, stocking, candy cane post, snow globe, nutcracker, gingerbread
block and slab, star toppers in five colours, hot cocoa, eggnog, gingerbread men, candy canes, throwable ornaments, sleigh
harness with a red nose, snowball launcher, reindeer antlers for pets.
**Out (dropped by the user):** all timed events: Santa flyover, advent calendar, snowfall, mobs in Santa hats.

**Rules:** detailed 3D models on Java, a fallback for every item on Bedrock, no per-tick work for things that just stand there.

## Approaches
1. **Models on display entities plus an invisible carrier block (picked).** Java draws the model. Each decoration also sets a
   `light` block, invisible on Java, whose level says what it is; Geyser remaps those block states to 3D Bedrock blocks.
2. Real vanilla blocks on both sides: no Bedrock files needed, but not the detailed look the user asked for.
3. Item frames holding a model: works on both, but Bedrock only gets a flat picture in a frame.

Gingerbread uses `petrified_oak_slab`, which survival players cannot get, so it is a real, solid block without entities.

## Behaviour
- Right-click places (floor or wall), punching takes it back. The tree needs shears. Decorations are not solid.
- Lights: click two points, up to 16 blocks apart. Presents: put stacks in, sneak-click to choose who it is for.
- Clicks and punches arrive through advancements, so an idle decoration costs the server nothing.

Everything generated comes from `tools/build_xmas.py`; the shapes are in `tools/xmas_models.py`.
