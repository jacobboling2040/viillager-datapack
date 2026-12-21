# a player placed a block. If it is next to a ship near them, it joins that ship.
advancement revoke @s only mobnet:placed_block
execute unless entity @e[type=minecraft:happy_ghast,tag=mobnet.ship,distance=..24] run return 0
# the new block is the first one along their view (it sits on the face they clicked)
tag @s add mobnet.placing
scoreboard players set #steps mobnet.tmp 0
execute anchored eyes positioned ^ ^ ^ run function mobnet:ship/placed_ray
tag @s remove mobnet.placing
