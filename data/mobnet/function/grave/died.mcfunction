# as a player who just died, at their death spot (keep_inventory leaves their items on them)
scoreboard players reset @s mobnet.death
data remove storage mobnet:tmp g
data modify storage mobnet:tmp g.inv set from entity @s Inventory
data modify storage mobnet:tmp g.eq set from entity @s equipment
execute store result storage mobnet:tmp g.levels int 1 run xp query @s levels
execute store result storage mobnet:tmp g.points int 1 run xp query @s points
data modify storage mobnet:tmp g.owner set from entity @s UUID
data modify storage mobnet:tmp g.dim set from entity @s LastDeathLocation.dimension

# Curse of Vanishing items are destroyed, as in vanilla
data remove storage mobnet:tmp g.inv[{components:{"minecraft:enchantments":{"minecraft:vanishing_curse":1}}}]
execute if data storage mobnet:tmp g.eq.head.components."minecraft:enchantments"."minecraft:vanishing_curse" run data remove storage mobnet:tmp g.eq.head
execute if data storage mobnet:tmp g.eq.chest.components."minecraft:enchantments"."minecraft:vanishing_curse" run data remove storage mobnet:tmp g.eq.chest
execute if data storage mobnet:tmp g.eq.legs.components."minecraft:enchantments"."minecraft:vanishing_curse" run data remove storage mobnet:tmp g.eq.legs
execute if data storage mobnet:tmp g.eq.feet.components."minecraft:enchantments"."minecraft:vanishing_curse" run data remove storage mobnet:tmp g.eq.feet
execute if data storage mobnet:tmp g.eq.offhand.components."minecraft:enchantments"."minecraft:vanishing_curse" run data remove storage mobnet:tmp g.eq.offhand

clear @s
xp set @s 0 points
xp set @s 0 levels

# nothing worth a grave
execute store result score #n mobnet.tmp run data get storage mobnet:tmp g.inv
execute store result score #e mobnet.tmp run data get storage mobnet:tmp g.eq
scoreboard players operation #n mobnet.tmp += #e mobnet.tmp
execute store result score #e mobnet.tmp run data get storage mobnet:tmp g.levels
scoreboard players operation #n mobnet.tmp += #e mobnet.tmp
execute store result score #e mobnet.tmp run data get storage mobnet:tmp g.points
scoreboard players operation #n mobnet.tmp += #e mobnet.tmp
execute if score #n mobnet.tmp matches 0 run return 0

# fell out of the world: put the grave at the top of the column (or the floor of the world)
execute store result score #y mobnet.tmp run data get entity @s Pos[1]
scoreboard players set #void mobnet.tmp 0
execute if dimension minecraft:overworld if score #y mobnet.tmp matches ..-65 run scoreboard players set #void mobnet.tmp 1
execute unless dimension minecraft:overworld if score #y mobnet.tmp matches ..-1 run scoreboard players set #void mobnet.tmp 1
execute if score #void mobnet.tmp matches 1 positioned over world_surface align xyz positioned ~0.5 ~ ~0.5 run return run function mobnet:grave/make
execute align xyz positioned ~0.5 ~ ~0.5 run function mobnet:grave/make
