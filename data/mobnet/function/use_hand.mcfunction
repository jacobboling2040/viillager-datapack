# Run as the player. Uses the net in the main hand, otherwise the one in the off hand.
execute if score @s mobnet.cooldown matches 1.. run return fail
tag @s add mobnet.user
execute if items entity @s weapon.mainhand *[custom_data~{mobnet:{tool:true}}] run function mobnet:act {slot:"weapon.mainhand"}
execute unless items entity @s weapon.mainhand *[custom_data~{mobnet:{tool:true}}] if items entity @s weapon.offhand *[custom_data~{mobnet:{tool:true}}] run function mobnet:act {slot:"weapon.offhand"}
tag @s remove mobnet.user
