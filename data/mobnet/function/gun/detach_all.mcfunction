execute unless data storage mobnet:gun g{reddot:1} unless data storage mobnet:gun g{scope:1} unless data storage mobnet:gun g{supp:1} unless data storage mobnet:gun g{grip:1} run return run title @s actionbar {text:"Nothing is fitted",color:"red"}
execute if data storage mobnet:gun g{reddot:1} run function mobnet:gun/detach {part:"reddot"}
execute if data storage mobnet:gun g{scope:1} run function mobnet:gun/detach {part:"scope"}
execute if data storage mobnet:gun g{supp:1} run function mobnet:gun/detach {part:"supp"}
execute if data storage mobnet:gun g{grip:1} run function mobnet:gun/detach {part:"grip"}
function mobnet:gun/save with storage mobnet:gun g
playsound mobnet:gun.click player @a ~ ~ ~ 0.8 0.8
title @s actionbar {text:"Attachments removed",color:"green"}
