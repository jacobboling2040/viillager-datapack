$data remove storage mobnet:ships list[{id:$(id)}]
$data modify storage mobnet:ships list append value {id:$(id),cells:[]}
tag @s add mobnet.ship
scoreboard players set @s mobnet.wait 0
