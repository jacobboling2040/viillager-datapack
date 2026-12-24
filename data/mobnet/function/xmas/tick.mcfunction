# new snowballs: ornaments and Blizzard shots get a marker riding on them, which stays behind where they hit
execute as @e[type=snowball,tag=!mobnet.xseen] at @s run function mobnet:xmas/thrown
execute as @e[tag=mobnet.xtick] at @s run function mobnet:xmas/tick_one
# bells on sleigh harnesses
scoreboard players add #bells mobnet.xid 1
execute if score #bells mobnet.xid matches 10.. as @e[type=happy_ghast,tag=mobnet.ridden] if data entity @s equipment.body.components."minecraft:custom_data".mobnet.sleigh at @s run function mobnet:xmas/jingle
execute if score #bells mobnet.xid matches 10.. run scoreboard players set #bells mobnet.xid 0
