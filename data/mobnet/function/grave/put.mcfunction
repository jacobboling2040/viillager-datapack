# put the item in storage mobnet:tmp cur into $(slot), or drop it at the player if the slot is taken
$execute if items entity @s $(slot) * run return run function mobnet:grave/drop
data modify entity @e[type=item_display,tag=mobnet.gtmp,limit=1] item set from storage mobnet:tmp cur
$item replace entity @s $(slot) from entity @e[type=item_display,tag=mobnet.gtmp,limit=1] contents
