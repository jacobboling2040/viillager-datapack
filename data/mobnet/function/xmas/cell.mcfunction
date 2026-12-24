# as the player, at the middle of the floor of the block to fill
execute unless block ~ ~ ~ #mobnet:xmas_space run return run title @s actionbar {text:"There is no room here",color:"red"}
execute if entity @e[tag=mobnet.xroot,distance=..0.6] run return run title @s actionbar {text:"There is already a decoration here",color:"red"}
# which way they look: 0 south, 1 west, 2 north, 3 east
execute store result score #face mobnet.xid run data get entity @s Rotation[0]
scoreboard players add #face mobnet.xid 405
scoreboard players set #c mobnet.xid 90
scoreboard players operation #face mobnet.xid /= #c mobnet.xid
scoreboard players set #c mobnet.xid 4
scoreboard players operation #face mobnet.xid %= #c mobnet.xid
scoreboard players set #ok mobnet.xid 0
execute if data storage mobnet:xmas u{id:"wreath"} store success score #ok mobnet.xid run function mobnet:xmas/wall
execute if data storage mobnet:xmas u{id:"stocking"} store success score #ok mobnet.xid run function mobnet:xmas/wall
execute if score #ok mobnet.xid matches 0 if data storage mobnet:xmas u{id:"wreath"} run return run title @s actionbar {text:"Hang it on the side of a block",color:"red"}
execute if score #ok mobnet.xid matches 0 if data storage mobnet:xmas u{id:"stocking"} run return run title @s actionbar {text:"Hang it on the side of a block",color:"red"}
execute if score #ok mobnet.xid matches 0 if block ~ ~-1 ~ #mobnet:passable run return run title @s actionbar {text:"Put it on top of a block",color:"red"}
function mobnet:xmas/put with storage mobnet:xmas u
