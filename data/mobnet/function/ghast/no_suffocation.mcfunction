# as a new happy ghast: blocks can't suffocate it. Only an enchantment can switch off one kind of
# damage, so it wears an enchanted feather in its boots slot, which is never drawn or dropped.
# (`item replace` refuses that slot on a ghast, so the data is written directly.)
# New enchantments only load on a restart: until then the last line keeps this function from loading.
data modify entity @s equipment.feet set value {id:"minecraft:feather",count:1,components:{"minecraft:enchantments":{"mobnet:no_suffocation":1}}}
data modify entity @s drop_chances.feet set value 0f
execute if items entity @s armor.feet minecraft:feather[minecraft:enchantments~[{enchantments:"mobnet:no_suffocation",levels:1}]] run tag @s add mobnet.no_suffocation
