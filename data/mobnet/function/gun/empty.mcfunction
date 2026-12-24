# pulling the trigger on an empty gun reloads it (Bedrock has no swap-hands key), or clicks if
# the player has no ammo left
scoreboard players set @s mobnet.hold 1
function mobnet:gun/reload
