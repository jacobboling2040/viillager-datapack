# from point i (#px #py #pz) to point i + 1 (#ex #ey #ez): one piece, centred between them
scoreboard players add #i mobnet.xid 1
scoreboard players operation #ex mobnet.xid = #dx mobnet.xid
scoreboard players operation #ex mobnet.xid *= #i mobnet.xid
scoreboard players operation #ex mobnet.xid /= #n mobnet.xid
scoreboard players operation #ex mobnet.xid += #ax mobnet.xid
scoreboard players operation #ey mobnet.xid = #dy mobnet.xid
scoreboard players operation #ey mobnet.xid *= #i mobnet.xid
scoreboard players operation #ey mobnet.xid /= #n mobnet.xid
scoreboard players operation #ey mobnet.xid += #ay mobnet.xid
scoreboard players operation #ez mobnet.xid = #dz mobnet.xid
scoreboard players operation #ez mobnet.xid *= #i mobnet.xid
scoreboard players operation #ez mobnet.xid /= #n mobnet.xid
scoreboard players operation #ez mobnet.xid += #az mobnet.xid
scoreboard players operation #s mobnet.xid = #n mobnet.xid
scoreboard players operation #s mobnet.xid -= #i mobnet.xid
scoreboard players operation #s mobnet.xid *= #i mobnet.xid
scoreboard players operation #s mobnet.xid *= #sag mobnet.xid
scoreboard players set #c mobnet.xid 4
scoreboard players operation #s mobnet.xid *= #c mobnet.xid
scoreboard players operation #s mobnet.xid /= #n mobnet.xid
scoreboard players operation #s mobnet.xid /= #n mobnet.xid
scoreboard players operation #ey mobnet.xid -= #s mobnet.xid
scoreboard players operation #qx mobnet.xid = #ex mobnet.xid
scoreboard players operation #qx mobnet.xid -= #px mobnet.xid
scoreboard players operation #qy mobnet.xid = #ey mobnet.xid
scoreboard players operation #qy mobnet.xid -= #py mobnet.xid
scoreboard players operation #qz mobnet.xid = #ez mobnet.xid
scoreboard players operation #qz mobnet.xid -= #pz mobnet.xid
function mobnet:xmas/lights/length
execute store result storage mobnet:xmas l.len double 0.01 run scoreboard players get #len mobnet.xid
execute store result storage mobnet:xmas l.x2 double 0.01 run scoreboard players get #ex mobnet.xid
scoreboard players operation #mx mobnet.xid = #ex mobnet.xid
scoreboard players operation #mx mobnet.xid += #px mobnet.xid
execute store result storage mobnet:xmas l.x double 0.005 run scoreboard players get #mx mobnet.xid
scoreboard players operation #px mobnet.xid = #ex mobnet.xid
execute store result storage mobnet:xmas l.y2 double 0.01 run scoreboard players get #ey mobnet.xid
scoreboard players operation #my mobnet.xid = #ey mobnet.xid
scoreboard players operation #my mobnet.xid += #py mobnet.xid
execute store result storage mobnet:xmas l.y double 0.005 run scoreboard players get #my mobnet.xid
scoreboard players operation #py mobnet.xid = #ey mobnet.xid
execute store result storage mobnet:xmas l.z2 double 0.01 run scoreboard players get #ez mobnet.xid
scoreboard players operation #mz mobnet.xid = #ez mobnet.xid
scoreboard players operation #mz mobnet.xid += #pz mobnet.xid
execute store result storage mobnet:xmas l.z double 0.005 run scoreboard players get #mz mobnet.xid
scoreboard players operation #pz mobnet.xid = #ez mobnet.xid
function mobnet:xmas/lights/piece with storage mobnet:xmas l
execute if score #i mobnet.xid < #n mobnet.xid run function mobnet:xmas/lights/step
