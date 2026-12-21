# as a ghast: the block (#cx #cy #cz) relative to its origin, into storage mobnet:tmp sa.
# Fails outside the ship's reach (x,z -12..12, y -12..14) or inside the ghast's hollow.
execute unless entity @s[tag=mobnet.ship] run function mobnet:ship/origin_here
scoreboard players operation #rx mobnet.tmp = #cx mobnet.tmp
scoreboard players operation #ry mobnet.tmp = #cy mobnet.tmp
scoreboard players operation #rz mobnet.tmp = #cz mobnet.tmp
scoreboard players operation #rx mobnet.tmp -= @s mobnet.ox
scoreboard players operation #ry mobnet.tmp -= @s mobnet.oy
scoreboard players operation #rz mobnet.tmp -= @s mobnet.oz
execute unless score #rx mobnet.tmp matches -12..12 run return fail
execute unless score #ry mobnet.tmp matches -12..14 run return fail
execute unless score #rz mobnet.tmp matches -12..12 run return fail
execute if score #rx mobnet.tmp matches -3..3 if score #ry mobnet.tmp matches -1..6 if score #rz mobnet.tmp matches -3..3 run return fail
data modify storage mobnet:tmp sa set value {}
execute store result storage mobnet:tmp sa.x int 1 run scoreboard players get #rx mobnet.tmp
execute store result storage mobnet:tmp sa.y int 1 run scoreboard players get #ry mobnet.tmp
execute store result storage mobnet:tmp sa.z int 1 run scoreboard players get #rz mobnet.tmp
return 1
