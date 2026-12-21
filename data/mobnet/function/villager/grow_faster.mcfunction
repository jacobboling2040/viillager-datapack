# negative Age: a baby growing up, never above 0 (a positive Age would start a breeding cooldown)
scoreboard players add #age mobnet.tmp 20
execute if score #age mobnet.tmp matches 1.. run scoreboard players set #age mobnet.tmp 0
execute store result entity @s Age int 1 run scoreboard players get #age mobnet.tmp
