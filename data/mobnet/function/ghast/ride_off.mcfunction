# as a happy ghast with nobody riding it: speed forced to 0 (-100%) so it hovers in place.
# The tag mobnet.still stops it being added twice.
attribute @s minecraft:flying_speed modifier remove mobnet:fast
attribute @s minecraft:movement_speed modifier remove mobnet:fast
attribute @s minecraft:flying_speed modifier remove mobnet:still
attribute @s minecraft:movement_speed modifier remove mobnet:still
attribute @s minecraft:flying_speed modifier add mobnet:still -1 add_multiplied_total
attribute @s minecraft:movement_speed modifier add mobnet:still -1 add_multiplied_total
tag @s remove mobnet.ridden
tag @s remove mobnet.fast
tag @s remove mobnet.speed2
tag @s remove mobnet.speed4
tag @s add mobnet.still
