# is there a wall to hang on? The one in front of the player if possible, or any other; sets #face to it
execute if score #face mobnet.xid matches 0 unless block ~ ~ ~1 #mobnet:passable run return 1
execute if score #face mobnet.xid matches 1 unless block ~-1 ~ ~ #mobnet:passable run return 1
execute if score #face mobnet.xid matches 2 unless block ~ ~ ~-1 #mobnet:passable run return 1
execute if score #face mobnet.xid matches 3 unless block ~1 ~ ~ #mobnet:passable run return 1
execute unless block ~ ~ ~1 #mobnet:passable run return run execute store success score #face mobnet.xid run return fail
execute unless block ~-1 ~ ~ #mobnet:passable run return run scoreboard players set #face mobnet.xid 1
execute unless block ~ ~ ~-1 #mobnet:passable run return run scoreboard players set #face mobnet.xid 2
execute unless block ~1 ~ ~ #mobnet:passable run return run scoreboard players set #face mobnet.xid 3
return fail
