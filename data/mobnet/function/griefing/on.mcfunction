# Paper keeps game rules per dimension, so set it in each one
execute in minecraft:overworld run gamerule mob_griefing true
execute in minecraft:the_nether run gamerule mob_griefing true
execute in minecraft:the_end run gamerule mob_griefing true
scoreboard players set #griefing mobnet.tmp 1
