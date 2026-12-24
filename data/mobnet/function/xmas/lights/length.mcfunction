# #len = length of (#qx, #qy, #qz), by Newton's method
scoreboard players operation #qx mobnet.xid *= #qx mobnet.xid
scoreboard players operation #qy mobnet.xid *= #qy mobnet.xid
scoreboard players operation #qz mobnet.xid *= #qz mobnet.xid
scoreboard players operation #qx mobnet.xid += #qy mobnet.xid
scoreboard players operation #qx mobnet.xid += #qz mobnet.xid
scoreboard players set #len mobnet.xid 1700
scoreboard players set #two mobnet.xid 2
scoreboard players set #k mobnet.xid 12
function mobnet:xmas/lights/newton
