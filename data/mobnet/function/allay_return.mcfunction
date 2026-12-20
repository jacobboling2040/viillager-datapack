# Run as an allay that was just handed a net: give it back to the player.
item replace entity @a[tag=mobnet.user,limit=1] weapon.mainhand from entity @s weapon.mainhand
item replace entity @s weapon.mainhand with minecraft:air
