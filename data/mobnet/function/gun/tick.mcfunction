scoreboard players remove @a[scores={mobnet.cd=1..}] mobnet.cd 1
# the swap-hands key puts the gun in the other hand: that is the reload key
execute as @a if items entity @s weapon.offhand *[minecraft:custom_data~{mobnet:{gun:{}}}] at @s run function mobnet:gun/swapped
execute as @a[scores={mobnet.trig=1..}] at @s run function mobnet:gun/trigger
execute as @a[scores={mobnet.rl=1..}] at @s run function mobnet:gun/reloading
# aiming: sneak with a gun
execute as @a[tag=!mobnet.aim,predicate=mobnet:sneaking] if items entity @s weapon.mainhand *[minecraft:custom_data~{mobnet:{gun:{}}}] run function mobnet:gun/aim_on
execute as @a[tag=mobnet.aim] unless function mobnet:gun/aiming run function mobnet:gun/aim_off
# ammo count above the hotbar
scoreboard players add #show mobnet.gun 1
execute if score #show mobnet.gun matches 10.. as @a unless score @s mobnet.rl matches 1.. if items entity @s weapon.mainhand *[minecraft:custom_data~{mobnet:{gun:{}}}] run function mobnet:gun/show
execute if score #show mobnet.gun matches 10.. as @a if items entity @s container.* minecraft:poisonous_potato[minecraft:custom_data~{mobnet:{}}] run function mobnet:gun/convert
execute if score #show mobnet.gun matches 10.. as @a if items entity @s weapon.offhand minecraft:poisonous_potato[minecraft:custom_data~{mobnet:{}}] run function mobnet:gun/convert
execute if score #show mobnet.gun matches 10.. run scoreboard players set #show mobnet.gun 0
