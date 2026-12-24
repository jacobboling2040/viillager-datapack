# only the giver (or an operator in creative) takes a present back, with everything in it
execute as @a[tag=mobnet.xuser,limit=1] run function mobnet:xmas/pid
execute unless score @s mobnet.xpid = @a[tag=mobnet.xuser,limit=1] mobnet.xpid unless entity @a[tag=mobnet.xuser,gamemode=creative] run return run title @a[tag=mobnet.xuser] actionbar {text:"Only the player who left this present can take it back",color:"red"}
data modify storage mobnet:xmas items set from entity @s data.items
execute if data storage mobnet:xmas items[0] run function mobnet:xmas/present/spill
function mobnet:xmas/remove
