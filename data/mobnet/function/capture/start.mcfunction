# Run as and at the player. Finds the mob the player is looking at and puts it in the net in $(slot).
$data modify storage mobnet:tmp slot set value "$(slot)"
execute as @e[distance=..6,type=!#mobnet:uncatchable] if data entity @s Health run function mobnet:capture/check
execute as @e[tag=mobnet.target,distance=..6,limit=1] at @s run function mobnet:capture/take with storage mobnet:tmp
tag @e[tag=mobnet.target] remove mobnet.target
