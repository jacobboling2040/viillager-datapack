# Run as and at the target mob. Stores it in the net held in $(slot) and removes it from the world.
ride @s dismount
execute on passengers run ride @s dismount
function mobnet:capture/get_id
execute unless data storage mobnet:tmp id run return fail
tag @s remove mobnet.target
data modify storage mobnet:tmp mob set from entity @s
data remove storage mobnet:tmp mob.UUID
data remove storage mobnet:tmp mob.Pos
data remove storage mobnet:tmp mob.Motion
data remove storage mobnet:tmp mob.Rotation
data remove storage mobnet:tmp mob.Passengers
data remove storage mobnet:tmp mob.leash
data remove storage mobnet:tmp mob.fall_distance
data remove storage mobnet:tmp mob.OnGround
# The item modifier runs as this mob, so the net's name shows the mob's name.
$item modify entity @a[tag=mobnet.user,limit=1] $(slot) mobnet:fill
function mobnet:capture/set_model with storage mobnet:tmp
particle minecraft:poof ~ ~0.5 ~ 0.3 0.3 0.3 0.02 12
playsound minecraft:item.bundle.insert player @a ~ ~ ~ 1 0.8
# Remove the mob without drops or a death message: no owner, then out of the world.
data remove entity @s Owner
tp @s ~ -1000 ~
kill @s
