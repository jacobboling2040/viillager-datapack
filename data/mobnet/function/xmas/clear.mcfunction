# remove every part of decoration #id and the blocks that marked it
execute as @e[tag=mobnet.xmas,distance=..24] if score @s mobnet.xid = #id mobnet.xid at @s run function mobnet:xmas/clear_one
