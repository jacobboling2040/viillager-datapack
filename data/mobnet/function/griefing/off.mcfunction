# Paper keeps game rules per dimension, so set it in each one
execute in minecraft:overworld run gamerule mob_griefing false
execute in minecraft:the_nether run gamerule mob_griefing false
execute in minecraft:the_end run gamerule mob_griefing false
scoreboard players set #griefing mobnet.tmp 0
