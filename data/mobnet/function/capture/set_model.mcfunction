# Macro args: slot, id. Records the mob type on the net so the resource pack can pick its sprite.
$item modify entity @a[tag=mobnet.user,limit=1] $(slot) {type:"minecraft:set_components",components:{"minecraft:custom_model_data":{strings:["$(id)"]}}}
