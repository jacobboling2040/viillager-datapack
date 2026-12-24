# as a player: their name into storage mobnet:xmas name (an item's name is where the game resolves it)
summon item_display ~ ~ ~ {Tags:["mobnet.name_tmp"],item:{id:"minecraft:paper"}}
item modify entity @e[type=item_display,tag=mobnet.name_tmp,limit=1] contents {type:"minecraft:set_name",target:"item_name",entity:"this",name:{selector:"@s"}}
data modify storage mobnet:xmas name set from entity @e[type=item_display,tag=mobnet.name_tmp,limit=1] item.components."minecraft:item_name"
kill @e[type=item_display,tag=mobnet.name_tmp]
