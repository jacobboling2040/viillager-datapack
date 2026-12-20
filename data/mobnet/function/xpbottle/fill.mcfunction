# one Bottle o' Enchanting costs 8 XP points; a thrown one gives back 3-11 (7 on average)
scoreboard players set @s mobnet.xpcd 3
execute store result score #lv mobnet.tmp run xp query @s levels
execute store result score #pt mobnet.tmp run xp query @s points
execute if score #lv mobnet.tmp matches 0 if score #pt mobnet.tmp matches ..7 run return run title @s actionbar {text:"Not enough XP to fill a bottle",color:"red"}
xp add @s -8 points
item modify entity @s weapon.mainhand {type:"minecraft:set_count",count:-1,add:true}
give @s minecraft:experience_bottle
particle minecraft:enchant ~ ~1.2 ~ 0.4 0.4 0.4 0.6 12
playsound minecraft:item.bottle.fill player @a ~ ~ ~ 0.6 1.4
