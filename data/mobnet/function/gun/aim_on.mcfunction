# walking slower also narrows the view a little: that is the zoom
tag @s add mobnet.aim
attribute @s minecraft:movement_speed modifier remove mobnet:aim
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{mobnet:{gun:{scope:1}}}] run return run attribute @s minecraft:movement_speed modifier add mobnet:aim -0.9 add_multiplied_total
attribute @s minecraft:movement_speed modifier add mobnet:aim -0.4 add_multiplied_total
