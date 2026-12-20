# last resort: no safe spot anywhere near. Put the grave here and a block under it to stand on.
execute unless block ~ ~ ~ #mobnet:grave_space run setblock ~ ~ ~ minecraft:air
execute unless block ~ ~1 ~ #mobnet:grave_space run setblock ~ ~1 ~ minecraft:air
execute if block ~ ~-1 ~ #mobnet:grave_space run setblock ~ ~-1 ~ minecraft:cobblestone
execute if block ~ ~-1 ~ #mobnet:grave_bad_floor run setblock ~ ~-1 ~ minecraft:cobblestone
function mobnet:grave/make
