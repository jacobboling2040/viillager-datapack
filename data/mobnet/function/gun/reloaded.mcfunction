# fill the magazine with as much as the player carries; what was left in it is kept
function mobnet:gun/read
function mobnet:gun/count with storage mobnet:gun s
scoreboard players operation #n mobnet.gun = #mag mobnet.gun
scoreboard players operation #n mobnet.gun -= #ammo mobnet.gun
execute unless entity @s[gamemode=creative] run scoreboard players operation #n mobnet.gun < #have mobnet.gun
execute if score #n mobnet.gun matches ..0 run return 0
execute store result storage mobnet:gun s.n int 1 run scoreboard players get #n mobnet.gun
execute unless entity @s[gamemode=creative] run function mobnet:gun/take with storage mobnet:gun s
scoreboard players operation #ammo mobnet.gun += #n mobnet.gun
execute store result storage mobnet:gun g.ammo int 1 run scoreboard players get #ammo mobnet.gun
function mobnet:gun/save_ammo with storage mobnet:gun g
function mobnet:gun/show_now
