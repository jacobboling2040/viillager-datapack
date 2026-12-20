scoreboard objectives add mobnet.use minecraft.used:minecraft.carrot_on_a_stick
scoreboard objectives add mobnet.cooldown dummy
scoreboard objectives add mobnet.tmp dummy
scoreboard objectives add mobnet.death deathCount
scoreboard objectives add mobnet.grave dummy
# graves take over death drops, so vanilla must not drop them.
# Paper keeps game rules per dimension, so set it in each one.
execute in minecraft:overworld run gamerule keep_inventory true
execute in minecraft:the_nether run gamerule keep_inventory true
execute in minecraft:the_end run gamerule keep_inventory true
scoreboard objectives add mobnet.graves trigger "Find your graves"
scoreboard objectives add mobnet.xpcd dummy
scoreboard objectives add mobnet.sx dummy
scoreboard objectives add mobnet.sy dummy
scoreboard objectives add mobnet.sz dummy
scoreboard objectives add mobnet.sd dummy
scoreboard objectives add mobnet.sok dummy
