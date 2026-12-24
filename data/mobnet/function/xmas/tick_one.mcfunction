execute if entity @s[tag=mobnet.antlers] run return run function mobnet:xmas/antlers/follow
scoreboard players set #on mobnet.xid 0
execute on vehicle run scoreboard players set #on mobnet.xid 1
execute if score #on mobnet.xid matches 1 if entity @s[tag=mobnet.xball] run return run particle minecraft:electric_spark ~ ~ ~ 0.05 0.05 0.05 0 1
execute if score #on mobnet.xid matches 1 run return run particle minecraft:snowflake ~ ~ ~ 0.05 0.05 0.05 0 1
execute if entity @s[tag=mobnet.xball] run function mobnet:xmas/burst
execute if entity @s[tag=mobnet.xsnow] run function mobnet:xmas/splat
kill @s
