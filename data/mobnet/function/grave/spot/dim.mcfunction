# which dimension this runs in: 0 overworld, 1 nether, 2 end, 3 any other
execute if dimension minecraft:overworld run return 0
execute if dimension minecraft:the_nether run return 1
execute if dimension minecraft:the_end run return 2
return 3
