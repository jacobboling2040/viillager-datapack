execute if entity @s[tag=mobnet.xtree] positioned ~ ~-0.5 ~ run function mobnet:xmas/tree/clear
execute if entity @s[tag=mobnet.xroot] if block ~ ~ ~ minecraft:light run setblock ~ ~ ~ minecraft:air
execute if entity @s[tag=mobnet.xroot] if block ~ ~ ~ minecraft:structure_void run setblock ~ ~ ~ minecraft:air
execute if entity @s[tag=mobnet.xlit] if block ~ ~ ~ minecraft:light[level=12] run setblock ~ ~ ~ minecraft:air
kill @s
