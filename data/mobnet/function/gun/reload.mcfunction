# as and at a player, after gun/read
function mobnet:gun/count with storage mobnet:gun s
execute if score #ammo mobnet.gun >= #mag mobnet.gun run return run function mobnet:gun/show_now
execute unless entity @s[gamemode=creative] if score #have mobnet.gun matches 0 run return run function mobnet:gun/no_ammo with storage mobnet:gun s
execute store result score @s mobnet.rl run data get storage mobnet:gun s.reload
scoreboard players operation @s mobnet.rlmax = @s mobnet.rl
execute store result score @s mobnet.rslot run data get entity @s SelectedItemSlot
playsound mobnet:gun.reload_out player @a ~ ~ ~ 0.9
