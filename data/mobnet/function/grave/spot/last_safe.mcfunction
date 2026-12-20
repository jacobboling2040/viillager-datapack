# as the dead player: make the grave where they last stood safely, if that was in this
# dimension and a grave can still stand there
execute unless score @s mobnet.sok matches 1 run return fail
execute store result score #dim mobnet.tmp run function mobnet:grave/spot/dim
execute unless score #dim mobnet.tmp = @s mobnet.sd run return fail
execute store result storage mobnet:tmp gsafe.x int 1 run scoreboard players get @s mobnet.sx
execute store result storage mobnet:tmp gsafe.y int 1 run scoreboard players get @s mobnet.sy
execute store result storage mobnet:tmp gsafe.z int 1 run scoreboard players get @s mobnet.sz
return run function mobnet:grave/spot/at with storage mobnet:tmp gsafe
