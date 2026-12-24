# as and at a present that was right-clicked
scoreboard players set #handled mobnet.xid 1
execute as @a[tag=mobnet.xuser,limit=1] run function mobnet:xmas/pid
execute as @a[tag=mobnet.xuser,limit=1] if score @s mobnet.cooldown matches 1.. run return 0
scoreboard players set @a[tag=mobnet.xuser] mobnet.cooldown 6
scoreboard players operation #id mobnet.xid = @s mobnet.xid
execute if score @s mobnet.xpid = @a[tag=mobnet.xuser,limit=1] mobnet.xpid run return run function mobnet:xmas/present/giver
execute if score @s mobnet.xto matches -1 run return run function mobnet:xmas/present/open
execute if score @s mobnet.xto = @a[tag=mobnet.xuser,limit=1] mobnet.xpid run return run function mobnet:xmas/present/open
title @a[tag=mobnet.xuser] actionbar {text:"This present is not for you",color:"red"}
