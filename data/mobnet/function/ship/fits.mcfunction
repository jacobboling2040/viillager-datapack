# succeeds when every block of the ship has room at the new origin
scoreboard players set #fits mobnet.tmp 0
data modify storage mobnet:tmp scheck set from storage mobnet:tmp skeep
execute if function mobnet:ship/fits_sm run scoreboard players set #fits mobnet.tmp 1
execute if score #fits mobnet.tmp matches 1 run return 1
return fail
