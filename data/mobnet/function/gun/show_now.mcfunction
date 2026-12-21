# as a player holding a gun, after gun/read: shots left / ammo carried
function mobnet:gun/count with storage mobnet:gun s
execute if entity @s[gamemode=creative] run return run title @s actionbar [{score:{name:"#ammo",objective:"mobnet.gun"},bold:true},{text:" / ∞",color:"gray",bold:false}]
execute if score #ammo mobnet.gun matches ..0 run return run title @s actionbar [{score:{name:"#ammo",objective:"mobnet.gun"},color:"red",bold:true},{text:" / ",color:"gray",bold:false},{score:{name:"#have",objective:"mobnet.gun"},color:"gray",bold:false}]
title @s actionbar [{score:{name:"#ammo",objective:"mobnet.gun"},bold:true},{text:" / ",color:"gray",bold:false},{score:{name:"#have",objective:"mobnet.gun"},color:"gray",bold:false}]
