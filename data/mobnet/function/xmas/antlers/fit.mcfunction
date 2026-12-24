# as and at a player who right-clicked an animal with antlers in hand
tag @s add mobnet.xuser
scoreboard players set #steps mobnet.xid 0
execute anchored eyes positioned ^ ^ ^ run function mobnet:xmas/antlers/ray
tag @s remove mobnet.xuser
