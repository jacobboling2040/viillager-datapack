# positive Age: breeding cooldown, never below 0 (a negative Age would turn the villager into a baby)
scoreboard players remove #age mobnet.tmp 20
execute if score #age mobnet.tmp matches ..-1 run scoreboard players set #age mobnet.tmp 0
execute store result entity @s Age int 1 run scoreboard players get #age mobnet.tmp
