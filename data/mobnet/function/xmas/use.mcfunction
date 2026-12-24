# as and at a player: find the spot they look at and put the decoration there
scoreboard players set @s mobnet.cooldown 6
execute if entity @s[gamemode=adventure] run return 0
execute if data storage mobnet:xmas u{id:"antlers"} run return run title @s actionbar {text:"Right-click your dog or cat with the antlers",color:"gray"}
tag @s add mobnet.xuser
scoreboard players set #steps mobnet.xid 0
execute anchored eyes positioned ^ ^ ^ run function mobnet:xmas/ray
tag @s remove mobnet.xuser
