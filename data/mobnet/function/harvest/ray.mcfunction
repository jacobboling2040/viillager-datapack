# 0.1-block steps out to 4.5 blocks (block reach); stops at the first ripe crop or solid block
execute if block ~ ~ ~ #mobnet:harvestable if function mobnet:harvest/is_ripe run return run function mobnet:harvest/target
execute unless block ~ ~ ~ #mobnet:passable unless block ~ ~ ~ #mobnet:harvestable run return fail
scoreboard players add #steps mobnet.tmp 1
execute if score #steps mobnet.tmp matches ..45 positioned ^ ^ ^0.1 run function mobnet:harvest/ray
