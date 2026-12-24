# as a player who right-clicked with a decoration in the main hand
data modify storage mobnet:xmas u set value {slot:"weapon.mainhand"}
data modify storage mobnet:xmas u.id set from entity @s SelectedItem.components."minecraft:custom_data".mobnet.xmas.id
function mobnet:xmas/use
