# as and at a caught player: nobody online carries their net (dropped, stored, carrier died or left),
# or their time is up (player/time_up).
# They come out right here, or where they last stood safely if this is lava or the void.
spectate
scoreboard players set #bad mobnet.tmp 0
execute store result score #y mobnet.tmp run data get entity @s Pos[1]
execute if dimension minecraft:overworld if score #y mobnet.tmp matches ..-65 run scoreboard players set #bad mobnet.tmp 1
execute unless dimension minecraft:overworld if score #y mobnet.tmp matches ..-1 run scoreboard players set #bad mobnet.tmp 1
execute if block ~ ~ ~ minecraft:lava run scoreboard players set #bad mobnet.tmp 1
execute if score #bad mobnet.tmp matches 1 if score @s mobnet.sok matches 1 run function mobnet:player/safe
function mobnet:player/restore
# the carrier may have been flying
effect give @s minecraft:slow_falling 10 0 true
execute at @s run playsound minecraft:item.bundle.drop_contents player @a ~ ~ ~ 1 1
tellraw @s {"text":"You got out of the net.","color":"gray"}
