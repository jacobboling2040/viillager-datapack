# as a player: flash the jumpscare image on their screen with a creeper hiss and an explosion.
# Needs the Mob Net resource pack (the image lives in it). Run:
#   /execute as <player> run function mobnet:scare/flash
title @s times 0 30 20
title @s title {"text":"\ue000","font":"mobnet:jumpscare"}
title @s subtitle ""
execute at @s run playsound minecraft:entity.creeper.primed master @s ~ ~ ~ 4 0.6 1
execute at @s run playsound minecraft:entity.generic.explode master @s ~ ~ ~ 4 1 1
