scoreboard players set #in mobnet.gun 1
scoreboard players operation #power mobnet.gun *= #60 mobnet.gun
scoreboard players operation #power mobnet.gun /= #100 mobnet.gun
particle minecraft:smoke ~ ~ ~ 0.05 0.05 0.05 0.02 2
playsound minecraft:block.wood.hit player @a ~ ~ ~ 0.8 1.2
