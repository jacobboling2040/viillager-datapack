# as and at a player pulling the trigger; mobnet.trig runs out one tick after they let go
scoreboard players remove @s mobnet.trig 1
execute if score @s mobnet.trig matches ..0 run return run scoreboard players set @s mobnet.hold 0
execute if score @s mobnet.hold matches 1 run return 0
execute if score @s mobnet.cd matches 1.. run return 0
execute if score @s mobnet.rl matches 1.. run return 0
execute if entity @s[gamemode=spectator] run return 0
execute unless items entity @s weapon.mainhand *[minecraft:custom_data~{mobnet:{gun:{}}}] run return 0
function mobnet:gun/read
execute if score #ammo mobnet.gun matches ..0 run return run function mobnet:gun/empty
function mobnet:gun/fire
