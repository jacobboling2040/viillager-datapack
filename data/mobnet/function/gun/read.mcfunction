# as a player holding a gun: the gun's own data in mobnet:gun g, its stats in mobnet:gun s
data modify storage mobnet:gun g set from entity @s SelectedItem.components."minecraft:custom_data".mobnet.gun
function mobnet:gun/read_stats with storage mobnet:gun g
execute store result score #ammo mobnet.gun run data get storage mobnet:gun g.ammo
execute store result score #mag mobnet.gun run data get storage mobnet:gun s.mag
