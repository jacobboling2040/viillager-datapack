execute unless block ~ ~ ~ #mobnet:passable align xyz run return run function mobnet:ship/placed_at
scoreboard players add #steps mobnet.tmp 1
execute if score #steps mobnet.tmp matches ..70 positioned ^ ^ ^0.1 run function mobnet:ship/placed_ray
