# as a player: succeeds when they joined from Bedrock (via Floodgate). Floodgate gives Bedrock players a
# UUID whose first 128 bits... i.e. whose two high ints are 0, which no Java account has.
execute store result score #u0 mobnet.tmp run data get entity @s UUID[0]
execute store result score #u1 mobnet.tmp run data get entity @s UUID[1]
execute if score #u0 mobnet.tmp matches 0 if score #u1 mobnet.tmp matches 0 run return 1
return 0
