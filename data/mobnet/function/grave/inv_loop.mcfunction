execute unless data storage mobnet:tmp g.inv[0] run return 0
data modify storage mobnet:tmp cur set from storage mobnet:tmp g.inv[0]
execute store result storage mobnet:tmp slot.n int 1 run data get storage mobnet:tmp cur.Slot
data remove storage mobnet:tmp cur.Slot
function mobnet:grave/put_inv with storage mobnet:tmp slot
data remove storage mobnet:tmp g.inv[0]
function mobnet:grave/inv_loop
