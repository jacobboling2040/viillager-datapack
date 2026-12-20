# left-click goes to the box, so break the crop the normal way
execute if block ~ ~ ~ #mobnet:harvestable run setblock ~ ~ ~ minecraft:air destroy
kill @s
