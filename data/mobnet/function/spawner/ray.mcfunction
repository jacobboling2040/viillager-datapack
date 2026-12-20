execute if block ~ ~ ~ minecraft:spawner run return run function mobnet:spawner/set with storage mobnet:tmp spawner
scoreboard players add #steps mobnet.tmp 1
execute if score #steps mobnet.tmp matches ..70 positioned ^ ^ ^0.1 run function mobnet:spawner/ray
