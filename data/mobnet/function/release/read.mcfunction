# Run as a temporary item display: copies the net's stored data into storage mobnet:tmp net.
$item replace entity @s contents from entity @a[tag=mobnet.user,limit=1] $(slot)
data modify storage mobnet:tmp net set from entity @s item.components."minecraft:custom_data".mobnet
kill @s
