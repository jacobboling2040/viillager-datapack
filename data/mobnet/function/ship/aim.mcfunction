# as a sneaking player holding something, at their eyes, near a happy ghast: find the free space
# beside that ghast they look at, and put a click box there (see box_clicked)
tag @e[type=minecraft:happy_ghast,distance=..8,predicate=mobnet:adult,sort=nearest,limit=1] add mobnet.aim
execute as @e[type=minecraft:happy_ghast,tag=mobnet.aim] run function mobnet:ship/aim_origin
summon minecraft:marker ~ ~ ~ {Tags:["mobnet.ray"]}
summon minecraft:marker ~ ~ ~ {Tags:["mobnet.cand"]}
scoreboard players set #steps mobnet.tmp 0
function mobnet:ship/aim_ray with storage mobnet:tmp aim
execute as @e[type=minecraft:marker,tag=mobnet.cand,tag=mobnet.found] at @s run function mobnet:ship/aim_box
kill @e[type=minecraft:marker,tag=mobnet.ray]
kill @e[type=minecraft:marker,tag=mobnet.cand]
tag @e[tag=mobnet.aim] remove mobnet.aim
