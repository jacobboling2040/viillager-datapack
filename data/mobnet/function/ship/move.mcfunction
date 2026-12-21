# as a ship's ghast, at it, after it moved from block (mobnet.ox oy oz) to block (#gx #gy #gz).
# 1. lift every block of the ship into the hangar (a fixed empty space at x,z 29999012, y 292 in
#    the overworld, kept loaded), at the same place relative to the hangar's centre;
# 2. if every block's new place is free, carry whoever stands on the ship and put the blocks down
#    there; if not, put them back where they were and try again in a few ticks.
# Blocks keep their contents (chests, signs, ...) and are moved with "strict", so a torch or a
# lever doesn't pop off while the block it hangs on is lifted.
data modify storage mobnet:tmp sm set value {}
execute unless function mobnet:ship/dim run return fail
execute store result storage mobnet:tmp sm.id int 1 run scoreboard players get @s mobnet.ship
execute store result storage mobnet:tmp sm.ox int 1 run scoreboard players get @s mobnet.ox
execute store result storage mobnet:tmp sm.oy int 1 run scoreboard players get @s mobnet.oy
execute store result storage mobnet:tmp sm.oz int 1 run scoreboard players get @s mobnet.oz
execute store result storage mobnet:tmp sm.gx int 1 run scoreboard players get #gx mobnet.tmp
execute store result storage mobnet:tmp sm.gy int 1 run scoreboard players get #gy mobnet.tmp
execute store result storage mobnet:tmp sm.gz int 1 run scoreboard players get #gz mobnet.tmp
# the hangar is h away from the old origin
scoreboard players set #hx mobnet.tmp 29999012
scoreboard players set #hy mobnet.tmp 292
scoreboard players set #hz mobnet.tmp 29999012
scoreboard players operation #hx mobnet.tmp -= @s mobnet.ox
scoreboard players operation #hy mobnet.tmp -= @s mobnet.oy
scoreboard players operation #hz mobnet.tmp -= @s mobnet.oz
execute store result storage mobnet:tmp sm.hx int 1 run scoreboard players get #hx mobnet.tmp
execute store result storage mobnet:tmp sm.hy int 1 run scoreboard players get #hy mobnet.tmp
execute store result storage mobnet:tmp sm.hz int 1 run scoreboard players get #hz mobnet.tmp
scoreboard players operation #gx mobnet.tmp -= @s mobnet.ox
scoreboard players operation #gy mobnet.tmp -= @s mobnet.oy
scoreboard players operation #gz mobnet.tmp -= @s mobnet.oz
execute store result storage mobnet:tmp sm.dx int 1 run scoreboard players get #gx mobnet.tmp
execute store result storage mobnet:tmp sm.dy int 1 run scoreboard players get #gy mobnet.tmp
execute store result storage mobnet:tmp sm.dz int 1 run scoreboard players get #gz mobnet.tmp
# the area around the old origin where people can be standing on the ship
execute store result storage mobnet:tmp sm.bx int 1 run scoreboard players remove @s mobnet.ox 13
execute store result storage mobnet:tmp sm.by int 1 run scoreboard players remove @s mobnet.oy 13
execute store result storage mobnet:tmp sm.bz int 1 run scoreboard players remove @s mobnet.oz 13
scoreboard players add @s mobnet.ox 13
scoreboard players add @s mobnet.oy 13
scoreboard players add @s mobnet.oz 13

function mobnet:ship/load with storage mobnet:tmp sm
data modify storage mobnet:tmp skeep set value []
function mobnet:ship/lift with storage mobnet:tmp sm
data modify storage mobnet:tmp scells set from storage mobnet:tmp skeep
function mobnet:ship/save with storage mobnet:tmp sm

# the ghast and its riders move by themselves
tag @s add mobnet.self
execute on passengers run tag @s add mobnet.self
execute if function mobnet:ship/fits run function mobnet:ship/land_new
execute unless score #fits mobnet.tmp matches 1 run function mobnet:ship/land_old
tag @e[tag=mobnet.self] remove mobnet.self
