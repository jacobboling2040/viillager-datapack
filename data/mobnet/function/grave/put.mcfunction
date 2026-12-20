# put the item in storage mobnet:tmp gcur into $(slot), or drop it at the player if the slot is taken; returns 1
$execute if items entity @s $(slot) * run return run function mobnet:grave/drop
data modify entity @e[type=item_display,tag=mobnet.gtmp,limit=1] item set from storage mobnet:tmp gcur
$item replace entity @s $(slot) from entity @e[type=item_display,tag=mobnet.gtmp,limit=1] contents
$execute if items entity @s $(slot) * run return 1
return fail
