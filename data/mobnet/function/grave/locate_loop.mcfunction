execute unless data storage mobnet:tmp scan[0] run return 0
data modify storage mobnet:tmp gwho set from storage mobnet:tmp scan[0].owner
execute store success score #other mobnet.tmp run data modify storage mobnet:tmp gwho set from entity @s UUID
execute if score #other mobnet.tmp matches 0 run function mobnet:grave/locate_one with storage mobnet:tmp scan[0]
data remove storage mobnet:tmp scan[0]
function mobnet:grave/locate_loop
