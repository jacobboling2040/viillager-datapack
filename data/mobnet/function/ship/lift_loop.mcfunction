data modify storage mobnet:tmp sc set from storage mobnet:tmp scells[0]
data modify storage mobnet:tmp sc.hx set from storage mobnet:tmp sm.hx
data modify storage mobnet:tmp sc.hy set from storage mobnet:tmp sm.hy
data modify storage mobnet:tmp sc.hz set from storage mobnet:tmp sm.hz
execute if function mobnet:ship/lift_sc run data modify storage mobnet:tmp skeep append from storage mobnet:tmp scells[0]
data remove storage mobnet:tmp scells[0]
execute if data storage mobnet:tmp scells[0] run function mobnet:ship/lift_loop
