# as a player who just left a net: back to the game mode they were caught in
execute if score @s mobnet.mode matches 0 run gamemode survival @s
execute if score @s mobnet.mode matches 1 run gamemode creative @s
execute if score @s mobnet.mode matches 2 run gamemode adventure @s
scoreboard players reset @s mobnet.caught
scoreboard players reset @s mobnet.mode
scoreboard players reset @s mobnet.relink
scoreboard players reset @s mobnet.nettime
