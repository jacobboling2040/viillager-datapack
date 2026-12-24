# as and at a decoration's click box that was punched by the player tagged mobnet.xuser
data remove entity @s attack
execute if entity @a[tag=mobnet.xuser,gamemode=adventure] run return 0
execute if data entity @s data{xmas:"tree"} unless items entity @a[tag=mobnet.xuser,limit=1] weapon.mainhand minecraft:shears run return run title @a[tag=mobnet.xuser] actionbar {text:"Use shears to take the tree down",color:"gray"}
execute if data entity @s data{xmas:"present"} run return run function mobnet:xmas/present/punch
function mobnet:xmas/remove
