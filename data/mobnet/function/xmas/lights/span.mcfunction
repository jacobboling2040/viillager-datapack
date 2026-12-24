# as the player, at the second end; the first is tagged mobnet.xmine
scoreboard players operation #id mobnet.xid = @e[type=interaction,tag=mobnet.xmine,limit=1] mobnet.xid
function mobnet:xmas/lights/end
execute as @e[type=item_display,tag=mobnet.xhook,distance=..18] if score @s mobnet.xid = #id mobnet.xid run tag @s add mobnet.xfrom
execute store result score #ax mobnet.xid run data get entity @e[type=item_display,tag=mobnet.xfrom,limit=1] Pos[0] 100
execute store result score #ay mobnet.xid run data get entity @e[type=item_display,tag=mobnet.xfrom,limit=1] Pos[1] 100
execute store result score #az mobnet.xid run data get entity @e[type=item_display,tag=mobnet.xfrom,limit=1] Pos[2] 100
execute store result score #dx mobnet.xid run data get entity @e[type=item_display,tag=mobnet.xhook,tag=mobnet.xnew,distance=..0.1,limit=1] Pos[0] 100
execute store result score #dy mobnet.xid run data get entity @e[type=item_display,tag=mobnet.xhook,tag=mobnet.xnew,distance=..0.1,limit=1] Pos[1] 100
execute store result score #dz mobnet.xid run data get entity @e[type=item_display,tag=mobnet.xhook,tag=mobnet.xnew,distance=..0.1,limit=1] Pos[2] 100
tag @e[type=item_display,tag=mobnet.xfrom] remove mobnet.xfrom
scoreboard players operation #dx mobnet.xid -= #ax mobnet.xid
scoreboard players operation #dy mobnet.xid -= #ay mobnet.xid
scoreboard players operation #dz mobnet.xid -= #az mobnet.xid
# one piece per block of length
scoreboard players operation #qx mobnet.xid = #dx mobnet.xid
scoreboard players operation #qy mobnet.xid = #dy mobnet.xid
scoreboard players operation #qz mobnet.xid = #dz mobnet.xid
function mobnet:xmas/lights/length
scoreboard players operation #n mobnet.xid = #len mobnet.xid
scoreboard players add #n mobnet.xid 50
scoreboard players set #c mobnet.xid 100
scoreboard players operation #n mobnet.xid /= #c mobnet.xid
execute if score #n mobnet.xid matches ..0 run scoreboard players set #n mobnet.xid 1
# it sags by a tenth of its length: y(i) = 4 x sag x i (n - i) / n^2 lower
scoreboard players operation #sag mobnet.xid = #len mobnet.xid
scoreboard players set #c mobnet.xid 10
scoreboard players operation #sag mobnet.xid /= #c mobnet.xid
scoreboard players set #i mobnet.xid 0
scoreboard players operation #px mobnet.xid = #ax mobnet.xid
scoreboard players operation #py mobnet.xid = #ay mobnet.xid
scoreboard players operation #pz mobnet.xid = #az mobnet.xid
function mobnet:xmas/lights/step
# the first end becomes part of it
data modify entity @e[type=interaction,tag=mobnet.xmine,limit=1] data.xmas set value "lights"
tag @e[type=interaction,tag=mobnet.xmine] remove mobnet.xstart
tag @e[type=interaction,tag=mobnet.xmine] remove mobnet.xmine
scoreboard players operation @e[tag=mobnet.xnew,distance=..18] mobnet.xid = #id mobnet.xid
tag @e[tag=mobnet.xnew,distance=..18] remove mobnet.xnew
function mobnet:xmas/lights/pay with storage mobnet:xmas u
title @s actionbar {text:"Punch either end to take the lights down",color:"gray"}
