package dev.mobnet.backpack;

import io.papermc.paper.command.brigadier.BasicCommand;
import io.papermc.paper.command.brigadier.CommandSourceStack;
import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.DamageResistant;
import io.papermc.paper.datacomponent.item.ItemContainerContents;
import io.papermc.paper.datacomponent.item.ItemLore;
import io.papermc.paper.event.server.ServerResourcesReloadedEvent;
import io.papermc.paper.plugin.lifecycle.event.types.LifecycleEvents;
import io.papermc.paper.registry.RegistryAccess;
import io.papermc.paper.registry.RegistryKey;
import io.papermc.paper.registry.keys.tags.DamageTypeTagKeys;
import java.util.Collection;
import java.util.List;
import java.util.UUID;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.Tag;
import org.bukkit.block.Block;
import org.bukkit.entity.HumanEntity;
import org.bukkit.entity.Player;
import org.bukkit.event.Event;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.entity.ItemSpawnEvent;
import org.bukkit.event.entity.PlayerDeathEvent;
import org.bukkit.event.inventory.ClickType;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryCloseEvent;
import org.bukkit.event.inventory.InventoryCreativeEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.inventory.InventoryMoveItemEvent;
import org.bukkit.event.inventory.InventoryType;
import org.bukkit.event.player.PlayerDropItemEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemRarity;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.PlayerInventory;
import org.bukkit.inventory.ShapedRecipe;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;

/**
 * Backpacks. What a backpack holds is in the item itself (its container component, as for a shulker box), so there is no
 * file that could disagree with the world, and whatever carries the item carries the contents.
 *
 * <p>While one is open its items are shown in a window. Every change is written back to the item at the start of the next
 * tick, before that tick's datapack functions and autosave. The item is found by a token it only has while it is open, so
 * a window whose backpack went elsewhere can neither write to another one nor give its items out a second time.
 */
public final class BackpackPlugin extends JavaPlugin implements Listener {
    private static final int SIZE = 27;
    /** Of one item, as JSON. Mob Nets can hold a donkey carrying more nets, so an item can otherwise be of any size. */
    private static final int MOST_DATA = 64_000;
    private static final String DOES_NOT_FIT = "Backpacks, shulker boxes and bundles don't go in a backpack, nor does anything holding one";

    private final NamespacedKey isBackpack = new NamespacedKey(this, "backpack");
    private final NamespacedKey openToken = new NamespacedKey(this, "open");

    /** An open backpack's window. */
    private static final class Window implements InventoryHolder {
        private final String token = UUID.randomUUID().toString();
        private final Inventory items;

        Window(Component title) {
            items = Bukkit.createInventory(this, SIZE, title);
        }

        @Override
        public Inventory getInventory() {
            return items;
        }
    }

    @Override
    public void onEnable() {
        getServer().getPluginManager().registerEvents(this, this);
        addRecipe();
        getLifecycleManager().registerEventHandler(LifecycleEvents.COMMANDS, event ->
                event.registrar().register("backpack", "Open the backpack you carry", new BackpackCommand()));
    }

    @Override
    public void onDisable() {
        for (Player p : getServer().getOnlinePlayers()) {
            if (window(p) != null) {
                p.closeInventory();
            }
        }
    }

    // ---------------------------------------------------------------- the item

    private ItemStack backpack() {
        ItemStack item = ItemStack.of(Material.TRIAL_KEY); // does nothing by itself and is in no recipe, like the gun parts
        item.setData(DataComponentTypes.ITEM_MODEL, Key.key("mobnet", "backpack"));
        item.setData(DataComponentTypes.ITEM_NAME, Component.text("Backpack"));
        item.setData(DataComponentTypes.RARITY, ItemRarity.UNCOMMON);
        item.setData(DataComponentTypes.MAX_STACK_SIZE, 1);
        item.setData(DataComponentTypes.LORE, ItemLore.lore(List.of(
                Component.text("Right-click to open", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false))));
        item.setData(DataComponentTypes.DAMAGE_RESISTANT, DamageResistant.damageResistant(
                RegistryAccess.registryAccess().getRegistry(RegistryKey.DAMAGE_TYPE).getTag(DamageTypeTagKeys.IS_FIRE)));
        item.editPersistentDataContainer(data -> data.set(isBackpack, PersistentDataType.BOOLEAN, true));
        return item;
    }

    private boolean isBackpack(ItemStack item) {
        return item != null && item.getType() == Material.TRIAL_KEY && item.getPersistentDataContainer().has(isBackpack);
    }

