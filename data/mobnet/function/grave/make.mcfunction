# as the dead player, at the centre of the grave's block; grave data is in storage mobnet:tmp g
scoreboard players add #next mobnet.grave 1
execute store result storage mobnet:tmp g.id int 1 run scoreboard players get #next mobnet.grave

summon marker ~ ~ ~ {Tags:["mobnet.grave","mobnet.new","mobnet.grave_data"]}
summon interaction ~ ~ ~ {Tags:["mobnet.grave","mobnet.new"],width:0.9f,height:1.05f,response:true}
summon block_display ~ ~ ~ {Tags:["mobnet.grave","mobnet.new"],block_state:"minecraft:mossy_cobblestone",transformation:{translation:[-0.4375f,0f,-0.3125f],left_rotation:[0f,0f,0f,1f],scale:[0.875f,0.1875f,0.625f],right_rotation:[0f,0f,0f,1f]}}
summon block_display ~ ~ ~ {Tags:["mobnet.grave","mobnet.new"],block_state:"minecraft:stone_bricks",transformation:{translation:[-0.3125f,0.1875f,-0.15625f],left_rotation:[0f,0f,0f,1f],scale:[0.625f,0.6875f,0.1875f],right_rotation:[0f,0f,0f,1f]}}
summon block_display ~ ~ ~ {Tags:["mobnet.grave","mobnet.new"],block_state:"minecraft:stone_bricks",transformation:{translation:[-0.25f,0.875f,-0.15625f],left_rotation:[0f,0f,0f,1f],scale:[0.5f,0.0625f,0.1875f],right_rotation:[0f,0f,0f,1f]}}
summon block_display ~ ~ ~ {Tags:["mobnet.grave","mobnet.new"],block_state:"minecraft:stone_bricks",transformation:{translation:[-0.15625f,0.9375f,-0.15625f],left_rotation:[0f,0f,0f,1f],scale:[0.3125f,0.0625f,0.1875f],right_rotation:[0f,0f,0f,1f]}}
summon block_display ~ ~ ~ {Tags:["mobnet.grave","mobnet.new"],block_state:"minecraft:chiseled_stone_bricks",transformation:{translation:[-0.1875f,0.375f,0.03125f],left_rotation:[0f,0f,0f,1f],scale:[0.375f,0.375f,0.03125f],right_rotation:[0f,0f,0f,1f]}}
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

function mobnet:grave/tell with storage mobnet:tmp g
