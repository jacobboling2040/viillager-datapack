# Run as and at the player. Releases the mob stored in the net in $(slot) where the player is looking.
data remove storage mobnet:tmp net
$execute summon minecraft:item_display run function mobnet:release/read {slot:"$(slot)"}
execute unless data storage mobnet:tmp net.id run return fail
data modify storage mobnet:tmp net.mob.Tags append value "mobnet.new"
scoreboard players set #ok mobnet.tmp 0
scoreboard players set #steps mobnet.tmp 20
execute anchored eyes positioned ^ ^ ^ run function mobnet:release/ray
$execute if score #ok mobnet.tmp matches 1 run item modify entity @s $(slot) mobnet:empty
