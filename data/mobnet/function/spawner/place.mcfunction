# as a player who just placed a silk-touched spawner: find it along their view and set its mob
$data modify storage mobnet:tmp spawner.id set value "$(id)"
scoreboard players set #steps mobnet.tmp 0
execute anchored eyes positioned ^ ^ ^ run function mobnet:spawner/ray
