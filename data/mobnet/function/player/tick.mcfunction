# as and at a caught player, every tick: stay with whoever carries the net, or get out.
# someone changed their game mode by hand: they are out
execute unless entity @s[gamemode=spectator] run return run scoreboard players reset @s mobnet.caught
execute store result storage mobnet:tmp caught.pid int 1 run scoreboard players get @s mobnet.caught
function mobnet:player/find with storage mobnet:tmp caught
# 5 minutes (6000 ticks online) is the longest anyone stays in a net
scoreboard players add @s mobnet.nettime 1
execute if entity @a[tag=mobnet.carrier] if score @s mobnet.nettime matches ..5999 run function mobnet:player/follow
execute if entity @a[tag=mobnet.carrier] if score @s mobnet.nettime matches 6000.. run function mobnet:player/time_up
execute unless entity @a[tag=mobnet.carrier] run function mobnet:player/escape
tag @a[tag=mobnet.carrier] remove mobnet.carrier
