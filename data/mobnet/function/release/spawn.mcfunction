$execute store success score #ok mobnet.tmp run summon $(id) ~ ~ ~ $(mob)
execute as @e[tag=mobnet.new,distance=..2] run rotate @s facing entity @a[tag=mobnet.user,limit=1] feet
tag @e[tag=mobnet.new,distance=..2] remove mobnet.new
particle minecraft:poof ~ ~0.5 ~ 0.3 0.3 0.3 0.02 12
playsound minecraft:item.bundle.drop_contents player @a ~ ~ ~ 1 1
