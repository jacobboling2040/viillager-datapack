package dev.mobnet.shop;

import java.util.UUID;
import org.bukkit.Bukkit;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.entity.Item;
import org.bukkit.entity.TextDisplay;
import org.bukkit.inventory.ItemStack;

/** One chest that sells one thing. The goods and the payment are in the chest itself. */
final class Shop {
    record Pos(String world, int x, int y, int z) {
        static Pos of(Block b) {
            return new Pos(b.getWorld().getKey().asString(), b.getX(), b.getY(), b.getZ());
        }

        static Pos of(Location l) {
            return new Pos(l.getWorld().getKey().asString(), l.getBlockX(), l.getBlockY(), l.getBlockZ());
        }

        /** The block, or null while its chunk or world is not loaded. */
        Block block() {
            World w = Bukkit.getWorld(NamespacedKey.fromString(world));
            return w != null && w.isChunkLoaded(x >> 4, z >> 4) ? w.getBlockAt(x, y, z) : null;
        }

        String text() {
            String where = switch (world) {
                case "minecraft:overworld" -> "";
                case "minecraft:the_nether" -> " in the Nether";
                case "minecraft:the_end" -> " in the End";
                default -> " in " + world;
            };
            return x + " " + y + " " + z + where;
        }
    }

    /** What a buyer agrees to: `amount` of `item` (a stack of one) for `price` of `currency`. */
    record Terms(ItemStack item, int amount, int price, Material currency) {
    }

    final Pos pos;
    final UUID owner;
    String ownerName;
    Terms terms;
    int stock; // as last seen, for the list while the chunk is not loaded
    int unseen; // sales the owner has not been told about
    Item icon;
    TextDisplay label;

    Shop(Pos pos, UUID owner, String ownerName, Terms terms) {
        this.pos = pos;
        this.owner = owner;
        this.ownerName = ownerName;
        this.terms = terms;
    }

    boolean soldOut() {
        return stock < terms.amount();
    }
}
