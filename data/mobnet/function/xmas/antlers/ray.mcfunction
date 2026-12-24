# 0.1-block steps from the eyes, up to 5 blocks, to the first dog or cat
execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[type=#mobnet:antler_pets,dx=0,dy=0,dz=0,sort=nearest,limit=1] at @s run return run function mobnet:xmas/antlers/pet
scoreboard players add #steps mobnet.xid 1
execute if score #steps mobnet.xid matches ..50 positioned ^ ^ ^0.1 run function mobnet:xmas/antlers/ray
