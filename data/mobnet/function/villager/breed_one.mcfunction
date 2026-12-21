# as a villager: Age is the breeding cooldown in ticks when positive (counts down to 0), and the
# time left to grow up when negative (counts up to 0, babies start at -24000). Each branch moves
# it 20 ticks (one second) further than vanilla, once a second, so the rate doubles.
execute store result score #age mobnet.tmp run data get entity @s Age
execute if score #age mobnet.tmp matches 1.. run return run function mobnet:villager/cooldown_faster
execute if score #age mobnet.tmp matches ..-1 run function mobnet:villager/grow_faster
