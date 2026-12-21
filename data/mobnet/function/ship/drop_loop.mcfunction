data modify storage mobnet:tmp sc set from storage mobnet:tmp scheck[0]
data modify storage mobnet:tmp sc.ex set from storage mobnet:tmp sm.ex
data modify storage mobnet:tmp sc.ey set from storage mobnet:tmp sm.ey
data modify storage mobnet:tmp sc.ez set from storage mobnet:tmp sm.ez
data modify storage mobnet:tmp sc.dim set from storage mobnet:tmp sm.dim
function mobnet:ship/drop_cell with storage mobnet:tmp sc
data remove storage mobnet:tmp scheck[0]
execute if data storage mobnet:tmp scheck[0] run function mobnet:ship/drop_loop
