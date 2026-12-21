# at the old origin, lift each listed block into the hangar; skeep gets the ones still there
$execute positioned $(ox) $(oy) $(oz) if data storage mobnet:tmp scells[0] run function mobnet:ship/lift_loop
