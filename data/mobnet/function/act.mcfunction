# Run as the player (tagged mobnet.user) holding a net in $(slot).
scoreboard players set @s mobnet.cooldown 6
$execute store success score #full mobnet.tmp if items entity @s $(slot) *[custom_data~{mobnet:{full:true}}]
$execute if score #full mobnet.tmp matches 1 run function mobnet:release/start {slot:"$(slot)"}
$execute if score #full mobnet.tmp matches 0 run function mobnet:capture/start {slot:"$(slot)"}
