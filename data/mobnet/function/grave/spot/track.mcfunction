# as and at a player on the ground, every second: remember this spot if a grave could stand
# here, so a death in the void can put the grave back where they last stood safely
execute align xyz positioned ~0.5 ~ ~0.5 unless function mobnet:grave/spot/ok run return fail
execute store result score @s mobnet.sx run data get entity @s Pos[0]
execute store result score @s mobnet.sy run data get entity @s Pos[1]
execute store result score @s mobnet.sz run data get entity @s Pos[2]
execute store result score @s mobnet.sd run function mobnet:grave/spot/dim
scoreboard players set @s mobnet.sok 1
