# Steps forward from the player's eyes until something solid is ahead, at most 5 blocks.
scoreboard players remove #steps mobnet.tmp 1
execute if score #steps mobnet.tmp matches 1.. positioned ^ ^ ^0.25 if block ~ ~ ~ #mobnet:passable run return run function mobnet:release/ray
scoreboard players set #fall mobnet.tmp 24
execute positioned ^ ^ ^-0.4 run function mobnet:release/fall
