# at an entity's feet, moved into the hangar: is a ship block under it (or around its feet)?
execute unless block ~ ~ ~ #minecraft:air run return 1
execute unless block ~ ~-0.2 ~ #minecraft:air run return 1
execute unless block ~ ~-1.2 ~ #minecraft:air run return 1
return fail
