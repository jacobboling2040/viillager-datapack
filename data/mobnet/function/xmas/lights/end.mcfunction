# one end: a hook and its click box
summon interaction ~ ~-0.15 ~ {Tags:["mobnet.xmas","mobnet.xnew","mobnet.xend"],width:0.3f,height:0.3f,response:true,data:{xmas:"lights"}}
summon item_display ~ ~ ~ {Tags:["mobnet.xmas","mobnet.xnew","mobnet.xhook"],item:{id:"minecraft:trial_key",components:{"minecraft:item_model":"mobnet:xmas/lights_hook"}}}
playsound minecraft:block.tripwire.attach block @a ~ ~ ~ 1 1.2
