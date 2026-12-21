# the dimension we are in, as a name for clone's "to"; fails in a dimension we don't know
execute if dimension minecraft:overworld run return run data modify storage mobnet:tmp sm.dim set value "minecraft:overworld"
execute if dimension minecraft:the_nether run return run data modify storage mobnet:tmp sm.dim set value "minecraft:the_nether"
execute if dimension minecraft:the_end run return run data modify storage mobnet:tmp sm.dim set value "minecraft:the_end"
return fail
