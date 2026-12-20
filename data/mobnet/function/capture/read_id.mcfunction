# Run as a temporary item display at the target mob.
ride @e[tag=mobnet.target,limit=1] mount @s
data modify storage mobnet:tmp id set from entity @s Passengers[0].id
ride @e[tag=mobnet.target,limit=1] dismount
kill @s
