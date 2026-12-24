package dev.mobnet.waystone;

import java.util.UUID;
import org.bukkit.Bukkit;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.entity.TextDisplay;

/** One placed waystone. */
final class Waystone {
    record Pos(String world, int x, int y, int z) {
        static Pos of(Block b) {
            return new Pos(b.getWorld().getKey().asString(), b.getX(), b.getY(), b.getZ());
        }

        /** Null while that world is not loaded. */
        World bukkitWorld() {
            return Bukkit.getWorld(NamespacedKey.fromString(world));
        }

        /** The block, or null while its chunk or world is not loaded. */
        Block block() {
            World w = bukkitWorld();
            return w != null && w.isChunkLoaded(x >> 4, z >> 4) ? w.getBlockAt(x, y, z) : null;
        }

        String dimension() {
            return switch (world) {
                case "minecraft:overworld" -> "in the Overworld";
                case "minecraft:the_nether" -> "in the Nether";
                case "minecraft:the_end" -> "in the End";
                default -> "in " + world;
            };
        }
    }

    final int id; // never used twice, so that an old menu can't lead to another waystone
    final Pos pos;
    final UUID owner;
    String ownerName;
    String name;
    boolean hidden; // only the owner sees and uses it
    TextDisplay label;

    Waystone(int id, Pos pos, UUID owner, String ownerName, String name) {
        this.id = id;
        this.pos = pos;
        this.owner = owner;
        this.ownerName = ownerName;
        this.name = name;
    }
}
