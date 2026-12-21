# at the new block (aligned to its corner)
summon minecraft:marker ~ ~ ~ {Tags:["mobnet.cell"]}
execute store result score #cx mobnet.tmp run data get entity @e[type=minecraft:marker,tag=mobnet.cell,limit=1] Pos[0]
execute store result score #cy mobnet.tmp run data get entity @e[type=minecraft:marker,tag=mobnet.cell,limit=1] Pos[1]
execute store result score #cz mobnet.tmp run data get entity @e[type=minecraft:marker,tag=mobnet.cell,limit=1] Pos[2]
kill @e[type=minecraft:marker,tag=mobnet.cell]
execute as @e[type=minecraft:happy_ghast,tag=mobnet.ship,distance=..24,sort=nearest] if function mobnet:ship/join run return 1
return fail
