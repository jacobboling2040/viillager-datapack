# no room: put the blocks back where they were (-h from the hangar), tell the riders, wait a little
data modify storage mobnet:tmp scheck set from storage mobnet:tmp skeep
scoreboard players set #ex mobnet.tmp 0
scoreboard players operation #ex mobnet.tmp -= #hx mobnet.tmp
execute store result storage mobnet:tmp sm.ex int 1 run scoreboard players get #ex mobnet.tmp
scoreboard players set #ex mobnet.tmp 0
scoreboard players operation #ex mobnet.tmp -= #hy mobnet.tmp
execute store result storage mobnet:tmp sm.ey int 1 run scoreboard players get #ex mobnet.tmp
scoreboard players set #ex mobnet.tmp 0
scoreboard players operation #ex mobnet.tmp -= #hz mobnet.tmp
execute store result storage mobnet:tmp sm.ez int 1 run scoreboard players get #ex mobnet.tmp
function mobnet:ship/drop
scoreboard players set @s mobnet.wait 4
execute on passengers if entity @s[type=minecraft:player] run title @s actionbar {"text":"Your ship is blocked","color":"red"}