    private void addRecipe() {
        ShapedRecipe recipe = new ShapedRecipe(isBackpack, backpack());
        recipe.shape("LSL", "LCL", "LLL");
        recipe.setIngredient('L', Material.LEATHER);
        recipe.setIngredient('S', Material.STRING);
        recipe.setIngredient('C', Material.CHEST);
        getServer().removeRecipe(isBackpack);
        getServer().addRecipe(recipe);
        getServer().updateRecipes();
    }

    @EventHandler
    public void onReload(ServerResourcesReloadedEvent event) { // which forgets the recipes of plugins
        addRecipe();
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent event) {
        event.getPlayer().discoverRecipe(isBackpack);
    }

    /** Backpacks lying around survive explosions, and full ones don't vanish after five minutes. */
    @EventHandler(ignoreCancelled = true)
    public void onSpawn(ItemSpawnEvent event) {
        ItemStack item = event.getEntity().getItemStack();
        if (isBackpack(item)) {
            event.getEntity().setInvulnerable(true);
            event.getEntity().setUnlimitedLifetime(contents(item).stream().anyMatch(i -> !i.isEmpty()));
        }
    }

    // ---------------------------------------------------------------- opening, saving and closing

    private static List<ItemStack> contents(ItemStack backpack) {
        ItemContainerContents held = backpack.getData(DataComponentTypes.CONTAINER);
        return held == null ? List.of() : held.contents();
    }

    private static Window window(HumanEntity p) {
        return p.getOpenInventory().getTopInventory().getHolder(false) instanceof Window w ? w : null;
    }

    private void open(Player p, int slot) {
        ItemStack backpack = p.getInventory().getItem(slot);
        Component name = backpack.getData(DataComponentTypes.CUSTOM_NAME);
        Window window = new Window(name == null ? Component.text("Backpack") : name);
        List<ItemStack> held = contents(backpack);
        for (int i = 0; i < Math.min(SIZE, held.size()); i++) {
            window.items.setItem(i, held.get(i));
        }
        backpack.editPersistentDataContainer(data -> data.set(openToken, PersistentDataType.STRING, window.token));
        p.getInventory().setItem(slot, backpack);
        if (p.openInventory(window.items) != null) {
            p.playSound(p, Sound.ITEM_ARMOR_EQUIP_LEATHER, SoundCategory.PLAYERS, 1, 1);
        }
    }

    private boolean isOf(Window window, ItemStack item) {
        return isBackpack(item) && window.token.equals(item.getPersistentDataContainer().get(openToken, PersistentDataType.STRING));
    }

    /** The slot of the backpack this window shows, or -1 if the player no longer has it. */
    private int slotOf(Window window, Player p) {
        PlayerInventory carried = p.getInventory();
        for (int i = 0; i < carried.getSize(); i++) {
            if (isOf(window, carried.getItem(i))) {
                return i;
            }
        }
        return -1;
    }

    private void write(Window window, ItemStack backpack, boolean closing) {
        ItemStack[] items = window.items.getContents();
        for (int i = 0; i < items.length; i++) {
            items[i] = items[i] == null ? ItemStack.empty() : items[i];
        }
        if (window.items.isEmpty()) {
            backpack.resetData(DataComponentTypes.CONTAINER);
        } else {
            backpack.setData(DataComponentTypes.CONTAINER, ItemContainerContents.containerContents(List.of(items)));
        }
        if (closing) {
            backpack.editPersistentDataContainer(data -> data.remove(openToken));
        }
    }

    private void save(Window window, Player p, boolean closing) {
        int slot = slotOf(window, p);
        if (slot >= 0) {
            ItemStack backpack = p.getInventory().getItem(slot);
            write(window, backpack, closing);
            p.getInventory().setItem(slot, backpack);
        }
    }

    /** The window's items after a click or drag are only known once the event is over. */
    private void saveSoon(Window window, Player p) {
        getServer().getScheduler().runTask(this, () -> {
            if (window(p) == window) {
                save(window, p, false);
            }
        });
    }

    @EventHandler
    public void onClose(InventoryCloseEvent event) {
        if (!(event.getInventory().getHolder(false) instanceof Window window) || !(event.getPlayer() instanceof Player p)) {
            return;
        }
        if (event.getReason() != InventoryCloseEvent.Reason.DEATH) { // for that, see onDeath
            putCursorAway(window, p);
        }
        save(window, p, true);
    }

