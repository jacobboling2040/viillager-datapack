execute unless data storage mobnet:tmp gcur.id run return 1
summon item ~ ~ ~ {Tags:["mobnet.gdrop"],Item:{id:"minecraft:stone"},PickupDelay:0s}
data modify entity @e[type=item,tag=mobnet.gdrop,limit=1] Item set from storage mobnet:tmp gcur
tag @e[type=item,tag=mobnet.gdrop] remove mobnet.gdrop
return 1
