# one line, so an unloaded or out-of-world place counts as "no room" rather than an error
$execute positioned ~$(x) ~$(y) ~$(z) if block ~ ~ ~ #mobnet:ship_space run return 1
return fail
