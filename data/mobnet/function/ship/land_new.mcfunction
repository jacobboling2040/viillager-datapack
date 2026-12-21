# carry everyone standing on the ship (or in it), then put the blocks down at the new origin.
# From the hangar the new origin is d - h away.
function mobnet:ship/carry with storage mobnet:tmp sm
data modify storage mobnet:tmp scheck set from storage mobnet:tmp skeep
scoreboard players operation #gx mobnet.tmp -= #hx mobnet.tmp
scoreboard players operation #gy mobnet.tmp -= #hy mobnet.tmp
scoreboard players operation #gz mobnet.tmp -= #hz mobnet.tmp
execute store result storage mobnet:tmp sm.ex int 1 run scoreboard players get #gx mobnet.tmp
execute store result storage mobnet:tmp sm.ey int 1 run scoreboard players get #gy mobnet.tmp
execute store result storage mobnet:tmp sm.ez int 1 run scoreboard players get #gz mobnet.tmp
function mobnet:ship/drop
scoreboard players operation #gx mobnet.tmp += #hx mobnet.tmp
scoreboard players operation #gy mobnet.tmp += #hy mobnet.tmp
scoreboard players operation #gz mobnet.tmp += #hz mobnet.tmp
scoreboard players operation @s mobnet.ox += #gx mobnet.tmp
scoreboard players operation @s mobnet.oy += #gy mobnet.tmp
scoreboard players operation @s mobnet.oz += #gz mobnet.tmp
