# Run as and at the player. Finds the mob (or other player) the player is looking at and puts it in the net in $(slot).
$data modify storage mobnet:tmp slot set value "$(slot)"
execute as @e[distance=..6,type=!#mobnet:uncatchable] if data entity @s Health run function mobnet:capture/check
execute as @a[distance=..6,tag=!mobnet.user,gamemode=!spectator,nbt=!{Health:0.0f}] run function mobnet:capture/check
execute as @e[type=!minecraft:player,tag=mobnet.target,distance=..6,limit=1] at @s run function mobnet:capture/take with storage mobnet:tmp
execute as @a[tag=mobnet.target,distance=..6,limit=1] at @s run function mobnet:player/catch with storage mobnet:tmp
tag @e[tag=mobnet.target] remove mobnet.target
