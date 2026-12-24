# as and at a player who right-clicked some entity. Succeeds if it was a decoration that did something.
# #touch: they clicked a decoration, whether or not it does anything
tag @s add mobnet.xuser
scoreboard players set #handled mobnet.xid 0
execute as @e[type=interaction,tag=mobnet.xmas,distance=..12] if data entity @s interaction at @s run function mobnet:xmas/click_one
tag @s remove mobnet.xuser
execute if score #handled mobnet.xid matches 1 run return 1
return fail
