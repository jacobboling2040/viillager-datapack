# 0.1-block steps from the eyes to the last open spot before a block, up to 4.5 blocks away
execute positioned ^ ^ ^0.1 unless block ~ ~ ~ #mobnet:passable unless block ~ ~ ~ minecraft:snow positioned ^ ^ ^-0.1 run return run function mobnet:xmas/spot
scoreboard players add #steps mobnet.xid 1
execute if score #steps mobnet.xid matches ..45 positioned ^ ^ ^0.1 run function mobnet:xmas/ray
