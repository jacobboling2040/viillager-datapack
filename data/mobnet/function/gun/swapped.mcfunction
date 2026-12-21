# as and at a player whose gun is in the other hand: put both items back, then act on what the
# main hand got: an attachment is fitted, shears take attachments off, anything else reloads
execute if items entity @s weapon.mainhand *[minecraft:custom_data~{mobnet:{gun:{}}}] run return run function mobnet:gun/two_guns
summon minecraft:item_display ~ ~ ~ {Tags:["mobnet.swap"]}
item replace entity @e[type=minecraft:item_display,tag=mobnet.swap,limit=1] contents from entity @s weapon.mainhand
item replace entity @s weapon.mainhand from entity @s weapon.offhand
item replace entity @s weapon.offhand from entity @e[type=minecraft:item_display,tag=mobnet.swap,limit=1] contents
kill @e[type=minecraft:item_display,tag=mobnet.swap]
execute if score @s mobnet.rl matches 1.. run return 0
function mobnet:gun/read
execute if items entity @s weapon.offhand *[minecraft:custom_data~{mobnet:{att:"reddot"}}] run return run function mobnet:gun/attach {part:"reddot"}
execute if items entity @s weapon.offhand *[minecraft:custom_data~{mobnet:{att:"scope"}}] run return run function mobnet:gun/attach {part:"scope"}
execute if items entity @s weapon.offhand *[minecraft:custom_data~{mobnet:{att:"supp"}}] run return run function mobnet:gun/attach {part:"supp"}
execute if items entity @s weapon.offhand *[minecraft:custom_data~{mobnet:{att:"grip"}}] run return run function mobnet:gun/attach {part:"grip"}
execute if items entity @s weapon.offhand minecraft:shears run return run function mobnet:gun/detach_all
function mobnet:gun/reload
