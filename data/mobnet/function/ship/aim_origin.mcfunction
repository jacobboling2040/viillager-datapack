# as the aimed-at ghast: its origin (a ship keeps the one its blocks are laid out from), and the
# corners of its hollow (no blocks: x,z -3..3, y -1..6 from the origin) and of the layer around it
execute unless entity @s[tag=mobnet.ship] run function mobnet:ship/origin_here
execute store result storage mobnet:tmp aim.cx int 1 run scoreboard players remove @s mobnet.ox 3
execute store result storage mobnet:tmp aim.sx int 1 run scoreboard players remove @s mobnet.ox 1
scoreboard players add @s mobnet.ox 4
execute store result storage mobnet:tmp aim.cy int 1 run scoreboard players remove @s mobnet.oy 1
execute store result storage mobnet:tmp aim.sy int 1 run scoreboard players remove @s mobnet.oy 1
scoreboard players add @s mobnet.oy 2
execute store result storage mobnet:tmp aim.cz int 1 run scoreboard players remove @s mobnet.oz 3
execute store result storage mobnet:tmp aim.sz int 1 run scoreboard players remove @s mobnet.oz 1
scoreboard players add @s mobnet.oz 4
execute unless score @s mobnet.ship = @s mobnet.ship store result score @s mobnet.ship run scoreboard players add #ship_next mobnet.tmp 1
