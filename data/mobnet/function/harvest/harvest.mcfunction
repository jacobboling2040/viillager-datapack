# as the player, at the crop: drop its harvest (Fortune on the hoe counts), replant, wear the hoe
execute unless predicate mobnet:holding_hoe run return fail
execute unless function mobnet:harvest/is_ripe run return fail
loot spawn ~ ~0.25 ~ mine ~ ~ ~ mainhand
execute if block ~ ~ ~ minecraft:wheat run function mobnet:harvest/replant {block:"minecraft:wheat",seed:"minecraft:wheat_seeds"}
execute if block ~ ~ ~ minecraft:carrots run function mobnet:harvest/replant {block:"minecraft:carrots",seed:"minecraft:carrot"}
execute if block ~ ~ ~ minecraft:potatoes run function mobnet:harvest/replant {block:"minecraft:potatoes",seed:"minecraft:potato"}
execute if block ~ ~ ~ minecraft:beetroots run function mobnet:harvest/replant {block:"minecraft:beetroots",seed:"minecraft:beetroot_seeds"}
execute if block ~ ~ ~ minecraft:nether_wart run function mobnet:harvest/replant {block:"minecraft:nether_wart",seed:"minecraft:nether_wart"}
execute if block ~ ~ ~ minecraft:cocoa[facing=north] run function mobnet:harvest/replant {block:"minecraft:cocoa[facing=north]",seed:"minecraft:cocoa_beans"}
execute if block ~ ~ ~ minecraft:cocoa[facing=south] run function mobnet:harvest/replant {block:"minecraft:cocoa[facing=south]",seed:"minecraft:cocoa_beans"}
execute if block ~ ~ ~ minecraft:cocoa[facing=east] run function mobnet:harvest/replant {block:"minecraft:cocoa[facing=east]",seed:"minecraft:cocoa_beans"}
execute if block ~ ~ ~ minecraft:cocoa[facing=west] run function mobnet:harvest/replant {block:"minecraft:cocoa[facing=west]",seed:"minecraft:cocoa_beans"}
playsound minecraft:block.crop.break block @a ~ ~ ~ 1 1
particle minecraft:happy_villager ~ ~0.4 ~ 0.25 0.2 0.25 0 5
swing @s mainhand
function mobnet:harvest/wear
