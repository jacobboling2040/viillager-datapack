# /trigger mobnet.graves — as a player: list where their graves are
scoreboard players reset @s mobnet.graves
scoreboard players set #found mobnet.tmp 0
data modify storage mobnet:tmp scan set from storage mobnet:graves list
function mobnet:grave/locate_loop
execute if score #found mobnet.tmp matches 0 run tellraw @s {text:"You have no graves.",color:"gray"}
