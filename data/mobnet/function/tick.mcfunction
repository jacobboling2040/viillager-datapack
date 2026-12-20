scoreboard players remove @a[scores={mobnet.cooldown=1..}] mobnet.cooldown 1
execute as @a[scores={mobnet.use=1..}] at @s run function mobnet:used
execute as @a[scores={mobnet.death=1..}] at @s run function mobnet:grave/died
execute as @e[type=interaction,tag=mobnet.grave] if data entity @s attack at @s run function mobnet:grave/hit
scoreboard players enable @a mobnet.graves
execute as @a[scores={mobnet.graves=1..}] run function mobnet:grave/locate
