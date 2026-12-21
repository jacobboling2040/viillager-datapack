# as a click box that was right-clicked, at it: the player who clicked places their block here
scoreboard players operation #id mobnet.tmp = @s mobnet.ship
execute store result score #cx mobnet.tmp run data get entity @s Pos[0]
execute store result score #cy mobnet.tmp run data get entity @s Pos[1]
execute store result score #cz mobnet.tmp run data get entity @s Pos[2]
execute on target run tag @s add mobnet.placer
data remove entity @s interaction
execute as @e[type=minecraft:happy_ghast,distance=..16] if score @s mobnet.ship = #id mobnet.tmp run tag @s add mobnet.aim
execute as @a[tag=mobnet.placer,limit=1] run function mobnet:ship/place
tag @a[tag=mobnet.placer] remove mobnet.placer
tag @e[tag=mobnet.aim] remove mobnet.aim
