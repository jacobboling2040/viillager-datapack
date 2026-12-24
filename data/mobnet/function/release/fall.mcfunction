# Moves down to the floor, at most 6 blocks, then spawns the mob.
scoreboard players remove #fall mobnet.tmp 1
execute if score #fall mobnet.tmp matches 1.. positioned ~ ~-0.25 ~ if block ~ ~ ~ #mobnet:passable run return run function mobnet:release/fall
execute if data storage mobnet:tmp net.pid run return run function mobnet:player/release with storage mobnet:tmp net
function mobnet:release/spawn with storage mobnet:tmp net
