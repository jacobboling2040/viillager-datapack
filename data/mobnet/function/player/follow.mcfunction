# as a caught player: look through the eyes of the player tagged mobnet.carrier.
# After a login or a jump (another dimension, a long teleport) go to them first, and lock the view
# again a second later: the client ignores it until it has loaded the carrier.
execute if score @s mobnet.left matches 1.. run scoreboard players set @s mobnet.relink 20
scoreboard players reset @s mobnet.left
execute at @a[tag=mobnet.carrier,limit=1] unless entity @s[distance=..32] run function mobnet:player/jump
execute if score @s mobnet.relink matches 1.. run scoreboard players remove @s mobnet.relink 1
execute if score @s mobnet.relink matches 1 run spectate
spectate @a[tag=mobnet.carrier,limit=1] @s
