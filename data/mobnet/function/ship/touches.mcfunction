$execute if data storage mobnet:tmp scells[{x:$(xp),y:$(y),z:$(z)}] run return 1
$execute if data storage mobnet:tmp scells[{x:$(xm),y:$(y),z:$(z)}] run return 1
$execute if data storage mobnet:tmp scells[{x:$(x),y:$(yp),z:$(z)}] run return 1
$execute if data storage mobnet:tmp scells[{x:$(x),y:$(ym),z:$(z)}] run return 1
$execute if data storage mobnet:tmp scells[{x:$(x),y:$(y),z:$(zp)}] run return 1
$execute if data storage mobnet:tmp scells[{x:$(x),y:$(y),z:$(zm)}] run return 1
return fail
