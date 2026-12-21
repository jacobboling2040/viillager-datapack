# (players add can't take a negative number, so set and sum)
$scoreboard players set #d mobnet.tmp $(x)
scoreboard players operation #cx mobnet.tmp += #d mobnet.tmp
$scoreboard players set #d mobnet.tmp $(y)
scoreboard players operation #cy mobnet.tmp += #d mobnet.tmp
$scoreboard players set #d mobnet.tmp $(z)
scoreboard players operation #cz mobnet.tmp += #d mobnet.tmp
execute if function mobnet:ship/rel if function mobnet:ship/room unless function mobnet:ship/has_sa run function mobnet:ship/add
scoreboard players operation #cx mobnet.tmp = #px mobnet.tmp
scoreboard players operation #cy mobnet.tmp = #py mobnet.tmp
scoreboard players operation #cz mobnet.tmp = #pz mobnet.tmp
