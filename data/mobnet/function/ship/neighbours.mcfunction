# sn: block sa and the coordinates either side of it, for touches
data modify storage mobnet:tmp sn set from storage mobnet:tmp sa
execute store result storage mobnet:tmp sn.xp int 1 run scoreboard players add #rx mobnet.tmp 1
execute store result storage mobnet:tmp sn.xm int 1 run scoreboard players remove #rx mobnet.tmp 2
scoreboard players add #rx mobnet.tmp 1
execute store result storage mobnet:tmp sn.yp int 1 run scoreboard players add #ry mobnet.tmp 1
execute store result storage mobnet:tmp sn.ym int 1 run scoreboard players remove #ry mobnet.tmp 2
scoreboard players add #ry mobnet.tmp 1
execute store result storage mobnet:tmp sn.zp int 1 run scoreboard players add #rz mobnet.tmp 1
execute store result storage mobnet:tmp sn.zm int 1 run scoreboard players remove #rz mobnet.tmp 2
scoreboard players add #rz mobnet.tmp 1
