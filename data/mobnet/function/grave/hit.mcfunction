# as a grave's interaction entity that was just punched
data remove storage mobnet:tmp g
scoreboard players operation #id mobnet.tmp = @s mobnet.grave
execute as @e[type=marker,tag=mobnet.grave_data] if score @s mobnet.grave = #id mobnet.tmp run data modify storage mobnet:tmp g set from entity @s data
execute on attacker run function mobnet:grave/try_open
data remove entity @s attack
