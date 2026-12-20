# as/at the trader. A used trade has a uses tag; unused ones leave it out.
execute unless data entity @s Offers.Recipes[0] run return run title @a[tag=mobnet.ledger_user,limit=1] actionbar {"text":"This villager has no trades yet","color":"gray"}
execute unless data entity @s Offers.Recipes[].uses run return run title @a[tag=mobnet.ledger_user,limit=1] actionbar {"text":"Nothing to restock","color":"gray"}
data modify entity @s Offers.Recipes[].uses set value 0
particle minecraft:happy_villager ~ ~1.2 ~ 0.4 0.5 0.4 0 12
playsound minecraft:entity.villager.yes neutral @a ~ ~ ~ 1 1
title @a[tag=mobnet.ledger_user,limit=1] actionbar {"text":"Trades restocked! Reopen the trade screen to see them.","color":"green"}
execute as @a[tag=mobnet.ledger_user,limit=1] at @s run function mobnet:harvest/wear
