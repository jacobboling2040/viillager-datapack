# Puts every item of the grave's inventory back, working on a copy (gwork) so the grave data
# itself is never consumed. Grave keys in mobnet:tmp all start with g: the Mob Net uses
# mobnet:tmp slot as a string, and sharing it once made every item here vanish.
execute unless data storage mobnet:tmp gwork[0] run return 0
data modify storage mobnet:tmp gcur set from storage mobnet:tmp gwork[0]
data modify storage mobnet:tmp gslot set value {}
execute store result storage mobnet:tmp gslot.n int 1 run data get storage mobnet:tmp gcur.Slot
data remove storage mobnet:tmp gcur.Slot
# anything that cannot go into its slot is dropped at the player rather than lost
scoreboard players set #ok mobnet.tmp 0
execute store result score #ok mobnet.tmp run function mobnet:grave/put_inv with storage mobnet:tmp gslot
execute unless score #ok mobnet.tmp matches 1 run function mobnet:grave/drop
data remove storage mobnet:tmp gwork[0]
function mobnet:grave/inv_loop
