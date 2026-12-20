scoreboard objectives add mobnet.use minecraft.used:minecraft.carrot_on_a_stick
scoreboard objectives add mobnet.cooldown dummy
scoreboard objectives add mobnet.tmp dummy
scoreboard objectives add mobnet.death deathCount
scoreboard objectives add mobnet.grave dummy
# graves take over death drops, so vanilla must not drop them
gamerule keep_inventory true
scoreboard objectives add mobnet.graves trigger "Find your graves"
scoreboard objectives add mobnet.xpcd dummy
