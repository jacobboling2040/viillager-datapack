# as the player, at the exact point they clicked: the first or second end of a string of lights
function mobnet:xmas/pid
tag @e[type=interaction,tag=mobnet.xmine] remove mobnet.xmine
execute as @e[type=interaction,tag=mobnet.xstart] if score @s mobnet.xpid = @a[tag=mobnet.xuser,limit=1] mobnet.xpid run tag @s add mobnet.xmine
execute unless entity @e[type=interaction,tag=mobnet.xmine] run return run function mobnet:xmas/lights/start
execute if entity @e[type=interaction,tag=mobnet.xmine,distance=..0.7] run return run function mobnet:xmas/lights/cancel
execute if entity @e[type=interaction,tag=mobnet.xmine,distance=..16.2] run return run function mobnet:xmas/lights/span
# too far from the first end: start again from here
function mobnet:xmas/lights/forget
function mobnet:xmas/lights/start
title @s actionbar {text:"Too far from the first end (16 blocks at most), so this is the new first end",color:"yellow"}
