# give this player a number, once
execute if score @s mobnet.xpid matches 1.. run return 0
scoreboard players add #next mobnet.xpid 1
scoreboard players operation @s mobnet.xpid = #next mobnet.xpid
