scoreboard objectives add mobnet.use minecraft.used:minecraft.carrot_on_a_stick
scoreboard objectives add mobnet.cooldown dummy
scoreboard objectives add mobnet.tmp dummy
scoreboard objectives add mobnet.death deathCount
# players caught in a net: the net they are in, their old game mode, a view lock countdown, logouts,
# ticks spent in the net
scoreboard objectives add mobnet.caught dummy
scoreboard objectives add mobnet.mode dummy
scoreboard objectives add mobnet.relink dummy
scoreboard objectives add mobnet.nettime dummy
scoreboard objectives add mobnet.left minecraft.custom:minecraft.leave_game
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
# happy ghast ships: the ghast's id and the block its ship is laid out from, and the hangar
# (where a ship's blocks wait for a moment while it moves; see ship/move) is kept loaded
scoreboard objectives add mobnet.ship dummy
scoreboard objectives add mobnet.ox dummy
scoreboard objectives add mobnet.oy dummy
scoreboard objectives add mobnet.oz dummy
scoreboard objectives add mobnet.wait dummy
execute in minecraft:overworld run forceload add 29998999 29998999 29999026 29999026
# guns
function mobnet:gun/load
# Christmas decorations
function mobnet:xmas/load
