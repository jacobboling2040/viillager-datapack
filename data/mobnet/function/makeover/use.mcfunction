# as and at a player using the Femboy Kit in $(slot): dress the player they look at, or themselves when sneaking
scoreboard players set @s mobnet.cooldown 6
tag @s add mobnet.user
execute as @a[distance=..6,tag=!mobnet.user,gamemode=!spectator,nbt=!{Health:0.0f}] run function mobnet:capture/check
execute if entity @s[predicate=mobnet:sneaking] unless entity @a[tag=mobnet.target] run tag @s add mobnet.target
execute unless entity @a[tag=mobnet.target] run title @s actionbar {text:"Right-click a friend with the kit, or sneak to dress yourself",color:"gray"}
scoreboard players set #put mobnet.tmp -1
execute as @a[tag=mobnet.target,sort=nearest,limit=1] at @s run function mobnet:makeover/dress
execute if score #put mobnet.tmp matches 0 run title @s actionbar {text:"Nothing to put on: already dressed up, or no room to put their armor away",color:"gray"}
$execute if score #put mobnet.tmp matches 1.. unless entity @s[gamemode=creative] run item modify entity @s $(slot) mobnet:take_one
tag @a[tag=mobnet.target] remove mobnet.target
tag @s remove mobnet.user
