# a gun in each hand (moved there in the inventory screen): the second goes back to the inventory
summon minecraft:item ~ ~ ~ {Item:{id:"minecraft:stone",count:1},PickupDelay:0s,Tags:["mobnet.second"]}
item replace entity @e[type=minecraft:item,tag=mobnet.second,limit=1] contents from entity @s weapon.offhand
item replace entity @s weapon.offhand with minecraft:air
tag @e[type=minecraft:item,tag=mobnet.second] remove mobnet.second
