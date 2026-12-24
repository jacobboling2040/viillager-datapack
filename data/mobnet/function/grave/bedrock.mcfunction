# as and at a grave's item display: add the gravestone Bedrock players see. Geyser drops item displays, but
# shows what an armor stand wears, and its mappings turn this paper into the 3D gravestone
# (tools/build_bedrock.py). Java draws the minecraft:air model, so nothing.
tag @s add mobnet.has_bedrock
summon armor_stand ~ ~ ~ {Tags:["mobnet.grave","mobnet.new_stand","mobnet.grave_bedrock"],Marker:1b,Invisible:1b,Invulnerable:1b,NoGravity:1b,Silent:1b,equipment:{head:{id:"minecraft:paper",components:{"minecraft:item_model":"minecraft:air","minecraft:max_stack_size":1,"minecraft:equippable":{slot:"head"}}}}}
scoreboard players operation @e[type=armor_stand,tag=mobnet.new_stand] mobnet.grave = @s mobnet.grave
# item displays render turned 180 degrees, armor stands do not
execute rotated ~180 0 run rotate @e[type=armor_stand,tag=mobnet.new_stand,limit=1] ~ ~
tag @e[type=armor_stand,tag=mobnet.new_stand] remove mobnet.new_stand
