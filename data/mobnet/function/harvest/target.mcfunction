# keep the box on this crop, or put one there
execute align xyz positioned ~0.5 ~ ~0.5 store success score #had mobnet.tmp run tag @e[type=interaction,tag=mobnet.harvest_box,distance=..0.1] add mobnet.keep
execute if score #had mobnet.tmp matches 0 align xyz positioned ~0.5 ~ ~0.5 run summon interaction ~ ~ ~ {Tags:["mobnet.harvest_box","mobnet.keep"],width:1.0f,height:1.0f,response:true}
