# every second: take one extra second off every villager's breeding cooldown and add one extra
# second to every baby's growth, so both run twice as fast (vanilla: 5 minutes between breedings
# and 20 minutes to grow up; here 2.5 and 10).
scoreboard players set #breed mobnet.tmp 0
execute as @e[type=minecraft:villager] run function mobnet:villager/breed_one
