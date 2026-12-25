# as and at the player being dressed (tagged mobnet.target); who is using the kit is tagged mobnet.user, and can be the same player
scoreboard players set #put mobnet.tmp 0
function mobnet:makeover/wear/head
function mobnet:makeover/wear/chest
function mobnet:makeover/wear/legs
execute if score #put mobnet.tmp matches 0 run return 0
particle minecraft:heart ~ ~1.2 ~ 0.5 0.6 0.5 0 12
particle minecraft:poof ~ ~1 ~ 0.3 0.5 0.3 0.02 15
playsound minecraft:entity.player.levelup player @a ~ ~ ~ 0.6 1.6
playsound minecraft:entity.cat.ambient player @a ~ ~ ~ 1 1.4
execute if entity @s[tag=mobnet.user] run return run tellraw @a ["",{selector:"@s"},{text:" is a femboy now!",color:"light_purple"}]
tellraw @a ["",{selector:"@a[tag=mobnet.user,limit=1]"},{text:" turned ",color:"light_purple"},{selector:"@s"},{text:" into a femboy!",color:"light_purple"}]
