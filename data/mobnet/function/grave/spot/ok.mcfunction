# 1 if a grave can stand in this block: room for it and above it (no lava or water),
# and solid ground under it that isn't lava, water, fire or magma.
# One condition on purpose: outside the world a block test errors instead of failing, which
# would skip a `return fail` line and wrongly pass.
execute if block ~ ~ ~ #mobnet:grave_space if block ~ ~1 ~ #mobnet:grave_space unless block ~ ~-1 ~ #mobnet:grave_space unless block ~ ~-1 ~ #mobnet:grave_bad_floor unless block ~ ~-1 ~ minecraft:void_air run return 1
return fail
