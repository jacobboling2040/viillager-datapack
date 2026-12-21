# as a happy ghast with a player on board: +100% flying and walking speed (twice vanilla), and
# lift the "stand still" modifier. The tag mobnet.ridden stops it being added twice.
attribute @s minecraft:flying_speed modifier remove mobnet:still
attribute @s minecraft:movement_speed modifier remove mobnet:still
attribute @s minecraft:flying_speed modifier remove mobnet:fast
attribute @s minecraft:movement_speed modifier remove mobnet:fast
attribute @s minecraft:flying_speed modifier add mobnet:fast 1 add_multiplied_base
attribute @s minecraft:movement_speed modifier add mobnet:fast 1 add_multiplied_base
tag @s remove mobnet.still
tag @s remove mobnet.fast
tag @s remove mobnet.speed2
tag @s remove mobnet.speed4
tag @s add mobnet.ridden
