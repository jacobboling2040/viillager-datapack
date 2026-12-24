# as the player who puts a present down, at its block. mobnet.xpid on the present: who gave it;
# mobnet.xto: who it is for (0 nobody chosen yet, -1 everyone)
function mobnet:xmas/pid
scoreboard players operation @e[type=interaction,tag=mobnet.xnew,distance=..1] mobnet.xpid = @s mobnet.xpid
scoreboard players set @e[type=interaction,tag=mobnet.xnew,distance=..1] mobnet.xto 0
data modify entity @e[type=interaction,tag=mobnet.xnew,distance=..1,limit=1] data.items set value []
execute store result score #r mobnet.xid run random value 0..2
execute if score #r mobnet.xid matches 1 run data modify entity @e[type=item_display,tag=mobnet.xnew,distance=..1,limit=1] item.components."minecraft:item_model" set value "mobnet:xmas/present_green"
execute if score #r mobnet.xid matches 2 run data modify entity @e[type=item_display,tag=mobnet.xnew,distance=..1,limit=1] item.components."minecraft:item_model" set value "mobnet:xmas/present_blue"
summon text_display ~ ~0.95 ~ {Tags:["mobnet.xmas","mobnet.xnew","mobnet.xlabel"],billboard:"center",text:{text:"Not finished",color:"gray"},transformation:{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],scale:[0.6f,0.6f,0.6f],right_rotation:[0f,0f,0f,1f]}}
title @s actionbar {text:"Right-click with items to fill it, sneak + right-click to choose who it is for"}
