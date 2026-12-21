# as a ship's ghast, at it: move the ship when the ghast has moved into another block
execute unless score @s mobnet.ship = @s mobnet.ship run return run tag @s remove mobnet.ship
execute store result score #gx mobnet.tmp run data get entity @s Pos[0]
execute store result score #gy mobnet.tmp run data get entity @s Pos[1]
execute store result score #gz mobnet.tmp run data get entity @s Pos[2]
execute if score #gx mobnet.tmp = @s mobnet.ox if score #gy mobnet.tmp = @s mobnet.oy if score #gz mobnet.tmp = @s mobnet.oz run return 0
# blocked a moment ago: wait a few ticks before trying again
execute if score @s mobnet.wait matches 1.. run return run scoreboard players remove @s mobnet.wait 1
function mobnet:ship/move
