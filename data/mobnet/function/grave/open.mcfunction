# as and at the grave's owner: give everything back, then remove the grave
summon item_display ~ ~ ~ {Tags:["mobnet.gtmp"],item:{id:"minecraft:paper"}}
execute if data storage mobnet:tmp g.eq.head run function mobnet:grave/put_eq {slot:"armor.head",key:"head"}
execute if data storage mobnet:tmp g.eq.chest run function mobnet:grave/put_eq {slot:"armor.chest",key:"chest"}
execute if data storage mobnet:tmp g.eq.legs run function mobnet:grave/put_eq {slot:"armor.legs",key:"legs"}
execute if data storage mobnet:tmp g.eq.feet run function mobnet:grave/put_eq {slot:"armor.feet",key:"feet"}
execute if data storage mobnet:tmp g.eq.offhand run function mobnet:grave/put_eq {slot:"weapon.offhand",key:"offhand"}
data modify storage mobnet:tmp gwork set from storage mobnet:tmp g.inv
function mobnet:grave/inv_loop
kill @e[type=item_display,tag=mobnet.gtmp]
function mobnet:grave/finish with storage mobnet:tmp g

execute as @e[tag=mobnet.grave] if score @s mobnet.grave = #id mobnet.tmp run kill @s
particle minecraft:soul ~ ~1 ~ 0.3 0.5 0.3 0.02 25
playsound minecraft:block.chiseled_bookshelf.pickup.enchanted player @s ~ ~ ~ 1 0.8
playsound minecraft:entity.player.levelup player @s ~ ~ ~ 0.6 1.2
title @s actionbar {text:"Recovered your items",color:"green"}
