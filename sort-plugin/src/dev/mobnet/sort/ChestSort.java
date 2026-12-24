package dev.mobnet.sort;

import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Collections;
import java.util.Comparator;
import java.util.List;
import java.util.Objects;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.GameMode;
import org.bukkit.Sound;
import org.bukkit.block.Barrel;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.Chest;
import org.bukkit.block.Container;
import org.bukkit.entity.Player;
import org.bukkit.event.Event;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockDamageEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.DoubleChestInventory;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.Damageable;
import org.bukkit.loot.Lootable;
import org.bukkit.plugin.Plugin;
import org.bukkit.plugin.java.JavaPlugin;

/** Sneak and punch a chest to sort it. */
public final class ChestSort extends JavaPlugin implements Listener {
    /** One kind of item and how many of it the chest holds. */
    private static final class Pile {
        final ItemStack item;
        final String type;
        final String name;
        final int damage;
        int amount;

        Pile(ItemStack item) {
            this.item = item;
            List<String> words = new ArrayList<>(List.of(item.getType().getKey().getKey().split("_")));
            Collections.reverse(words); // "log oak", "log birch": puts all logs together, all swords, all ingots...
            type = String.join(" ", words);
            name = PlainTextComponentSerializer.plainText().serialize(item.effectiveName());
            damage = item.getItemMeta() instanceof Damageable d && d.hasDamage() ? d.getDamage() : 0;
        }
    }

    private static final Comparator<Pile> ORDER = Comparator.comparing((Pile p) -> p.type).thenComparing(p -> p.name).thenComparing(p -> p.damage);

    private Plugin shops; // null without Shop.jar
    private Method shopAt;

    @Override
    public void onEnable() {
        shops = getServer().getPluginManager().getPlugin("Shop");
        if (shops != null) {
            try {
                shopAt = shops.getClass().getDeclaredMethod("at", Block.class);
                shopAt.setAccessible(true);
            } catch (ReflectiveOperationException e) {
                getSLF4JLogger().error("This Shop.jar is not supported, so no chest can be sorted: it might be a shop", e);
                return;
            }
        }
        getServer().getPluginManager().registerEvents(this, this);
    }

    /**
     * The start of breaking a block. The server only gets here in survival mode, within reach, outside spawn protection.
     * The event is left alone, so a player who keeps punching breaks the chest as always.
     */
    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onPunch(BlockDamageEvent event) {
        Player p = event.getPlayer();
        if (!p.isSneaking() || event.getInstaBreak() || p.getGameMode() != GameMode.SURVIVAL || !p.hasPermission("chestsort.use")
                || !(event.getBlock().getState(false) instanceof Container container)
                || !(container instanceof Chest || container instanceof Barrel)) {
            return;
        }
        Inventory inventory = container.getInventory(); // of both halves of a double chest
        List<Container> halves = inventory instanceof DoubleChestInventory both
                ? List.of((Container) both.getLeftSide().getHolder(false), (Container) both.getRightSide().getHolder(false)) : List.of(container);
        for (Container half : halves) {
            if (isShop(half.getBlock())) {
                tell(p, "Shop chests can't be sorted.", false);
                return;
            }
            if (half.isLocked()) {
                tell(p, "This is locked.", false);
                return;
            }
            if (!mayOpen(p, half.getBlock(), event.getBlockFace())) {
                return; // the plugin that protects it says why
            }
            if (half instanceof Lootable loot && loot.hasLootTable()) {
                tell(p, "Open this once before you sort it.", false);
                return;
            }
            // asked of each half: a double chest's inventory is made anew each time, so it knows no viewers
            if ((half instanceof Chest c ? c.getBlockInventory() : half.getInventory()).getViewers().stream().anyMatch(v -> v.getGameMode() != GameMode.SPECTATOR)) {
                tell(p, "Someone has this open.", false);
                return;
            }
        }
        String problem = sort(inventory);
        tell(p, problem == null ? "Sorted" : problem, problem == null);
        if (problem == null) {
            p.playSound(event.getBlock().getLocation().toCenterLocation(), Sound.ITEM_BUNDLE_INSERT, 1, 1);
        }
    }

    private boolean isShop(Block block) {
        if (shops == null || !shops.isEnabled()) {
            return false;
        }
        try {
            return shopAt.invoke(shops, block) != null;
        } catch (ReflectiveOperationException e) {
            throw new IllegalStateException(e); // nothing has been moved yet
        }
    }

    /** Asks protection plugins such as GriefPrevention with the event of a right-click, which they refuse if the player may not open it. */
    private static boolean mayOpen(Player p, Block block, BlockFace face) {
        PlayerInteractEvent click = new PlayerInteractEvent(p, Action.RIGHT_CLICK_BLOCK, null, block, face, EquipmentSlot.HAND);
        click.callEvent();
        return click.useInteractedBlock() != Event.Result.DENY;
    }

    /** Returns why it did nothing, or null if it sorted. */
    private static String sort(Inventory inventory) {
        ItemStack[] before = inventory.getStorageContents();
        List<Pile> piles = new ArrayList<>();
        for (ItemStack stack : before) {
            if (stack == null || stack.isEmpty()) {
                continue;
            }
            if (stack.getAmount() > stack.getMaxStackSize()) {
                return "This holds a stack that is too big to move."; // the server would cut it down to size
            }
            Pile pile = piles.stream().filter(k -> k.item.isSimilar(stack)).findFirst().orElse(null); // the same down to its custom data
            if (pile == null) {
                pile = new Pile(stack.clone());
                piles.add(pile);
            }
            pile.amount += stack.getAmount();
        }
        piles.sort(ORDER); // equals keep their order, so sorting twice changes nothing
        ItemStack[] after = new ItemStack[before.length];
        int slot = 0;
        for (Pile pile : piles) {
            for (int left = pile.amount; left > 0; left -= pile.item.getMaxStackSize()) {
                after[slot++] = pile.item.asQuantity(Math.min(left, pile.item.getMaxStackSize()));
            }
        }
        boolean changed = false;
        for (int i = 0; i < after.length; i++) {
            ItemStack old = before[i] == null || before[i].isEmpty() ? null : before[i];
            if (!Objects.equals(old, after[i])) {
                inventory.setItem(i, after[i]);
                changed = true;
            }
        }
        return changed ? null : "Already sorted.";
    }

    private static void tell(Player p, String text, boolean good) {
        p.sendActionBar(Component.text(text, good ? NamedTextColor.GREEN : NamedTextColor.YELLOW));
    }
}
