execute unless data storage mobnet:tmp scheck[0] run return 1
execute unless function mobnet:ship/fits_next run return fail
data remove storage mobnet:tmp scheck[0]
return run function mobnet:ship/fits_loop
