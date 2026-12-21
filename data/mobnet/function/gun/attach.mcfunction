$execute unless data storage mobnet:gun s.fits{$(part):1} run return run title @s actionbar {text:"That does not fit this gun",color:"red"}
$execute if data storage mobnet:gun g{$(part):1} run return run title @s actionbar {text:"Already fitted",color:"red"}
# both sights go in the same place
$data modify storage mobnet:gun b.part set value "$(part)"
execute if data storage mobnet:gun b{part:"reddot"} if data storage mobnet:gun g{scope:1} run function mobnet:gun/detach {part:"scope"}
execute if data storage mobnet:gun b{part:"scope"} if data storage mobnet:gun g{reddot:1} run function mobnet:gun/detach {part:"reddot"}
$data modify storage mobnet:gun g.$(part) set value 1
item modify entity @s[gamemode=!creative] weapon.offhand mobnet:take_one
function mobnet:gun/save with storage mobnet:gun g
playsound mobnet:gun.click player @a ~ ~ ~ 0.8
title @s actionbar {text:"Fitted",color:"green"}
