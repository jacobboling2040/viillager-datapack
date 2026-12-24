# as and at antlers, every tick: turn with the pet; if the pet is gone, fall off
scoreboard players set #on mobnet.xid 0
execute store success score #on mobnet.xid on vehicle at @s run rotate @e[type=item_display,tag=mobnet.antlers,distance=..2,sort=nearest,limit=1] ~ 0
execute if score #on mobnet.xid matches 0 run function mobnet:xmas/antlers/off
