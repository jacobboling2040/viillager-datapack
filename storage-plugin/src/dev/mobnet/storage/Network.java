package dev.mobnet.storage;

import java.util.ArrayDeque;
import java.util.ArrayList;
import java.util.Deque;
import java.util.EnumSet;
import java.util.HashMap;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Set;
import java.util.function.Predicate;
import org.bukkit.Chunk;
import org.bukkit.Material;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.Chest;
import org.bukkit.block.Container;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.ItemStack;
import org.bukkit.loot.Lootable;

/**
 * The chests and barrels joined to a Heart at this moment, and moving items in and out of them. These are the containers'
 * own inventories, so it is only good for the tick it was made in.
 */
final class Network {
    private static final BlockFace[] SIDES = {BlockFace.UP, BlockFace.DOWN, BlockFace.NORTH, BlockFace.EAST, BlockFace.SOUTH, BlockFace.WEST};
    private static final Set<Material> JOIN = EnumSet.noneOf(Material.class);

    static {
        for (Material m : Material.values()) {
            // every kind of chest, copper ones too, but not the ender chest
            if (!m.isLegacy() && m.isBlock() && (m == Material.BARREL || m.getKey().getKey().endsWith("chest") && m != Material.ENDER_CHEST)) {
                JOIN.add(m);
            }
        }
    }

    final List<Inventory> inventories = new ArrayList<>();
    /** Chunks next to a joined container that are not loaded, so there might be more. */
    final Set<Long> missing = new HashSet<>();
    boolean capped;
    int refused;

    /**
     * Follows the containers outwards from the Heart.
     *
     * @param allowed what is known about which containers the player may open; what is not known yet is asked of `mayOpen`
     */
    static Network find(Block heart, int most, Map<Block, Boolean> allowed, Predicate<Block> mayOpen, Predicate<Block> isShop) {
        Network found = new Network();
        Set<Block> seen = new HashSet<>(Set.of(heart));
        Deque<Block> next = new ArrayDeque<>(seen);
        while (!next.isEmpty()) {
            Block from = next.poll();
            for (BlockFace side : SIDES) {
                Block block = from.getRelative(side);
                if (!seen.add(block)) {
                    continue;
                }
                if (!block.getWorld().isChunkLoaded(block.getX() >> 4, block.getZ() >> 4)) {
                    found.missing.add(Chunk.getChunkKey(block.getX() >> 4, block.getZ() >> 4));
                    continue;
                }
                if (!JOIN.contains(block.getType()) || !(block.getState(false) instanceof Container container)
                        || container.isLocked() || container instanceof Lootable loot && loot.hasLootTable() || isShop.test(block)) {
                    continue;
                }
                if (found.inventories.size() >= most) {
                    found.capped = true;
                    return found;
                }
                Boolean may = allowed.get(block);
                if (may == null) {
                    may = mayOpen.test(block);
                    allowed.put(block, may);
                }
                if (!may) {
                    found.refused++;
                    continue;
                }
                // of this half only: the other half of a double chest is found by itself
                found.inventories.add(container instanceof Chest chest ? chest.getBlockInventory() : container.getInventory());
                next.add(block);
            }
        }
        return found;
    }

    /** Everything stored: one of each kind of item, and how many there are. */
    static final class Tally {
        final Map<ItemStack, Integer> amounts = new HashMap<>();
        int items;
        int used;
        int slots;
    }

    Tally tally() {
        Tally tally = new Tally();
        for (Inventory inventory : inventories) {
            tally.slots += inventory.getSize();
            for (ItemStack stack : inventory.getStorageContents()) {
                if (stack != null && !stack.isEmpty()) {
                    tally.used++;
                    tally.items += stack.getAmount();
                    tally.amounts.merge(stack.asOne(), stack.getAmount(), Integer::sum); // a copy, as the stack itself can change
                }
            }
        }
        return tally;
    }

    /** Takes up to this many out; returns how many it got. */
    int take(ItemStack kind, int amount) {
        int left = amount;
        for (Inventory inventory : inventories) {
            for (int i = 0; i < inventory.getSize() && left > 0; i++) {
                ItemStack stack = inventory.getItem(i);
                if (stack != null && stack.isSimilar(kind)) {
                    int now = Math.min(left, stack.getAmount());
                    inventory.setItem(i, now == stack.getAmount() ? null : stack.asQuantity(stack.getAmount() - now));
                    left -= now;
                }
            }
        }
        return amount - left;
    }

    /** Puts a stack in, first where there is more of the same; returns how many did not fit. */
    int put(ItemStack stack) {
        int most = stack.getMaxStackSize();
        int left = stack.getAmount();
        for (boolean onTop : new boolean[] {true, false}) {
            for (Inventory inventory : inventories) {
                for (int i = 0; i < inventory.getSize() && left > 0; i++) {
                    ItemStack there = inventory.getItem(i);
                    boolean empty = there == null || there.isEmpty();
                    if (onTop ? empty || there.getAmount() >= most || !there.isSimilar(stack) : !empty) {
                        continue;
                    }
                    int before = empty ? 0 : there.getAmount();
                    int now = Math.min(left, most - before);
                    inventory.setItem(i, stack.asQuantity(before + now));
                    left -= now;
                }
            }
        }
        return left;
    }
}
