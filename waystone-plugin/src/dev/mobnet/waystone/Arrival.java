package dev.mobnet.waystone;

import java.util.EnumSet;
import java.util.Set;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.Tag;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.util.BoundingBox;

/** Finds where a traveller can stand beside a waystone. */
final class Arrival {
    /** Only the blocks right around it: further away could be behind someone's wall. */
    private static final BlockFace[] AROUND = {BlockFace.SOUTH, BlockFace.WEST, BlockFace.NORTH, BlockFace.EAST,
            BlockFace.SOUTH_WEST, BlockFace.NORTH_WEST, BlockFace.NORTH_EAST, BlockFace.SOUTH_EAST};
    /** Things that hurt, trap, move or give way under a player. */
    private static final Set<Material> BAD = EnumSet.of(Material.MAGMA_BLOCK, Material.CAMPFIRE, Material.SOUL_CAMPFIRE, Material.CACTUS,
            Material.FIRE, Material.SOUL_FIRE, Material.SWEET_BERRY_BUSH, Material.WITHER_ROSE, Material.POWDER_SNOW, Material.COBWEB,
            Material.NETHER_PORTAL, Material.END_PORTAL, Material.END_GATEWAY, Material.POINTED_DRIPSTONE, Material.BIG_DRIPLEAF,
            Material.TRIPWIRE, Material.LAVA_CAULDRON);

    private Arrival() {
    }

    /** A safe place, facing the waystone, or null. The chunks around it have to be loaded. */
    static Location beside(Block stone) {
        for (int up : new int[]{0, 1, -1}) {
            for (BlockFace side : AROUND) {
                Block feet = stone.getRelative(side.getModX(), up, side.getModZ());
                double y = standingHeight(feet);
                if (!Double.isNaN(y)) {
                    Location spot = new Location(stone.getWorld(), feet.getX() + .5, y, feet.getZ() + .5);
                    return spot.setDirection(stone.getLocation().add(.5, 0, .5).toVector().subtract(feet.getLocation().add(.5, 0, .5).toVector()).setY(0));
                }
            }
        }
        return null;
    }

    /** How high a player whose feet are in this block would stand, or NaN if they can't safely. */
    private static double standingHeight(Block feet) {
        World world = feet.getWorld();
        Block floor = feet.getRelative(BlockFace.DOWN);
        if (floor.getY() < world.getMinHeight() || bad(feet) || bad(feet.getRelative(BlockFace.UP)) || bad(floor)) {
            return Double.NaN;
        }
        double y = top(feet); // a carpet, snow or a slab
        if (y == 0) {
            y = top(floor) - 1;
            if (y < -.2 || y > 0) { // open air, or a fence
                return Double.NaN;
            }
        } else if (y > .5) {
            return Double.NaN;
        }
        y += feet.getY();
        double x = feet.getX() + .5;
        double z = feet.getZ() + .5;
        return world.hasCollisionsIn(new BoundingBox(x - .3, y + .01, z - .3, x + .3, y + 1.8, z + .3)) ? Double.NaN : y;
    }

    /** How high the middle of the block holds someone up; 0 if it does not. */
    private static double top(Block block) {
        return block.getCollisionShape().getBoundingBoxes().stream()
                .filter(b -> b.getMinX() < .5 && b.getMaxX() > .5 && b.getMinZ() < .5 && b.getMaxZ() > .5)
                .mapToDouble(BoundingBox::getMaxY).max().orElse(0);
    }

    private static boolean bad(Block block) {
        return !block.getWorld().getFluidData(block.getX(), block.getY(), block.getZ()).getFluidType().equals(org.bukkit.Fluid.EMPTY)
                || BAD.contains(block.getType()) || Tag.PRESSURE_PLATES.isTagged(block.getType());
    }
}
