execute if score #len mobnet.xid matches ..0 run return run scoreboard players set #len mobnet.xid 1
scoreboard players operation #t mobnet.xid = #qx mobnet.xid
scoreboard players operation #t mobnet.xid /= #len mobnet.xid
scoreboard players operation #len mobnet.xid += #t mobnet.xid
scoreboard players operation #len mobnet.xid /= #two mobnet.xid
scoreboard players remove #k mobnet.xid 1
execute if score #k mobnet.xid matches 1.. run function mobnet:xmas/lights/newton
