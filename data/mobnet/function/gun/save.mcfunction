# writes the attachments to the held gun: its data, and the flags its 3D model reads
$item modify entity @s weapon.mainhand {type:"minecraft:set_custom_data",tag:{mobnet:{gun:{reddot:$(reddot),scope:$(scope),supp:$(supp),grip:$(grip)}}}}
$item modify entity @s weapon.mainhand {type:"minecraft:set_components",components:{"minecraft:custom_model_data":{flags:[$(reddot)b,$(scope)b,$(supp)b,$(grip)b]}}}
# aiming again picks up the new zoom
function mobnet:gun/aim_off
