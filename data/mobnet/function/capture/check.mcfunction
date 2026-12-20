# Run as a nearby living entity: marks it as the target if the net user is looking at it.
tag @s add mobnet.candidate
execute if entity @a[tag=mobnet.user,limit=1,predicate=mobnet:looking_at_candidate] run tag @s add mobnet.target
tag @s remove mobnet.candidate
