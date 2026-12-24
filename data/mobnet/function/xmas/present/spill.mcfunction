# drop every stack in storage mobnet:xmas items
summon item ~ ~0.5 ~ {Tags:["mobnet.xdrop"],Item:{id:"minecraft:stone"},PickupDelay:5s}
data modify entity @e[type=item,tag=mobnet.xdrop,limit=1] Item set from storage mobnet:xmas items[0]
tag @e[type=item,tag=mobnet.xdrop] remove mobnet.xdrop
data remove storage mobnet:xmas items[0]
execute if data storage mobnet:xmas items[0] run function mobnet:xmas/present/spill
