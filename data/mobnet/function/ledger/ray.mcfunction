# 0.1-block steps from the eyes, up to 5 blocks, stopping at the first villager or wandering trader
execute positioned ~-0.5 ~-0.5 ~-0.5 as @e[type=#mobnet:traders,dx=0,dy=0,dz=0,sort=nearest,limit=1] at @s run return run function mobnet:ledger/restock
scoreboard players add #steps mobnet.tmp 1
execute if score #steps mobnet.tmp matches ..50 positioned ^ ^ ^0.1 run function mobnet:ledger/ray
