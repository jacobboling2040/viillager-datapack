# Run as the target mob (tagged mobnet.target). Entity data has no "id", but a vehicle's
# Passengers list does: mount the mob on a temporary display entity and read it there.
data remove storage mobnet:tmp id
execute summon minecraft:item_display run function mobnet:capture/read_id
