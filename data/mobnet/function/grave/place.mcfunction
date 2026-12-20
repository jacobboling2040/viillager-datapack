# as the dead player, at the centre of the block they died in: decide where the grave goes
# 1. a normal death: right here
execute if score #void mobnet.tmp matches 0 unless block ~ ~ ~ minecraft:lava unless block ~ ~-1 ~ minecraft:lava run return run function mobnet:grave/make
# 2. lava: the closest spot within 8 blocks where a grave can stand
execute if score #void mobnet.tmp matches 0 if function mobnet:grave/spot/search run return 1
# 3. the void, or lava with nowhere to stand: where the player last stood safely
execute if function mobnet:grave/spot/last_safe run return 1
# 4. the top of this column, if it has any blocks (with a block to stand on if it is lava)
execute positioned over world_surface unless block ~ ~-1 ~ minecraft:void_air if function mobnet:grave/spot/ok run return run function mobnet:grave/make
execute positioned over world_surface unless block ~ ~-1 ~ minecraft:void_air run return run function mobnet:grave/spot/platform
# 5. an empty column over the void: at y 64, on a block
execute positioned ~ 64 ~ run function mobnet:grave/spot/platform
