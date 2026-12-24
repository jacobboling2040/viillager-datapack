# the star a player put on (the one the tree came with belongs to the tree)
data remove storage mobnet:xmas s
execute as @e[type=item_display,tag=mobnet.xstar,distance=..12] if score @s mobnet.xid = #id mobnet.xid run data modify storage mobnet:xmas s set from entity @s data
execute if data storage mobnet:xmas s.color unless entity @a[tag=mobnet.xuser,gamemode=creative] run function mobnet:xmas/tree/drop_star_item with storage mobnet:xmas s
