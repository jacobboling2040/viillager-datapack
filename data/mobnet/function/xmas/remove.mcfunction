# as and at a decoration's click box: drop its item and take it away
scoreboard players operation #id mobnet.xid = @s mobnet.xid
execute if data entity @s data{xmas:"tree"} run function mobnet:xmas/tree/drop_star
data modify storage mobnet:xmas r set from entity @s data
execute unless entity @a[tag=mobnet.xuser,gamemode=creative] unless data entity @s data{xmas:"lights_start"} run function mobnet:xmas/drop with storage mobnet:xmas r
playsound minecraft:block.wood.break block @a ~ ~ ~ 1 1.3
particle minecraft:poof ~ ~0.5 ~ 0.3 0.3 0.3 0.02 8
function mobnet:xmas/clear
