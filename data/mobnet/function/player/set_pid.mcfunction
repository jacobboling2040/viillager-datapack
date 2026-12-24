# Macro args: slot, pid. Records which caught player the net holds.
$item modify entity @a[tag=mobnet.user,limit=1] $(slot) {type:"minecraft:set_custom_data",tag:{mobnet:{pid:$(pid)}}}
