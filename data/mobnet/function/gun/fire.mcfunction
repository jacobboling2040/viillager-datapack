execute store result score @s mobnet.cd run data get storage mobnet:gun s.every
execute if data storage mobnet:gun s{auto:0} run scoreboard players set @s mobnet.hold 1
scoreboard players remove #ammo mobnet.gun 1
execute store result storage mobnet:gun g.ammo int 1 run scoreboard players get #ammo mobnet.gun
function mobnet:gun/save_ammo with storage mobnet:gun g

execute store result score #damage mobnet.gun run data get storage mobnet:gun s.damage
execute store result score #head mobnet.gun run data get storage mobnet:gun s.head
execute store result score #pellets mobnet.gun run data get storage mobnet:gun s.pellets
execute store result score #kick mobnet.gun run data get storage mobnet:gun s.kick
execute store result score #spread mobnet.gun run data get storage mobnet:gun s.hip
execute if entity @s[tag=mobnet.aim] store result score #spread mobnet.gun run data get storage mobnet:gun s.aim
execute if entity @s[tag=mobnet.aim] if data storage mobnet:gun g{reddot:1} run scoreboard players operation #spread mobnet.gun /= #2 mobnet.gun
execute if data storage mobnet:gun g{supp:1} run scoreboard players operation #damage mobnet.gun *= #85 mobnet.gun
execute unless data storage mobnet:gun g{supp:1} run scoreboard players operation #damage mobnet.gun *= #100 mobnet.gun
execute if data storage mobnet:gun g{grip:1} run scoreboard players operation #kick mobnet.gun *= #60 mobnet.gun
execute if data storage mobnet:gun g{grip:1} run scoreboard players operation #kick mobnet.gun /= #100 mobnet.gun

execute unless data storage mobnet:gun g{supp:1} run function mobnet:gun/bang with storage mobnet:gun s
execute if data storage mobnet:gun g{supp:1} run playsound mobnet:gun.suppressed player @a ~ ~ ~ 1
execute unless data storage mobnet:gun g{supp:1} unless data storage mobnet:gun s{snow:1} anchored eyes positioned ^-0.25 ^-0.2 ^1.4 run particle minecraft:small_flame ~ ~ ~ 0.02 0.02 0.02 0.01 2
execute anchored eyes positioned ^-0.25 ^-0.2 ^1.5 run particle minecraft:smoke ~ ~ ~ 0.02 0.02 0.02 0.01 2

tag @s add mobnet.shooter
execute if data storage mobnet:gun s{snow:1} anchored eyes positioned ^ ^ ^ run function mobnet:gun/snow
execute unless data storage mobnet:gun s{snow:1} anchored eyes positioned ^ ^ ^ run function mobnet:gun/pellet
tag @s remove mobnet.shooter

# recoil: up by the kick, sideways by up to a third of it
execute store result storage mobnet:gun b.up double 0.01 run scoreboard players get #kick mobnet.gun
execute store result score #side mobnet.gun run random value -33..33
scoreboard players operation #side mobnet.gun *= #kick mobnet.gun
execute store result storage mobnet:gun b.side double 0.0001 run scoreboard players get #side mobnet.gun
function mobnet:gun/recoil with storage mobnet:gun b
function mobnet:gun/show_now
