# 0.1-block steps out to 4.5 blocks. Stops on reaching the hollow or a block; the last free space
# in the layer around the hollow passed on the way is where the block goes.
tp @e[type=minecraft:marker,tag=mobnet.ray] ~ ~ ~
$execute if entity @e[type=minecraft:marker,tag=mobnet.ray,x=$(cx),y=$(cy),z=$(cz),dx=6,dy=7,dz=6] run return 0
execute unless block ~ ~ ~ #minecraft:air run return 0
$execute if entity @e[type=minecraft:marker,tag=mobnet.ray,x=$(sx),y=$(sy),z=$(sz),dx=8,dy=9,dz=8] align xyz positioned ~0.5 ~ ~0.5 as @e[type=minecraft:marker,tag=mobnet.cand] run function mobnet:ship/aim_mark
scoreboard players add #steps mobnet.tmp 1
execute if score #steps mobnet.tmp matches ..45 positioned ^ ^ ^0.1 run function mobnet:ship/aim_ray with storage mobnet:tmp aim
