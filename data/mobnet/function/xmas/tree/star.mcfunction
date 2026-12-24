# as and at a tree's click box: swap the star on top for the one the player holds
scoreboard players set #handled mobnet.xid 1
scoreboard players operation #id mobnet.xid = @s mobnet.xid
function mobnet:xmas/tree/drop_star
data modify storage mobnet:xmas s set value {}
data modify storage mobnet:xmas s.color set from entity @a[tag=mobnet.xuser,limit=1] SelectedItem.components."minecraft:custom_data".mobnet.xmas.star
execute as @e[type=item_display,tag=mobnet.xstar,distance=..12] if score @s mobnet.xid = #id mobnet.xid run function mobnet:xmas/tree/set_star with storage mobnet:xmas s
execute as @a[tag=mobnet.xuser,gamemode=!creative,limit=1] run item modify entity @s weapon.mainhand mobnet:take_one
playsound minecraft:block.amethyst_block.chime block @a ~ ~ ~ 1 1.8
