# anyone standing on (or inside) the ship's blocks, which are in the hangar right now, moves with it.
# Riders of other things move with what they ride, so only that is moved.
$execute as @e[x=$(bx),y=$(by),z=$(bz),dx=26,dy=28,dz=26,tag=!mobnet.self,predicate=!mobnet:riding] at @s positioned ~$(hx) ~$(hy) ~$(hz) in minecraft:overworld if function mobnet:ship/on_board run tag @s add mobnet.carry
$execute as @e[tag=mobnet.carry] at @s run tp @s ~$(dx) ~$(dy) ~$(dz)
tag @e[tag=mobnet.carry] remove mobnet.carry