    /** The game can drop what is on the cursor on the ground, as when a player dies or leaves with a window open. */
    private void putCursorAway(Window window, Player p) {
        ItemStack cursor = p.getItemOnCursor();
        if (!cursor.isEmpty()) {
            Collection<ItemStack> left = p.getInventory().addItem(cursor).values();
            if (!left.isEmpty() && slotOf(window, p) >= 0 && fits(cursor)) {
                left = window.items.addItem(left.iterator().next()).values();
            }
            p.setItemOnCursor(left.isEmpty() ? null : left.iterator().next());
        }
    }

    /** Before the window closes. With keep_inventory on, closing saves it. Without it, what drops was already decided. */
    @EventHandler(priority = EventPriority.LOWEST)
    public void onDeath(PlayerDeathEvent event) {
        Window window = window(event.getPlayer());
        if (window != null && event.getKeepInventory()) {
            putCursorAway(window, event.getPlayer()); // so it goes into the grave too
        } else if (window != null) {
            event.getDrops().stream().filter(item -> isOf(window, item)).forEach(item -> write(window, item, true));
        }
    }

    /** Only a modified client can drop the open backpack, as clicks on it are refused below. */
    @EventHandler(priority = EventPriority.HIGHEST, ignoreCancelled = true)
    public void onDrop(PlayerDropItemEvent event) {
        Window window = window(event.getPlayer());
        ItemStack item = event.getItemDrop().getItemStack();
        if (window != null && isOf(window, item)) {
            write(window, item, true);
            event.getItemDrop().setItemStack(item);
            event.getPlayer().closeInventory();
        }
    }

    // ---------------------------------------------------------------- using it

    // HIGH, so that a shop or anything else that opens its own screen goes first. Cancelled clicks count too: a click
    // in the air always is, and a protected area should not keep players from their own things.
    @EventHandler(priority = EventPriority.HIGH)
    public void onUse(PlayerInteractEvent event) {
        if (event.getHand() == null || !event.getAction().isRightClick() || !isBackpack(event.getItem())) {
            return;
        }
        event.setUseItemInHand(Event.Result.DENY);
        Player p = event.getPlayer();
        boolean offhand = event.getHand() == EquipmentSlot.OFF_HAND;
        if (offhand && !p.getInventory().getItemInMainHand().isEmpty()) {
            return; // the click was meant for what the main hand holds
        }
        if (event.getAction() == Action.RIGHT_CLICK_BLOCK && !p.isSneaking() && isUsed(event.getClickedBlock())) {
            return;
        }
        if (canOpen(p)) {
            event.setUseInteractedBlock(Event.Result.DENY);
            open(p, offhand ? 40 : p.getInventory().getHeldItemSlot());
        }
    }

    /** Blocks a right-click does something to. The game's own list has some that only react to certain items. */
    @SuppressWarnings("deprecation")
    private static boolean isUsed(Block block) {
        return block.getType().isInteractable() && !Tag.FENCES.isTagged(block.getType()) && switch (block.getType()) {
            case PUMPKIN, REDSTONE_ORE, DEEPSLATE_REDSTONE_ORE, TNT -> false;
            default -> true;
        };
    }

    private static boolean canOpen(Player p) {
        InventoryType screen = p.getOpenInventory().getType();
        return !p.isDead() && p.getGameMode() != GameMode.SPECTATOR && (screen == InventoryType.CRAFTING || screen == InventoryType.CREATIVE);
    }

    // ---------------------------------------------------------------- what may go where

    /** Backpacks hold no storage, however deep it is hidden, so what one item can hold has a limit. */
    private boolean fits(ItemStack item) {
        if (isBackpack(item) || Tag.SHULKER_BOXES.isTagged(item.getType()) || Tag.ITEMS_BUNDLES.isTagged(item.getType())) {
            return false;
        }
        @SuppressWarnings("deprecation")
        String data = Bukkit.getUnsafe().serializeItemAsJson(item).toString();
        return data.length() <= MOST_DATA && !data.contains("minecraft:container") && !data.contains("minecraft:bundle_contents")
                && !data.contains(isBackpack.toString());
    }

    /** The item this click could put into the upper inventory, or null. */
    private static ItemStack entering(InventoryClickEvent event) {
        boolean upper = event.getClickedInventory() == event.getView().getTopInventory();
        ItemStack item = !upper ? event.isShiftClick() ? event.getCurrentItem() : null : otherItem(event);
        return item == null || item.isEmpty() ? null : item;
    }

