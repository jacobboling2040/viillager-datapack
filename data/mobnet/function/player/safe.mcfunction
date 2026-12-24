# as a caught player: go back to where they last stood safely (kept by grave/spot/track)
execute store result storage mobnet:tmp psafe.x int 1 run scoreboard players get @s mobnet.sx
execute store result storage mobnet:tmp psafe.y int 1 run scoreboard players get @s mobnet.sy
execute store result storage mobnet:tmp psafe.z int 1 run scoreboard players get @s mobnet.sz
execute if score @s mobnet.sd matches 0 in minecraft:overworld run function mobnet:player/safe_at with storage mobnet:tmp psafe
execute if score @s mobnet.sd matches 1 in minecraft:the_nether run function mobnet:player/safe_at with storage mobnet:tmp psafe
execute if score @s mobnet.sd matches 2 in minecraft:the_end run function mobnet:player/safe_at with storage mobnet:tmp psafe
