function mobnet:xmas/lights/end
scoreboard players add #next mobnet.xid 1
scoreboard players operation @e[tag=mobnet.xnew,distance=..1] mobnet.xid = #next mobnet.xid
data modify entity @e[type=interaction,tag=mobnet.xnew,distance=..1,limit=1] data.xmas set value "lights_start"
scoreboard players operation @e[type=interaction,tag=mobnet.xnew,distance=..1] mobnet.xpid = @s mobnet.xpid
tag @e[type=interaction,tag=mobnet.xnew,distance=..1] add mobnet.xstart
tag @e[tag=mobnet.xnew,distance=..1] remove mobnet.xnew
title @s actionbar {text:"Now right-click where the other end goes, up to 16 blocks away",color:"gold"}
