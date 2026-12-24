tag @s add mobnet.xseen
execute if data entity @s Item.components."minecraft:custom_data".mobnet.ornament run return run function mobnet:xmas/follow {tag:"mobnet.xball"}
execute if entity @s[tag=mobnet.xshot] run function mobnet:xmas/follow {tag:"mobnet.xsnow"}
