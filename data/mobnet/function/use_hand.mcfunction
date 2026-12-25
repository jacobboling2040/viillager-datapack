# Run as the player. Uses the net in the main hand, otherwise the one in the off hand.
execute if score @s mobnet.cooldown matches 1.. run return fail
execute if items entity @s weapon.mainhand *[custom_data~{mobnet:{xmas:{}}}] run return run function mobnet:xmas/use_main
execute unless items entity @s weapon.mainhand *[custom_data~{mobnet:{tool:true}}] if items entity @s weapon.offhand *[custom_data~{mobnet:{xmas:{}}}] run return run function mobnet:xmas/use_off
# Femboy Kit (see makeover/)
execute if items entity @s weapon.mainhand *[custom_data~{mobnet:{makeover:true}}] run return run function mobnet:makeover/use {slot:"weapon.mainhand"}
execute unless items entity @s weapon.mainhand *[custom_data~{mobnet:{tool:true}}] if items entity @s weapon.offhand *[custom_data~{mobnet:{makeover:true}}] run return run function mobnet:makeover/use {slot:"weapon.offhand"}
tag @s add mobnet.user
execute if items entity @s weapon.mainhand *[custom_data~{mobnet:{tool:true}}] run function mobnet:act {slot:"weapon.mainhand"}
execute unless items entity @s weapon.mainhand *[custom_data~{mobnet:{tool:true}}] if items entity @s weapon.offhand *[custom_data~{mobnet:{tool:true}}] run function mobnet:act {slot:"weapon.offhand"}
tag @s remove mobnet.user
