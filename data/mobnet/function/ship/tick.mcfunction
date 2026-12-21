# Flying builds (see README "Happy ghast ships"). A ship is a list of blocks, kept relative to its
# ghast's block position; whenever the ghast moves into another block, the blocks move with it.
execute as @e[type=minecraft:happy_ghast,tag=mobnet.ship] at @s run function mobnet:ship/follow
# The first block: a sneaking player holding something who looks at the space beside a happy
# ghast gets an invisible box there to right-click (a block can't be placed against a mob).
execute as @e[type=minecraft:interaction,tag=mobnet.ship_box] if data entity @s interaction at @s run function mobnet:ship/box_clicked
tag @e[type=minecraft:interaction,tag=mobnet.ship_box] remove mobnet.keep
execute as @a[gamemode=!spectator,predicate=mobnet:sneaking] unless items entity @s weapon.mainhand minecraft:air at @s if entity @e[type=minecraft:happy_ghast,distance=..8,predicate=mobnet:adult] anchored eyes positioned ^ ^ ^ run function mobnet:ship/aim
kill @e[type=minecraft:interaction,tag=mobnet.ship_box,tag=!mobnet.keep]
