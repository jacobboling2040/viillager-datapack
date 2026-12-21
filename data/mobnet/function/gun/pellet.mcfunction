# one bullet or pellet from the eyes, turned by a random part of the spread
scoreboard players remove #pellets mobnet.gun 1
execute store result score #x mobnet.gun run random value -1000..1000
execute store result score #y mobnet.gun run random value -1000..1000
scoreboard players operation #x mobnet.gun *= #spread mobnet.gun
scoreboard players operation #y mobnet.gun *= #spread mobnet.gun
execute store result storage mobnet:gun b.x double 0.00001 run scoreboard players get #x mobnet.gun
execute store result storage mobnet:gun b.y double 0.00001 run scoreboard players get #y mobnet.gun
execute store result score #steps mobnet.gun run data get storage mobnet:gun s.steps
scoreboard players set #power mobnet.gun 100
scoreboard players set #in mobnet.gun 0
scoreboard players set #hit mobnet.gun 0
scoreboard players set #trace mobnet.gun 4
function mobnet:gun/aim_ray with storage mobnet:gun b
execute if score #pellets mobnet.gun matches 1.. run function mobnet:gun/pellet
