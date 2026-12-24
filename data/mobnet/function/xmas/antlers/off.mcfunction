# as the antlers, at them: the pet's own collar colour back, and the item on the ground
data modify storage mobnet:xmas collar set from entity @s data.collar
execute if data storage mobnet:xmas collar on vehicle run data modify entity @s CollarColor set from storage mobnet:xmas collar
data remove storage mobnet:xmas collar
loot spawn ~ ~ ~ loot mobnet:xmas/antlers
kill @s
