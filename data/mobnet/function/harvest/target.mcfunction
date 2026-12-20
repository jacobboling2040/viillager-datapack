# keep the box on this crop, or put one there. The box is a little bigger than the block:
# the client only clicks an entity that is strictly closer than the block behind it, and a
# full-grown crop fills its whole block, so a 1x1x1 box would lose every tie to the crop.
execute align xyz positioned ~0.5 ~ ~0.5 store success score #had mobnet.tmp run tag @e[type=interaction,tag=mobnet.harvest_box,distance=..0.1] add mobnet.keep
execute if score #had mobnet.tmp matches 0 align xyz positioned ~0.5 ~ ~0.5 run summon interaction ~ ~ ~ {Tags:["mobnet.harvest_box","mobnet.keep"],width:1.1f,height:1.1f,response:true}
