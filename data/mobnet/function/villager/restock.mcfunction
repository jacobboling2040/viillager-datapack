# every 5 minutes, all loaded villagers restock every trade (vanilla: up to twice a day, at their job site)
scoreboard players set #restock mobnet.tmp 0
execute as @e[type=minecraft:villager] if data entity @s Offers.Recipes[0] run data modify entity @s Offers.Recipes[].uses set value 0
