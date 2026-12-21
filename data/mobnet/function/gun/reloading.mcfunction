# every tick of a reload; switching to another slot or putting the gun away cancels it
execute store result score #slot mobnet.gun run data get entity @s SelectedItemSlot
execute unless score #slot mobnet.gun = @s mobnet.rslot run return run scoreboard players set @s mobnet.rl 0
execute unless items entity @s weapon.mainhand *[minecraft:custom_data~{mobnet:{gun:{}}}] run return run scoreboard players set @s mobnet.rl 0
scoreboard players remove @s mobnet.rl 1
execute if score @s mobnet.rl matches 12 run playsound mobnet:gun.reload_in player @a ~ ~ ~ 0.9
execute if score @s mobnet.rl matches ..0 run return run function mobnet:gun/reloaded
# progress in sixths
scoreboard players operation #p mobnet.gun = @s mobnet.rl
scoreboard players operation #p mobnet.gun *= #6 mobnet.gun
scoreboard players operation #p mobnet.gun /= @s mobnet.rlmax
execute if score #p mobnet.gun matches 5.. run title @s actionbar [{text:"Reloading "},{text:"■",color:"green"},{text:"■■■■■",color:"dark_gray"}]
execute if score #p mobnet.gun matches 4 run title @s actionbar [{text:"Reloading "},{text:"■■",color:"green"},{text:"■■■■",color:"dark_gray"}]
execute if score #p mobnet.gun matches 3 run title @s actionbar [{text:"Reloading "},{text:"■■■",color:"green"},{text:"■■■",color:"dark_gray"}]
execute if score #p mobnet.gun matches 2 run title @s actionbar [{text:"Reloading "},{text:"■■■■",color:"green"},{text:"■■",color:"dark_gray"}]
execute if score #p mobnet.gun matches 1 run title @s actionbar [{text:"Reloading "},{text:"■■■■■",color:"green"},{text:"■",color:"dark_gray"}]
execute if score #p mobnet.gun matches 0 run title @s actionbar [{text:"Reloading "},{text:"■■■■■■",color:"green"}]
