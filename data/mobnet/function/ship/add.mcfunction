# as a ghast whose blocks are in scells (see room): add block sa to its ship, making it a ship if
# it isn't one yet
execute unless entity @s[tag=mobnet.ship] run function mobnet:ship/register with storage mobnet:tmp sm
data modify storage mobnet:tmp scells append from storage mobnet:tmp sa
function mobnet:ship/save with storage mobnet:tmp sm
