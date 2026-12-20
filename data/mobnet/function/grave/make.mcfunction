# as the dead player, at the centre of the grave's block; grave data is in storage mobnet:tmp g
scoreboard players add #next mobnet.grave 1
execute store result storage mobnet:tmp g.id int 1 run scoreboard players get #next mobnet.grave

summon marker ~ ~ ~ {Tags:["mobnet.grave","mobnet.new","mobnet.grave_data"]}
summon interaction ~ ~ ~ {Tags:["mobnet.grave","mobnet.new"],width:0.9f,height:1.05f,response:true}
summon item_display ~ ~ ~ {Tags:["mobnet.grave","mobnet.new","mobnet.grave_model"],item:{id:"minecraft:stone_brick_wall",components:{"minecraft:item_model":"mobnet:gravestone"}},transformation:{translation:[0f,0.5f,0f],left_rotation:[0f,0f,0f,1f],scale:[1f,1f,1f],right_rotation:[0f,0f,0f,1f]}}
# face the way the player was looking, snapped to N/E/S/W (item displays render turned 180 degrees)
execute store result score #yaw mobnet.tmp run data get entity @s Rotation[0]
scoreboard players add #yaw mobnet.tmp 405
scoreboard players set #c mobnet.tmp 90
scoreboard players operation #yaw mobnet.tmp /= #c mobnet.tmp
scoreboard players add #yaw mobnet.tmp 2
scoreboard players set #c mobnet.tmp 4
scoreboard players operation #yaw mobnet.tmp %= #c mobnet.tmp
execute store result entity @e[type=item_display,tag=mobnet.new,limit=1] Rotation[0] float 90 run scoreboard players get #yaw mobnet.tmp
summon text_display ~ ~1.3 ~ {Tags:["mobnet.grave","mobnet.new","mobnet.grave_label"],billboard:"center",text:"Grave"}
scoreboard players operation @e[tag=mobnet.new] mobnet.grave = #next mobnet.grave

# owner's name: resolve it into an item name, then copy it to the label and the grave data
summon item_display ~ ~ ~ {Tags:["mobnet.name_tmp"],item:{id:"minecraft:paper"}}
item modify entity @e[type=item_display,tag=mobnet.name_tmp,limit=1] contents {type:"minecraft:set_name",target:"item_name",entity:"this",name:{selector:"@s"}}
data modify storage mobnet:tmp g.name set from entity @e[type=item_display,tag=mobnet.name_tmp,limit=1] item.components."minecraft:item_name"
kill @e[type=item_display,tag=mobnet.name_tmp]
data modify entity @e[type=text_display,tag=mobnet.new,limit=1] text set value {text:"",extra:["",{text:"'s Grave",color:"gray"}]}
data modify entity @e[type=text_display,tag=mobnet.new,limit=1] text.extra[0] set from storage mobnet:tmp g.name

execute store result storage mobnet:tmp g.x int 1 run data get entity @e[type=marker,tag=mobnet.new,limit=1] Pos[0]
execute store result storage mobnet:tmp g.y int 1 run data get entity @e[type=marker,tag=mobnet.new,limit=1] Pos[1]
execute store result storage mobnet:tmp g.z int 1 run data get entity @e[type=marker,tag=mobnet.new,limit=1] Pos[2]
data modify entity @e[type=marker,tag=mobnet.new,limit=1] data set from storage mobnet:tmp g
tag @e[tag=mobnet.new] remove mobnet.new
data modify storage mobnet:graves list append value {}
data modify storage mobnet:graves list[-1].id set from storage mobnet:tmp g.id
data modify storage mobnet:graves list[-1].owner set from storage mobnet:tmp g.owner
data modify storage mobnet:graves list[-1].dim set from storage mobnet:tmp g.dim
data modify storage mobnet:graves list[-1].x set from storage mobnet:tmp g.x
data modify storage mobnet:graves list[-1].y set from storage mobnet:tmp g.y
data modify storage mobnet:graves list[-1].z set from storage mobnet:tmp g.z

# a full copy that stays until the owner gets everything back (see grave/recover)
data modify storage mobnet:backup graves append from storage mobnet:tmp g

function mobnet:grave/tell with storage mobnet:tmp g
return 1
