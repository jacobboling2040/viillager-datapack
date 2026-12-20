# as/at the player who right-clicked something with a Trade Ledger: find the trader they're looking at
tag @s add mobnet.ledger_user
scoreboard players set #steps mobnet.tmp 0
execute anchored eyes positioned ^ ^ ^ run function mobnet:ledger/ray
tag @s remove mobnet.ledger_user
