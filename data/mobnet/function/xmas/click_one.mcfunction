# as and at a decoration's click box that was right-clicked by the player tagged mobnet.xuser
data remove entity @s interaction
scoreboard players set #touch mobnet.xid 1
execute if data entity @s data{xmas:"present"} run return run function mobnet:xmas/present/click
execute if data entity @s data{xmas:"tree"} if data entity @a[tag=mobnet.xuser,limit=1] SelectedItem.components."minecraft:custom_data".mobnet.xmas.star run return run function mobnet:xmas/tree/star
# holding another decoration: let them place it
execute if items entity @a[tag=mobnet.xuser,limit=1] weapon.mainhand *[minecraft:custom_data~{mobnet:{xmas:{}}}] run return 0
execute if data entity @s data{xmas:"snow_globe"} run return run function mobnet:xmas/shake
execute if data entity @s data{xmas:"nutcracker"} run return run function mobnet:xmas/crack
