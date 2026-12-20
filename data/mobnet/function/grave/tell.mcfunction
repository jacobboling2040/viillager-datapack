# as the dead player: say where the grave is and hand them a compass to it
$tellraw @s [{text:"Your items are safe in a grave at ",color:"gray"},{text:"$(x) $(y) $(z)",color:"yellow"},{text:". Follow the Grave Compass, then punch the grave to get them back.",color:"gray"}]
$give @s minecraft:compass[minecraft:lodestone_tracker={target:{dimension:"$(dim)",pos:[I;$(x),$(y),$(z)]},tracked:false},minecraft:item_name={text:"Grave Compass",color:"yellow"},minecraft:lore=[{text:"Points to your grave at $(x) $(y) $(z)",italic:false,color:"gray"}],minecraft:custom_data={mobnet:{grave:$(id)}}]
