# sneak next to (or on) an enchanting table holding empty bottles to bottle your XP
scoreboard players remove @a[scores={mobnet.xpcd=1..}] mobnet.xpcd 1
execute as @a[gamemode=!spectator,predicate=mobnet:sneaking_with_bottle] unless score @s mobnet.xpcd matches 1.. at @s if function mobnet:xpbottle/near_table run function mobnet:xpbottle/fill
