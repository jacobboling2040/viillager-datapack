# as and at a present opened by whoever it is for
data modify storage mobnet:xmas items set from entity @s data.items
execute if data storage mobnet:xmas items[0] run function mobnet:xmas/present/spill
particle minecraft:firework ~ ~0.5 ~ 0.2 0.2 0.2 0.12 30
particle minecraft:happy_villager ~ ~0.6 ~ 0.4 0.4 0.4 0 12
playsound minecraft:entity.firework_rocket.twinkle block @a ~ ~ ~ 1 1.2
playsound minecraft:entity.player.levelup block @a ~ ~ ~ 0.6 1.5
title @a[tag=mobnet.xuser] actionbar {text:"Merry Christmas!",color:"gold"}
function mobnet:xmas/clear
