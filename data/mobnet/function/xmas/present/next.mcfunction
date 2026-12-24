# address it to the next player online; after the last one comes "everyone", then the first again
execute as @a run function mobnet:xmas/pid
scoreboard players operation #cur mobnet.xpid = @s mobnet.xto
execute if score #cur mobnet.xpid matches -1 run scoreboard players set #cur mobnet.xpid 0
scoreboard players set #best mobnet.xpid 2147483647
execute as @a[tag=!mobnet.xuser] if score @s mobnet.xpid > #cur mobnet.xpid run scoreboard players operation #best mobnet.xpid < @s mobnet.xpid
playsound minecraft:item.book.page_turn block @a ~ ~ ~ 1 1.2
execute if score #best mobnet.xpid matches 2147483647 run scoreboard players set #best mobnet.xpid -1
scoreboard players operation @s mobnet.xto = #best mobnet.xpid
data modify storage mobnet:xmas name set value "everyone"
execute as @a if score @s mobnet.xpid = #best mobnet.xpid run function mobnet:xmas/present/name
execute as @e[type=text_display,tag=mobnet.xlabel,distance=..2] if score @s mobnet.xid = #id mobnet.xid run function mobnet:xmas/present/label
title @a[tag=mobnet.xuser] actionbar [{text:"For ",color:"gray"},{storage:"mobnet:xmas",nbt:"name",interpret:true,color:"gold"}]
