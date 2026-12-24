# as and at the pet: antlers on, or off if the player holds shears
scoreboard players set #has mobnet.xid 0
execute on passengers if entity @s[tag=mobnet.antlers] run scoreboard players set #has mobnet.xid 1
execute if items entity @a[tag=mobnet.xuser,limit=1] weapon.mainhand minecraft:shears run return run execute if score #has mobnet.xid matches 1 on passengers if entity @s[tag=mobnet.antlers] at @s run function mobnet:xmas/antlers/off
execute unless data entity @s Owner run return run title @a[tag=mobnet.xuser] actionbar {text:"Tame it first",color:"gray"}
execute store result score #grown mobnet.xid run data get entity @s Age
execute if score #grown mobnet.xid matches ..-1 run return run title @a[tag=mobnet.xuser] actionbar {text:"Too small for antlers",color:"gray"}
execute if score #has mobnet.xid matches 1 run return 0
execute if entity @s[type=minecraft:wolf] run summon item_display ~ ~ ~ {Tags:["mobnet.antlers","mobnet.xtick","mobnet.xnew"],item:{id:"minecraft:trial_key",components:{"minecraft:item_model":"mobnet:xmas/antlers"}},transformation:{translation:[0f,0.2f,0.5f],left_rotation:[0f,0f,0f,1f],scale:[0.55f,0.55f,0.55f],right_rotation:[0f,0f,0f,1f]}}
execute if entity @s[type=minecraft:cat] run summon item_display ~ ~ ~ {Tags:["mobnet.antlers","mobnet.xtick","mobnet.xnew"],item:{id:"minecraft:trial_key",components:{"minecraft:item_model":"mobnet:xmas/antlers"}},transformation:{translation:[0f,0.15f,0.45f],left_rotation:[0f,0f,0f,1f],scale:[0.42f,0.42f,0.42f],right_rotation:[0f,0f,0f,1f]}}
ride @e[type=item_display,tag=mobnet.antlers,tag=mobnet.xnew,limit=1] mount @s
# Bedrock players cannot see the antlers, so the pet also gets a green collar; its own colour is kept
data modify entity @e[type=item_display,tag=mobnet.antlers,tag=mobnet.xnew,limit=1] data.collar set from entity @s CollarColor
data modify entity @s CollarColor set value 13b
tag @e[type=item_display,tag=mobnet.antlers] remove mobnet.xnew
execute as @a[tag=mobnet.xuser,gamemode=!creative,limit=1] run item modify entity @s weapon.mainhand mobnet:take_one
playsound minecraft:item.armor.equip_leather neutral @a ~ ~ ~ 1 1.2
particle minecraft:heart ~ ~0.9 ~ 0.2 0.2 0.2 0 3
