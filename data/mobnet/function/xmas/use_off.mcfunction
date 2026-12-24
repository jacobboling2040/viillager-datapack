# the same for the off hand
data modify storage mobnet:xmas u set value {slot:"weapon.offhand"}
data modify storage mobnet:xmas u.id set from entity @s equipment.offhand.components."minecraft:custom_data".mobnet.xmas.id
function mobnet:xmas/use
