# as and at a caught player whose 5 minutes are up; the net's carrier is tagged mobnet.carrier
tellraw @a[tag=mobnet.carrier] ["",{"selector":"@s"},{"text":" got out of your net: 5 minutes is the limit.","color":"gray"}]
tellraw @s {"text":"Your 5 minutes in the net are up.","color":"gray"}
function mobnet:player/escape
