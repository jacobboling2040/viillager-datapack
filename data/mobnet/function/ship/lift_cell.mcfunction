# a block that was broken (or washed away), or is in a chunk that isn't loaded, stays behind
scoreboard players set #ok mobnet.tmp 0
$execute positioned ~$(x) ~$(y) ~$(z) unless block ~ ~ ~ #mobnet:ship_gone store success score #ok mobnet.tmp run clone ~ ~ ~ ~ ~ ~ to minecraft:overworld ~$(hx) ~$(hy) ~$(hz) strict replace move
execute if score #ok mobnet.tmp matches 1 run return 1
return fail
