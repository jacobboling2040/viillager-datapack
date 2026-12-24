# put/<id> makes the click box (interaction), the model (item display) and the marker block
$function mobnet:xmas/put/$(id)
execute unless entity @e[tag=mobnet.xnew,distance=..9,limit=1] run return fail
scoreboard players add #next mobnet.xid 1
scoreboard players operation @e[tag=mobnet.xnew,distance=..9] mobnet.xid = #next mobnet.xid
execute as @e[type=item_display,tag=mobnet.xnew,distance=..9] store result entity @s Rotation[0] float 90 run scoreboard players get #face mobnet.xid
tag @e[tag=mobnet.xnew,distance=..9] remove mobnet.xnew
$execute unless entity @s[gamemode=creative] run item modify entity @s $(slot) mobnet:take_one
playsound minecraft:block.wood.place block @a ~ ~ ~ 1 1.2
playsound minecraft:block.amethyst_block.chime block @a ~ ~ ~ 1 1.4
particle minecraft:snowflake ~ ~0.6 ~ 0.4 0.4 0.4 0.02 10