    /** What the click would swap with the slot: the item under a number key, in the off hand or on the cursor. */
    private static ItemStack otherItem(InventoryClickEvent event) {
        PlayerInventory carried = event.getWhoClicked().getInventory();
        return event.getHotbarButton() >= 0 ? carried.getItem(event.getHotbarButton())
                : event.getClick() == ClickType.SWAP_OFFHAND ? carried.getItemInOffHand() : event.getCursor();
    }

    @EventHandler(ignoreCancelled = true)
    public void onClick(InventoryClickEvent event) {
        if (event instanceof InventoryCreativeEvent || !(event.getWhoClicked() instanceof Player p)) {
            return; // creative players can make any item they like anyway
        }
        Window window = window(p);
        ItemStack in = entering(event);
        if (window != null) {
            if (slotOf(window, p) < 0) { // something took the backpack away, and these items with it
                event.setCancelled(true);
                getServer().getScheduler().runTask(this, () -> p.closeInventory());
            } else if (isOf(window, event.getCurrentItem()) || isOf(window, otherItem(event))) {
                refuse(event, p, "Close the backpack before you move it");
            } else if (in != null && !fits(in)) {
                refuse(event, p, DOES_NOT_FIT);
            } else {
                saveSoon(window, p);
            }
        } else if (in != null && isBackpack(in) && event.getView().getTopInventory().getType() == InventoryType.SHULKER_BOX) {
            refuse(event, p, "Backpacks don't go in shulker boxes");
        }
        ItemStack slot = event.getCurrentItem();
        if (slot != null && (isBackpack(slot) && Tag.ITEMS_BUNDLES.isTagged(event.getCursor().getType())
                || isBackpack(event.getCursor()) && Tag.ITEMS_BUNDLES.isTagged(slot.getType()))) {
            refuse(event, p, "Backpacks don't go in bundles");
        }
    }

    @EventHandler(ignoreCancelled = true)
    public void onDrag(InventoryDragEvent event) {
        Inventory upper = event.getView().getTopInventory();
        if (!(event.getWhoClicked() instanceof Player p) || event.getRawSlots().stream().allMatch(slot -> slot >= upper.getSize())) {
            return;
        }
        Window window = window(p);
        if (window != null) {
            if (slotOf(window, p) < 0 || !fits(event.getOldCursor())) {
                refuse(event, p, DOES_NOT_FIT);
            } else {
                saveSoon(window, p);
            }
        } else if (upper.getType() == InventoryType.SHULKER_BOX && isBackpack(event.getOldCursor())) {
            refuse(event, p, "Backpacks don't go in shulker boxes");
        }
    }

    private static void refuse(org.bukkit.event.Cancellable event, Player p, String why) {
        event.setCancelled(true);
        p.sendActionBar(Component.text(why, NamedTextColor.RED));
    }

    /** Hoppers and droppers. */
    @EventHandler(ignoreCancelled = true)
    public void onMove(InventoryMoveItemEvent event) {
        if (event.getDestination().getType() == InventoryType.SHULKER_BOX && isBackpack(event.getItem())) {
            event.setCancelled(true);
        }
    }

    // ---------------------------------------------------------------- /backpack

    private final class BackpackCommand implements BasicCommand {
        @Override
        public void execute(CommandSourceStack source, String[] args) {
            if (args.length > 0 && args[0].equals("give") && source.getSender().hasPermission("backpack.give")) {
                Player to = args.length > 1 ? Bukkit.getPlayerExact(args[1]) : source.getExecutor() instanceof Player self ? self : null;
                if (to == null) {
                    source.getSender().sendRichMessage("<red>Use /backpack give <player>, with someone who is online.");
                    return;
                }
                to.getInventory().addItem(backpack()).values().forEach(left -> to.getWorld().dropItem(to.getLocation(), left));
                source.getSender().sendMessage(Component.text("Gave " + to.getName() + " a backpack.", NamedTextColor.GRAY));
                return;
            }
            if (!(source.getExecutor() instanceof Player p) || !canOpen(p)) {
                return;
            }
            int slot = p.getInventory().getHeldItemSlot();
            for (int i = 0; !isBackpack(p.getInventory().getItem(slot)) && i < p.getInventory().getSize(); i++) {
                slot = i;
            }
            if (isBackpack(p.getInventory().getItem(slot))) {
                open(p, slot);
            } else {
                p.sendMessage(Component.text("You don't have a backpack. Craft one from 7 leather, a string and a chest.", NamedTextColor.GRAY));
            }
        }

        @Override
        public Collection<String> suggest(CommandSourceStack source, String[] args) {
            return args.length <= 1 && source.getSender().hasPermission("backpack.give") ? List.of("give") : List.of();
        }
    }
}
