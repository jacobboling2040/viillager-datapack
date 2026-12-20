# right-click harvest: while a player holds a hoe and looks at a ripe crop, an invisible
# interaction box sits on that crop to catch the click (crops give no click event of their own)
execute as @e[type=interaction,tag=mobnet.harvest_box] at @s if data entity @s interaction run function mobnet:harvest/clicked
execute as @e[type=interaction,tag=mobnet.harvest_box] at @s if data entity @s attack run function mobnet:harvest/punched
tag @e[type=interaction,tag=mobnet.harvest_box] remove mobnet.keep
execute as @a[gamemode=!spectator,predicate=mobnet:holding_hoe] at @s anchored eyes positioned ^ ^ ^ run function mobnet:harvest/ray_start
kill @e[type=interaction,tag=mobnet.harvest_box,tag=!mobnet.keep]
