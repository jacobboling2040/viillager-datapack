# as the player who punched a grave; its data is in storage mobnet:tmp g
execute unless data storage mobnet:tmp g.owner run return fail
data modify storage mobnet:tmp gwho set from storage mobnet:tmp g.owner
execute store success score #other mobnet.tmp run data modify storage mobnet:tmp gwho set from entity @s UUID
execute if score #other mobnet.tmp matches 1 run return run title @s actionbar [{text:"This is ",color:"red"},{storage:"mobnet:tmp",nbt:"g.name",interpret:true},{text:"'s grave",color:"red"}]
execute at @s run function mobnet:grave/open
