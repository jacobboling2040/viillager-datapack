# Player right-clicked a mob that reacted to it (villager trade screen, mounting a horse, ...).
advancement revoke @s only mobnet:interact
execute if items entity @s weapon.mainhand *[custom_data~{mobnet:{ledger:true}}] run return run function mobnet:ledger/use
# An allay takes whatever you hand it: give the net back before using it.
tag @s add mobnet.user
execute unless items entity @s weapon.* *[custom_data~{mobnet:{tool:true}}] if items entity @s weapon.mainhand minecraft:air as @e[type=minecraft:allay,distance=..8,sort=nearest] if items entity @s weapon.mainhand *[custom_data~{mobnet:{tool:true}}] run function mobnet:allay_return
tag @s remove mobnet.user
function mobnet:use_hand
