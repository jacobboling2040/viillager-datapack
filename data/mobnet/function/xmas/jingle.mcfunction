# as and at a ridden happy ghast in a sleigh harness, twice a second: only while it moves
execute store result score #x mobnet.xid run data get entity @s Pos[0] 4
execute store result score #y mobnet.xid run data get entity @s Pos[2] 4
scoreboard players operation #x mobnet.xid += #y mobnet.xid
execute if score #x mobnet.xid = @s mobnet.xto run return 0
scoreboard players operation @s mobnet.xto = #x mobnet.xid
playsound minecraft:block.note_block.bell neutral @a ~ ~ ~ 0.5 1.8
playsound minecraft:block.chain.step neutral @a ~ ~ ~ 0.4 1.9
particle minecraft:snowflake ~ ~1 ~ 1.4 0.3 1.4 0.02 8
