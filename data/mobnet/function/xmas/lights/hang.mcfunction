$summon item_display ~ ~ ~ {Tags:["mobnet.xmas","mobnet.xnew","mobnet.xpiece"],item:{id:"minecraft:trial_key",components:{"minecraft:item_model":"mobnet:xmas/lights_segment"}},transformation:{translation:[0f,0f,0f],left_rotation:[0f,0f,0f,1f],scale:[0.8f,0.8f,$(len)f],right_rotation:[0f,0f,0f,1f]}}
tp @e[type=item_display,tag=mobnet.xpiece,limit=1] ~ ~ ~ ~ ~
# every other piece lights up its block (and is what Bedrock players see)
scoreboard players operation #odd mobnet.xid = #i mobnet.xid
scoreboard players operation #odd mobnet.xid %= #two mobnet.xid
execute if score #odd mobnet.xid matches 1 if block ~ ~ ~ #minecraft:air run tag @e[type=item_display,tag=mobnet.xpiece,limit=1] add mobnet.xlit
execute if entity @e[type=item_display,tag=mobnet.xpiece,tag=mobnet.xlit] run setblock ~ ~ ~ minecraft:light[level=12]
tag @e[type=item_display,tag=mobnet.xpiece] remove mobnet.xpiece
