# at the spot to let net $(pid)'s player out; the net's user is tagged mobnet.user
scoreboard players set #ok mobnet.tmp 1
$execute unless entity @a[scores={mobnet.caught=$(pid)}] run return run title @a[tag=mobnet.user] actionbar {"text":"Nobody is in this net any more","color":"red"}
$execute as @a[scores={mobnet.caught=$(pid)},limit=1] run function mobnet:player/put
particle minecraft:poof ~ ~0.5 ~ 0.3 0.3 0.3 0.02 12
playsound minecraft:item.bundle.drop_contents player @a ~ ~ ~ 1 1
