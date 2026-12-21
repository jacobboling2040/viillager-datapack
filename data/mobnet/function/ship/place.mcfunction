# as the player, at the free space beside the ghast tagged mobnet.aim: place the held block there
# as the ship's first block (or another one fixed to the ghast)
execute unless entity @e[type=minecraft:happy_ghast,tag=mobnet.aim] run return fail
execute unless block ~ ~ ~ #minecraft:air run return fail
execute as @e[type=minecraft:happy_ghast,tag=mobnet.aim,limit=1] unless function mobnet:ship/rel run return fail
execute as @e[type=minecraft:happy_ghast,tag=mobnet.aim,limit=1] unless function mobnet:ship/room run return fail
summon minecraft:item_display ~ ~ ~ {Tags:["mobnet.wear_tmp"]}
item replace entity @e[type=minecraft:item_display,tag=mobnet.wear_tmp,limit=1] contents from entity @s weapon.mainhand
data modify storage mobnet:tmp sb set value {}
data modify storage mobnet:tmp sb.id set from entity @e[type=minecraft:item_display,tag=mobnet.wear_tmp,limit=1] item.id
kill @e[type=minecraft:item_display,tag=mobnet.wear_tmp]
# fails for items that aren't blocks
function mobnet:ship/setblock with storage mobnet:tmp sb
execute if block ~ ~ ~ #minecraft:air run return fail
execute unless entity @s[gamemode=creative] run item modify entity @s weapon.mainhand mobnet:take_one
execute as @e[type=minecraft:happy_ghast,tag=mobnet.aim,limit=1] run function mobnet:ship/add
playsound minecraft:block.stone.place block @a ~ ~ ~ 1 1
swing @s mainhand
return 1
