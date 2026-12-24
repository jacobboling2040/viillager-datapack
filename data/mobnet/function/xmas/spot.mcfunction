# as the player, at the exact point they clicked
execute if data storage mobnet:xmas u{id:"lights"} run return run function mobnet:xmas/lights/click
execute align xyz positioned ~0.5 ~ ~0.5 run function mobnet:xmas/cell
