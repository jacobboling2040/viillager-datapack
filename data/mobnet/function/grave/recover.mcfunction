# For ops, if a grave was lost: give grave $(id) from the backup to whoever runs this, e.g.
#   /execute as <player> at @s run function mobnet:grave/recover {id:3}
# (list the backups with /data get storage mobnet:backup graves)
data remove storage mobnet:tmp g
$data modify storage mobnet:tmp g set from storage mobnet:backup graves[{id:$(id)}]
execute unless data storage mobnet:tmp g.id run return run tellraw @s {text:"No grave backup with that id",color:"red"}
execute store result score #id mobnet.tmp run data get storage mobnet:tmp g.id
function mobnet:grave/open
