# Bedrock players (through Geyser) get a relative rotate turned into a jump of about 90 degrees,
# so they get no screen kick; Java players get the kick.
$execute unless function mobnet:gun/is_bedrock run rotate @s ~$(side) ~-$(up)
