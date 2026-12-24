# as and at a present right-clicked by the player who put it there
execute if entity @a[tag=mobnet.xuser,limit=1,predicate=mobnet:sneaking] run return run function mobnet:xmas/present/next
execute store result score #n mobnet.xid run data get entity @s data.items
execute unless items entity @a[tag=mobnet.xuser,limit=1] weapon.mainhand * run return run title @a[tag=mobnet.xuser] actionbar [{score:{name:"#n",objective:"mobnet.xid"},color:"gold"},{text:" of 9 stacks inside. Sneak + right-click: choose who it is for",color:"gray"}]
execute if items entity @a[tag=mobnet.xuser,limit=1] weapon.mainhand *[minecraft:custom_data~{mobnet:{xmas:{id:"present"}}}] run return run title @a[tag=mobnet.xuser] actionbar {text:"A present does not fit in a present",color:"red"}
execute if score #n mobnet.xid matches 9.. run return run title @a[tag=mobnet.xuser] actionbar {text:"The present is full",color:"red"}
data modify entity @s data.items append from entity @a[tag=mobnet.xuser,limit=1] SelectedItem
# only take the item once it is really in there
execute store result score #m mobnet.xid run data get entity @s data.items
execute unless score #m mobnet.xid > #n mobnet.xid run return fail
item replace entity @a[tag=mobnet.xuser,limit=1] weapon.mainhand with minecraft:air
playsound minecraft:item.bundle.insert block @a ~ ~ ~ 1 1
title @a[tag=mobnet.xuser] actionbar [{text:"In it goes! ",color:"green"},{score:{name:"#m",objective:"mobnet.xid"},color:"gold"},{text:" of 9 stacks",color:"gray"}]
