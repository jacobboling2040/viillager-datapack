# Tags the player who has net $(pid) on them: hotbar and inventory, off hand, cursor, crafting grid.
$execute as @a[gamemode=!spectator] if items entity @s container.* *[custom_data~{mobnet:{pid:$(pid)}}] run return run tag @s add mobnet.carrier
$execute as @a[gamemode=!spectator] if items entity @s weapon.offhand *[custom_data~{mobnet:{pid:$(pid)}}] run return run tag @s add mobnet.carrier
$execute as @a[gamemode=!spectator] if items entity @s player.cursor *[custom_data~{mobnet:{pid:$(pid)}}] run return run tag @s add mobnet.carrier
$execute as @a[gamemode=!spectator] if items entity @s player.crafting.* *[custom_data~{mobnet:{pid:$(pid)}}] run return run tag @s add mobnet.carrier
