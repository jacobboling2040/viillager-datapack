# set the crop back to age 0 and pay for it with one seed from what just dropped
$setblock ~ ~ ~ $(block)
$execute as @e[type=item,distance=..1.5,limit=1,nbt={Age:0s,Item:{id:"$(seed)"}}] run function mobnet:harvest/take_one
