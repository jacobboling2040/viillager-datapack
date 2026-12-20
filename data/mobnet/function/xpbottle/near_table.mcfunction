# 1 if an enchanting table is beside the player (feet level) or under them
execute if block ~-1 ~ ~-1 minecraft:enchanting_table run return 1
execute if block ~-1 ~ ~ minecraft:enchanting_table run return 1
execute if block ~-1 ~ ~1 minecraft:enchanting_table run return 1
execute if block ~ ~ ~-1 minecraft:enchanting_table run return 1
execute if block ~ ~ ~ minecraft:enchanting_table run return 1
execute if block ~ ~ ~1 minecraft:enchanting_table run return 1
execute if block ~1 ~ ~-1 minecraft:enchanting_table run return 1
execute if block ~1 ~ ~ minecraft:enchanting_table run return 1
execute if block ~1 ~ ~1 minecraft:enchanting_table run return 1
execute if block ~-1 ~-1 ~-1 minecraft:enchanting_table run return 1
execute if block ~-1 ~-1 ~ minecraft:enchanting_table run return 1
execute if block ~-1 ~-1 ~1 minecraft:enchanting_table run return 1
execute if block ~ ~-1 ~-1 minecraft:enchanting_table run return 1
execute if block ~ ~-1 ~ minecraft:enchanting_table run return 1
execute if block ~ ~-1 ~1 minecraft:enchanting_table run return 1
execute if block ~1 ~-1 ~-1 minecraft:enchanting_table run return 1
execute if block ~1 ~-1 ~ minecraft:enchanting_table run return 1
execute if block ~1 ~-1 ~1 minecraft:enchanting_table run return 1
return fail
