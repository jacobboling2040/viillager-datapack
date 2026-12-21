# as a ship's ghast, at the new block (#cx #cy #cz): add it if it touches one of the ship's blocks
execute unless function mobnet:ship/rel run return fail
execute unless function mobnet:ship/room run return fail
execute if function mobnet:ship/has_sa run return fail
function mobnet:ship/neighbours
execute unless function mobnet:ship/touches_sn run return fail
function mobnet:ship/add
# the other half of a door, bed or tall plant
execute if block ~ ~ ~ #mobnet:ship_pair run function mobnet:ship/pair
return 1
