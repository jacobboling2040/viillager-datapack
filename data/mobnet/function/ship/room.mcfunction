# as a ghast: load its ship's blocks into scells; fails (and says so) when it has 256 already
data modify storage mobnet:tmp scells set value []
data modify storage mobnet:tmp sm set value {}
execute store result storage mobnet:tmp sm.id int 1 run scoreboard players get @s mobnet.ship
execute if entity @s[tag=mobnet.ship] run function mobnet:ship/load with storage mobnet:tmp sm
execute store result score #n mobnet.tmp run data get storage mobnet:tmp scells
execute if score #n mobnet.tmp matches ..255 run return 1
title @a[tag=mobnet.placer] actionbar {"text":"This ship is full (256 blocks)","color":"red"}
title @a[tag=mobnet.placing] actionbar {"text":"This ship is full (256 blocks)","color":"red"}
return fail
