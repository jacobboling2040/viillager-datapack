scoreboard players remove @a[scores={mobnet.cooldown=1..}] mobnet.cooldown 1
execute as @a[scores={mobnet.use=1..}] at @s run function mobnet:used
execute as @a[scores={mobnet.death=1..}] at @s run function mobnet:grave/died
# players caught in a net (after deaths, which take the net off its carrier)
execute as @a[scores={mobnet.caught=1..}] at @s run function mobnet:player/tick
execute as @e[type=interaction,tag=mobnet.grave] if data entity @s attack at @s run function mobnet:grave/hit
# new graves, and ones made before this existed, get the gravestone Bedrock players see
execute as @e[type=item_display,tag=mobnet.grave_model,tag=!mobnet.has_bedrock] at @s run function mobnet:grave/bedrock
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

# happy ghasts: twice as fast with a player on board, standing still when empty
execute as @e[type=minecraft:happy_ghast,tag=!mobnet.ridden] if function mobnet:ghast/has_rider run function mobnet:ghast/ride_on
execute as @e[type=minecraft:happy_ghast,tag=!mobnet.still] unless function mobnet:ghast/has_rider run function mobnet:ghast/ride_off

# happy ghasts cannot suffocate inside blocks
execute as @e[type=minecraft:happy_ghast,tag=!mobnet.no_suffocation] run function mobnet:ghast/no_suffocation

# happy ghast ships: switched OFF. Blocks already placed stay where they are, but nothing follows a
# ghast and no click box appears. To turn them back on, remove the # from the next line.
#function mobnet:ship/tick

# villagers can breed again twice as fast
scoreboard players add #breed mobnet.tmp 1
execute if score #breed mobnet.tmp matches 20.. run function mobnet:villager/breed_cooldown

function mobnet:gun/tick

function mobnet:xmas/tick
