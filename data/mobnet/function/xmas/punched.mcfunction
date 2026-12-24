# reward of advancement xmas_punch: this player hit a click box of some kind
advancement revoke @s only mobnet:xmas_punch
tag @s add mobnet.xuser
execute as @e[type=interaction,tag=mobnet.xmas,distance=..12] if data entity @s attack at @s run function mobnet:xmas/punch_one
tag @s remove mobnet.xuser
