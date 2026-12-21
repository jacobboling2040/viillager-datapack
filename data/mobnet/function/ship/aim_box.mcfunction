# at the free space: keep the box that is already here, or put one here, for this ghast
execute store success score #had mobnet.tmp run tag @e[type=minecraft:interaction,tag=mobnet.ship_box,distance=..0.1] add mobnet.keep
execute if score #had mobnet.tmp matches 0 run summon minecraft:interaction ~ ~ ~ {Tags:["mobnet.ship_box","mobnet.keep","mobnet.new"],width:1.0f,height:1.0f,response:true}
scoreboard players operation @e[type=minecraft:interaction,tag=mobnet.ship_box,distance=..0.1] mobnet.ship = @e[type=minecraft:happy_ghast,tag=mobnet.aim,limit=1] mobnet.ship
particle minecraft:end_rod ~ ~0.5 ~ 0.25 0.25 0.25 0 1 normal @a[distance=..8]
