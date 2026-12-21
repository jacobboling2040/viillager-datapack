# through wood, wool or glass: 40% weaker per wall, and each half block inside costs 2 blocks of reach
execute if score #in mobnet.gun matches 0 run function mobnet:gun/pierce_wall
scoreboard players remove #steps mobnet.gun 4
execute positioned ^ ^ ^0.5 run function mobnet:gun/ray
