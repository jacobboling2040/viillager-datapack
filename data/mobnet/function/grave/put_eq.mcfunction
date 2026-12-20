$data modify storage mobnet:tmp gcur set from storage mobnet:tmp g.eq.$(key)
scoreboard players set #ok mobnet.tmp 0
$execute store result score #ok mobnet.tmp run function mobnet:grave/put {slot:"$(slot)"}
execute unless score #ok mobnet.tmp matches 1 run function mobnet:grave/drop
