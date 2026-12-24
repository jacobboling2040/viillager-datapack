# Player right-clicked a mob that reacted to it (villager trade screen, mounting a horse, ...).
advancement revoke @s only mobnet:interact
# Christmas decorations (see xmas/): a click on one, antlers for a pet. With a decoration in hand, any other click is just that.
scoreboard players set #touch mobnet.xid 0
execute if entity @e[type=interaction,tag=mobnet.xmas,distance=..12] if function mobnet:xmas/clicked run return 1
execute if items entity @s weapon.mainhand *[custom_data~{mobnet:{xmas:{id:"antlers"}}}] run return run function mobnet:xmas/antlers/fit
execute if items entity @s weapon.mainhand minecraft:shears run function mobnet:xmas/antlers/fit
execute if score #touch mobnet.xid matches 0 if items entity @s weapon.mainhand *[custom_data~{mobnet:{xmas:{}}}] run return 0
execute if items entity @s weapon.mainhand *[custom_data~{mobnet:{ledger:true}}] run return run function mobnet:ledger/use
# An allay takes whatever you hand it: give the net back before using it.
tag @s add mobnet.user
execute unless items entity @s weapon.* *[custom_data~{mobnet:{tool:true}}] if items entity @s weapon.mainhand minecraft:air as @e[type=minecraft:allay,distance=..8,sort=nearest] if items entity @s weapon.mainhand *[custom_data~{mobnet:{tool:true}}] run function mobnet:allay_return
tag @s remove mobnet.user
function mobnet:use_hand
