# as something the bullet touches, at the bullet. Players only if gun/pvp_on was run.
execute if score #hit mobnet.gun matches 1 run return 0
execute if entity @s[type=minecraft:player] unless score #pvp mobnet.gun matches 1 run return 0
execute if entity @s[type=minecraft:player,gamemode=!survival,gamemode=!adventure] run return 0
scoreboard players set #hit mobnet.gun 1
# pets stop the bullet but are not hurt
execute if data entity @s Owner run return 0
# headshot: the bullet is no lower than a quarter block below the target's eyes
summon minecraft:marker ~ ~ ~ {Tags:["mobnet.point"]}
execute store result score #y1 mobnet.gun run data get entity @e[type=minecraft:marker,tag=mobnet.point,limit=1] Pos[1] 100
execute at @s anchored eyes positioned ^ ^ ^ run tp @e[type=minecraft:marker,tag=mobnet.point] ~ ~ ~
execute store result score #y2 mobnet.gun run data get entity @e[type=minecraft:marker,tag=mobnet.point,limit=1] Pos[1] 100
kill @e[type=minecraft:marker,tag=mobnet.point]
scoreboard players remove #y2 mobnet.gun 25
# damage x 10, x 100 (suppressor), x power %, x head %
scoreboard players operation #d mobnet.gun = #damage mobnet.gun
scoreboard players operation #d mobnet.gun *= #power mobnet.gun
scoreboard players operation #d mobnet.gun /= #100 mobnet.gun
execute if score #y1 mobnet.gun >= #y2 mobnet.gun run scoreboard players operation #d mobnet.gun *= #head mobnet.gun
execute if score #y1 mobnet.gun >= #y2 mobnet.gun run scoreboard players operation #d mobnet.gun /= #100 mobnet.gun
execute store result storage mobnet:gun b.d double 0.001 run scoreboard players get #d mobnet.gun
execute if score #y1 mobnet.gun >= #y2 mobnet.gun run particle minecraft:crit ~ ~ ~ 0.1 0.1 0.1 0.3 8
execute if score #y1 mobnet.gun >= #y2 mobnet.gun as @a[tag=mobnet.shooter] at @s run playsound minecraft:entity.arrow.hit_player player @s ~ ~ ~ 0.4 1.6
execute unless score #y1 mobnet.gun >= #y2 mobnet.gun as @a[tag=mobnet.shooter] at @s run playsound minecraft:entity.arrow.hit_player player @s ~ ~ ~ 0.25 0.9
particle minecraft:damage_indicator ~ ~ ~ 0.05 0.05 0.05 0.1 1
function mobnet:gun/hurt with storage mobnet:gun b
