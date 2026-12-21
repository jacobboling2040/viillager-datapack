# as the ghast, at a door, bed or tall plant that just joined: a neighbour of the same kind joins too
scoreboard players operation #px mobnet.tmp = #cx mobnet.tmp
scoreboard players operation #py mobnet.tmp = #cy mobnet.tmp
scoreboard players operation #pz mobnet.tmp = #cz mobnet.tmp
execute positioned ~ ~1 ~ if block ~ ~ ~ #mobnet:ship_pair run function mobnet:ship/pair_add {x:0,y:1,z:0}
execute positioned ~ ~-1 ~ if block ~ ~ ~ #mobnet:ship_pair run function mobnet:ship/pair_add {x:0,y:-1,z:0}
execute positioned ~1 ~ ~ if block ~ ~ ~ #minecraft:beds run function mobnet:ship/pair_add {x:1,y:0,z:0}
execute positioned ~-1 ~ ~ if block ~ ~ ~ #minecraft:beds run function mobnet:ship/pair_add {x:-1,y:0,z:0}
execute positioned ~ ~ ~1 if block ~ ~ ~ #minecraft:beds run function mobnet:ship/pair_add {x:0,y:0,z:1}
execute positioned ~ ~ ~-1 if block ~ ~ ~ #minecraft:beds run function mobnet:ship/pair_add {x:0,y:0,z:-1}
