# Unbreaking N: the hoe only takes the hit with chance 1 in N+1
execute store result score #ub mobnet.tmp run data get entity @e[type=item_display,tag=mobnet.wear_tmp,limit=1] item.components."minecraft:enchantments"."minecraft:unbreaking"
scoreboard players add #ub mobnet.tmp 1
execute store result score #r mobnet.tmp run random value 0..999
scoreboard players operation #r mobnet.tmp *= #ub mobnet.tmp
execute if score #r mobnet.tmp matches 1000.. run return 0

execute store result score #max mobnet.tmp run data get entity @e[type=item_display,tag=mobnet.wear_tmp,limit=1] item.components."minecraft:max_damage"
execute if score #max mobnet.tmp matches 0 if items entity @s weapon.mainhand minecraft:wooden_hoe run scoreboard players set #max mobnet.tmp 59
execute if score #max mobnet.tmp matches 0 if items entity @s weapon.mainhand minecraft:golden_hoe run scoreboard players set #max mobnet.tmp 32
execute if score #max mobnet.tmp matches 0 if items entity @s weapon.mainhand minecraft:stone_hoe run scoreboard players set #max mobnet.tmp 131
execute if score #max mobnet.tmp matches 0 if items entity @s weapon.mainhand minecraft:copper_hoe run scoreboard players set #max mobnet.tmp 190
execute if score #max mobnet.tmp matches 0 if items entity @s weapon.mainhand minecraft:iron_hoe run scoreboard players set #max mobnet.tmp 250
execute if score #max mobnet.tmp matches 0 if items entity @s weapon.mainhand minecraft:diamond_hoe run scoreboard players set #max mobnet.tmp 1561
execute if score #max mobnet.tmp matches 0 if items entity @s weapon.mainhand minecraft:netherite_hoe run scoreboard players set #max mobnet.tmp 2031
execute if score #max mobnet.tmp matches 0 run return 0

execute store result score #dmg mobnet.tmp run data get entity @e[type=item_display,tag=mobnet.wear_tmp,limit=1] item.components."minecraft:damage"
scoreboard players add #dmg mobnet.tmp 1
execute if score #dmg mobnet.tmp >= #max mobnet.tmp run return run function mobnet:harvest/break_hoe
execute store result entity @e[type=item_display,tag=mobnet.wear_tmp,limit=1] item.components."minecraft:damage" int 1 run scoreboard players get #dmg mobnet.tmp
item replace entity @s weapon.mainhand from entity @e[type=item_display,tag=mobnet.wear_tmp,limit=1] contents
