# as and at the player being caught; the net is in $(slot) of the player tagged mobnet.user.
# A player can't be stored in an item, so they become a spectator who sees through the eyes of
# whoever carries the net (see player/tick). mobnet.caught links the two: it is also in the net.
tag @s remove mobnet.target
ride @s dismount
execute on passengers run ride @s dismount
scoreboard players add #next mobnet.caught 1
scoreboard players operation @s mobnet.caught = #next mobnet.caught
execute store result score @s mobnet.mode run data get entity @s playerGameType
scoreboard players set @s mobnet.relink 0
scoreboard players set @s mobnet.nettime 0
scoreboard players reset @s mobnet.left
data remove storage mobnet:tmp mob
data modify storage mobnet:tmp id set value "minecraft:player"
execute store result storage mobnet:tmp pid int 1 run scoreboard players get @s mobnet.caught
# The item modifier runs as this player, so the net's name shows theirs.
$item modify entity @a[tag=mobnet.user,limit=1] $(slot) mobnet:fill
function mobnet:capture/set_model with storage mobnet:tmp
function mobnet:player/set_pid with storage mobnet:tmp
particle minecraft:poof ~ ~0.5 ~ 0.3 0.3 0.3 0.02 12
playsound minecraft:item.bundle.insert player @a ~ ~ ~ 1 0.8
tellraw @s ["",{"selector":"@a[tag=mobnet.user,limit=1]"},{"text":" caught you in a net! You get out when they release you or let go of the net.","color":"gray"}]
gamemode spectator @s
