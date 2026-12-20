# as the player: one point of wear on the hoe, honouring Unbreaking and the unbreakable component
execute if items entity @s weapon.mainhand *[minecraft:unbreakable] run return 0
summon item_display ~ ~ ~ {Tags:["mobnet.wear_tmp"]}
item replace entity @e[type=item_display,tag=mobnet.wear_tmp,limit=1] contents from entity @s weapon.mainhand
function mobnet:harvest/wear_apply
kill @e[type=item_display,tag=mobnet.wear_tmp]
