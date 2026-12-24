$summon marker ~ ~ ~ {Tags:["mobnet.xtick","mobnet.xnew","$(tag)"]}
ride @e[type=marker,tag=mobnet.xnew,distance=..1,limit=1] mount @s
tag @e[type=marker,tag=mobnet.xnew] remove mobnet.xnew
