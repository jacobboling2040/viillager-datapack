scoreboard players remove @a[scores={mobnet.cooldown=1..}] mobnet.cooldown 1
execute as @a[scores={mobnet.use=1..}] at @s run function mobnet:used
execute as @a[scores={mobnet.death=1..}] at @s run function mobnet:grave/died
execute as @e[type=interaction,tag=mobnet.grave] if data entity @s attack at @s run function mobnet:grave/hit
# once a second, remember where each player last stood safely (for graves after a void death)
scoreboard players add #safe mobnet.tmp 1
execute if score #safe mobnet.tmp matches 20.. as @a[gamemode=!spectator,predicate=mobnet:on_ground] at @s run function mobnet:grave/spot/track
execute if score #safe mobnet.tmp matches 20.. run scoreboard players set #safe mobnet.tmp 0
scoreboard players enable @a mobnet.graves
execute as @a[scores={mobnet.graves=1..}] run function mobnet:grave/locate
# creepers: mob_griefing stays on for villagers, but goes off while a creeper is near a player,
# the only time one can explode, so its blast spares blocks (see README)
scoreboard players set #creeper_near mobnet.tmp 0
execute as @a at @s if entity @e[type=minecraft:creeper,distance=..16] run scoreboard players set #creeper_near mobnet.tmp 1
execute if score #creeper_near mobnet.tmp matches 1 unless score #griefing mobnet.tmp matches 0 run function mobnet:griefing/off
execute if score #creeper_near mobnet.tmp matches 0 unless score #griefing mobnet.tmp matches 1 run function mobnet:griefing/on
function mobnet:harvest/tick
function mobnet:xpbottle/tick
scoreboard players add #restock mobnet.tmp 1
execute if score #restock mobnet.tmp matches 6000.. run function mobnet:villager/restock
