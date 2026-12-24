# a Blizzard shot landed: snow everywhere, and monsters nearby are slowed
particle minecraft:item_snowball ~ ~ ~ 0.2 0.2 0.2 0.1 12
particle minecraft:snowflake ~ ~ ~ 0.3 0.3 0.3 0.05 10
playsound minecraft:block.snow.break player @a ~ ~ ~ 1 1.1
effect give @e[type=!#mobnet:bulletproof,type=!player,distance=..1.8] minecraft:slowness 3 1
