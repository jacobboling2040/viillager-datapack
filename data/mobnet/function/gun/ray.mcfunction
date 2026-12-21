# the bullet, half a block at a time. A target is hit if its hitbox is within 1/8 block of this
# point: it must touch both one-block boxes, which only overlap there.
execute positioned ~-0.125 ~-0.125 ~-0.125 as @e[type=!#mobnet:bulletproof,tag=!mobnet.shooter,dx=0,dy=0,dz=0] unless entity @s[gamemode=spectator] positioned ~-0.75 ~-0.75 ~-0.75 if entity @s[dx=0,dy=0,dz=0] positioned ~0.875 ~0.875 ~0.875 run function mobnet:gun/hit
execute if score #hit mobnet.gun matches 1 run return 1
scoreboard players remove #steps mobnet.gun 1
execute if score #steps mobnet.gun matches ..0 run return 0
scoreboard players remove #trace mobnet.gun 1
execute if score #trace mobnet.gun matches ..0 run function mobnet:gun/trace
execute if block ~ ~ ~ #mobnet:bullet_passes run scoreboard players set #in mobnet.gun 0
execute if block ~ ~ ~ #mobnet:bullet_passes positioned ^ ^ ^0.5 run return run function mobnet:gun/ray
execute if block ~ ~ ~ #mobnet:bullet_pierces run return run function mobnet:gun/pierce
particle minecraft:smoke ~ ~ ~ 0.05 0.05 0.05 0.02 3
playsound minecraft:block.stone.hit player @a ~ ~ ~ 0.8 1.4
