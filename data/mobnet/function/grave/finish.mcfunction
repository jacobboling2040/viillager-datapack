$xp add @s $(levels) levels
$xp add @s $(points) points
$clear @s minecraft:compass[minecraft:custom_data~{mobnet:{grave:$(id)}}]
$data remove storage mobnet:graves list[{id:$(id)}]
$data remove storage mobnet:backup graves[{id:$(id)}]
