# the Blizzard: a real snowball from the eyes instead of a bullet. As the shooter, at their eyes.
summon minecraft:marker ~ ~ ~ {Tags:["mobnet.point"]}
execute store result score #x mobnet.gun run data get entity @e[type=minecraft:marker,tag=mobnet.point,limit=1] Pos[0] 1000
execute store result score #y mobnet.gun run data get entity @e[type=minecraft:marker,tag=mobnet.point,limit=1] Pos[1] 1000
execute store result score #z mobnet.gun run data get entity @e[type=minecraft:marker,tag=mobnet.point,limit=1] Pos[2] 1000
tp @e[type=minecraft:marker,tag=mobnet.point,limit=1] ^ ^ ^1.8
execute store result score #x2 mobnet.gun run data get entity @e[type=minecraft:marker,tag=mobnet.point,limit=1] Pos[0] 1000
execute store result score #y2 mobnet.gun run data get entity @e[type=minecraft:marker,tag=mobnet.point,limit=1] Pos[1] 1000
execute store result score #z2 mobnet.gun run data get entity @e[type=minecraft:marker,tag=mobnet.point,limit=1] Pos[2] 1000
kill @e[type=minecraft:marker,tag=mobnet.point]
scoreboard players operation #x2 mobnet.gun -= #x mobnet.gun
scoreboard players operation #y2 mobnet.gun -= #y mobnet.gun
scoreboard players operation #z2 mobnet.gun -= #z mobnet.gun
summon snowball ~ ~-0.1 ~ {Tags:["mobnet.xshot","mobnet.xfresh"]}
data modify entity @e[type=snowball,tag=mobnet.xfresh,limit=1] Owner set from entity @s UUID
execute store result storage mobnet:gun m.x double 0.001 run scoreboard players get #x2 mobnet.gun
execute store result storage mobnet:gun m.y double 0.001 run scoreboard players get #y2 mobnet.gun
execute store result storage mobnet:gun m.z double 0.001 run scoreboard players get #z2 mobnet.gun
data modify storage mobnet:gun m.v set value [0d,0d,0d]
data modify storage mobnet:gun m.v[0] set from storage mobnet:gun m.x
data modify storage mobnet:gun m.v[1] set from storage mobnet:gun m.y
data modify storage mobnet:gun m.v[2] set from storage mobnet:gun m.z
data modify entity @e[type=snowball,tag=mobnet.xfresh,limit=1] Motion set from storage mobnet:gun m.v
tag @e[type=snowball,tag=mobnet.xfresh] remove mobnet.xfresh
