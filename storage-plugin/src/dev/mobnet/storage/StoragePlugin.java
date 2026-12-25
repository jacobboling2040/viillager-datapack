package dev.mobnet.storage;

import dev.mobnet.storage.Crafting.Craft;
import dev.mobnet.storage.Network.Tally;
import io.papermc.paper.command.brigadier.BasicCommand;
import io.papermc.paper.command.brigadier.CommandSourceStack;
import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.datacomponent.item.ItemLore;
import io.papermc.paper.datacomponent.item.TooltipDisplay;
import io.papermc.paper.event.server.ServerResourcesReloadedEvent;
import io.papermc.paper.plugin.lifecycle.event.types.LifecycleEvents;
import java.lang.reflect.Method;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.Comparator;
import java.util.HashMap;
import java.util.HashSet;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.stream.Stream;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.Bukkit;
import org.bukkit.Chunk;
import org.bukkit.GameMode;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.SoundCategory;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.data.BlockData;
import org.bukkit.command.CommandSender;
import org.bukkit.enchantments.Enchantment;
import org.bukkit.entity.Player;
import org.bukkit.event.Event;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockExplodeEvent;
import org.bukkit.event.block.BlockPistonExtendEvent;
import org.bukkit.event.block.BlockPistonRetractEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.event.entity.EntityChangeBlockEvent;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.inventory.ClickType;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryCloseEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.inventory.InventoryType;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemRarity;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.ShapedRecipe;
import org.bukkit.inventory.meta.BlockDataMeta;
import org.bukkit.inventory.meta.EnchantmentStorageMeta;
import org.bukkit.persistence.PersistentDataContainer;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.Plugin;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;

/**
 * One window for all chests and barrels that touch a Storage Heart, directly or through each other.
 *
 * <p>The items stay in the chests. The window only shows copies and every click in it is cancelled; what a click asks for
 * is then done with the chests themselves, as they are at that moment. So any number of players, hoppers and open chests
 * can work on the same items.
 */
public final class StoragePlugin extends JavaPlugin implements Listener {
    private static final int PAGE = 45;
    private static final int SIZE = 54;
    private static final int PREVIOUS = 45;
    private static final int SEARCH = 46;
    private static final int SORT = 47;
    private static final int INFO = 48;
    private static final int CRAFT = 49;
    private static final int STORE = 50;
    private static final int NEXT = 53;
    private static final double REACH = 8;

    /** A mushroom block with pores on every side: nobody sees or places one, so the resource pack (tools/draw_storage.py)
     * and Geyser (tools/build_bedrock.py) can give it the Heart's look. */
    private final BlockData look = Material.BROWN_MUSHROOM_BLOCK.createBlockData("[down=false,east=false,north=false,south=false,up=false,west=false]");
    private final NamespacedKey heartKey = new NamespacedKey(this, "storage_heart"); // of the recipe, and the mark on the item
    private final NamespacedKey remoteKey = new NamespacedKey(this, "storage_remote");
    private final NamespacedKey linkKey = new NamespacedKey(this, "link");

    private final Set<Window> windows = new HashSet<>(); // open or about to be
    private final Map<UUID, Window> searching = new HashMap<>(); // to come back to
    private Collection<List<Craft>> crafts; // null until needed
    private final Screens java = new JavaDialogs();
    private BedrockForms bedrock; // null without Floodgate
    private Plugin shops; // null without Shop.jar
    private Method shopAt;

    /** What is shown in one slot. For a craft, `craft` is a recipe there is enough for. */
    private record Shown(ItemStack item, int amount, Craft craft, Map<ItemStack, Integer> uses) {
    }

    private static final class Window implements InventoryHolder {
        final Player p;
        final Block heart;
        final String id;
        final boolean remote;
        final Inventory view;
        String query = "";
        boolean byAmount;
        boolean crafting;
        int page;
        final Map<Block, Boolean> allowed = new HashMap<>();
        final Set<Long> held = new HashSet<>(); // chunks
        final Set<Long> absent = new HashSet<>(); // chunks that were never made
        final Map<ItemStack, String> names = new HashMap<>();
        List<Shown> shown = List.of();
        BukkitTask refresh;

        Window(Player p, Block heart, String id, boolean remote) {
            this.p = p;
            this.heart = heart;
            this.id = id;
            this.remote = remote;
            view = Bukkit.createInventory(this, SIZE, Component.text("Storage"));
        }

        /** The same place and settings, for after a search. */
        Window again() {
            Window w = new Window(p, heart, id, remote);
            w.query = query;
            w.byAmount = byAmount;
            w.crafting = crafting;
            return w;
        }

        @Override
        public Inventory getInventory() {
            return view;
        }
    }

    @Override
    public void onEnable() {
        saveDefaultConfig();
        shops = getServer().getPluginManager().getPlugin("Shop");
        if (shops != null) {
            try {
                shopAt = shops.getClass().getDeclaredMethod("at", Block.class);
                shopAt.setAccessible(true);
            } catch (ReflectiveOperationException e) {
                getSLF4JLogger().error("This Shop.jar is not supported, so storage is off: it could empty shops", e);
                getServer().getPluginManager().disablePlugin(this);
                return;
            }
        }
        if (getServer().getPluginManager().isPluginEnabled("floodgate")) {
            bedrock = new BedrockForms(this);
        }
        getServer().getPluginManager().registerEvents(this, this);
        getLifecycleManager().registerEventHandler(LifecycleEvents.COMMANDS, event ->
                event.registrar().register("storage", "Open the storage your remote is linked to", new StorageCommand()));
        addRecipes();
    }

    @Override
    public void onDisable() {
        for (Window w : List.copyOf(windows)) {
            if (window(w.p) == w) {
                w.p.closeInventory();
            }
            release(w);
        }
    }

    // ---------------------------------------------------------------- the items

    private static Component line(String text, NamedTextColor colour) {
        return Component.text(text, colour).decoration(TextDecoration.ITALIC, false);
    }

    private ItemStack heart() {
        ItemStack item = ItemStack.of(Material.BROWN_MUSHROOM_BLOCK);
        item.editMeta(meta -> {
            meta.itemName(Component.text("Storage Heart"));
            meta.setItemModel(new NamespacedKey("mobnet", "storage_heart"));
            meta.lore(List.of(line("Joins all chests and barrels that touch it", NamedTextColor.GRAY), line("or each other", NamedTextColor.GRAY)));
            meta.getPersistentDataContainer().set(heartKey, PersistentDataType.BOOLEAN, true);
            ((BlockDataMeta) meta).setBlockData(look);
        });
        return item;
    }

    private ItemStack remote() {
        ItemStack item = ItemStack.of(Material.TRIAL_KEY); // does nothing by itself and is in no recipe, like the backpack
        item.setData(DataComponentTypes.ITEM_MODEL, Key.key("mobnet", "storage_remote"));
        item.setData(DataComponentTypes.ITEM_NAME, Component.text("Storage Remote"));
        item.setData(DataComponentTypes.RARITY, ItemRarity.RARE);
        item.setData(DataComponentTypes.MAX_STACK_SIZE, 1);
        item.setData(DataComponentTypes.LORE, ItemLore.lore(List.of(line("Right-click a Storage Heart to link it", NamedTextColor.GRAY))));
        item.editPersistentDataContainer(data -> data.set(remoteKey, PersistentDataType.BOOLEAN, true));
        return item;
    }

    private boolean isHeart(ItemStack item) {
        return item != null && item.getType() == Material.BROWN_MUSHROOM_BLOCK && item.getPersistentDataContainer().has(heartKey);
    }

    private boolean isRemote(ItemStack item) {
        return item != null && item.getType() == Material.TRIAL_KEY && item.getPersistentDataContainer().has(remoteKey);
    }

    private void addRecipes() {
        ShapedRecipe heart = new ShapedRecipe(heartKey, heart());
        heart.shape("ICI", "CDC", "ICI");
        heart.setIngredient('I', Material.IRON_INGOT);
        heart.setIngredient('C', Material.CHEST);
        heart.setIngredient('D', Material.DIAMOND);
        ShapedRecipe remote = new ShapedRecipe(remoteKey, remote());
        remote.shape(" E ", "SCS", " D ");
        remote.setIngredient('E', Material.ENDER_EYE);
        remote.setIngredient('S', Material.ECHO_SHARD);
        remote.setIngredient('C', Material.COMPASS);
        remote.setIngredient('D', Material.DIAMOND_BLOCK);
        for (ShapedRecipe recipe : List.of(heart, remote)) {
            getServer().removeRecipe(recipe.getKey());
            getServer().addRecipe(recipe);
        }
        getServer().updateRecipes();
    }

    @EventHandler
    public void onReload(ServerResourcesReloadedEvent event) { // which forgets the recipes of plugins
        crafts = null;
        addRecipes();
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent event) {
        event.getPlayer().discoverRecipes(List.of(heartKey, remoteKey));
    }

    // ---------------------------------------------------------------- the block

    /** Where the mark of a Heart at this block is kept, in the chunk's data. */
    private NamespacedKey markOf(Block block) {
        return new NamespacedKey(this, "heart." + (block.getX() & 15) + "." + block.getY() + "." + (block.getZ() & 15));
    }

    /** The id of the Heart at a block, or null if there is none. */
    private String at(Block block) {
        return block == null || block.getType() != Material.BROWN_MUSHROOM_BLOCK || !block.getBlockData().equals(look) ? null
                : block.getChunk().getPersistentDataContainer().get(markOf(block), PersistentDataType.STRING);
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onPlaced(BlockPlaceEvent event) {
        if (event.canBuild() && isHeart(event.getItemInHand())) {
            Block block = event.getBlockPlaced();
            block.getChunk().getPersistentDataContainer().set(markOf(block), PersistentDataType.STRING, UUID.randomUUID().toString());
            say(event.getPlayer(), "Put chests and barrels against it, then right-click it.", true);
        }
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onBroken(BlockBreakEvent event) {
        Block block = event.getBlock();
        if (at(block) == null) {
            return;
        }
        block.getChunk().getPersistentDataContainer().remove(markOf(block));
        event.setDropItems(false);
        if (event.getPlayer().getGameMode() != GameMode.CREATIVE) {
            block.getWorld().dropItemNaturally(block.getLocation(), heart());
        }
    }

    @EventHandler
    public void onExplode(EntityExplodeEvent event) {
        event.blockList().removeIf(b -> at(b) != null);
    }

    @EventHandler
    public void onExplode(BlockExplodeEvent event) {
        event.blockList().removeIf(b -> at(b) != null);
    }

    @EventHandler(ignoreCancelled = true)
    public void onPush(BlockPistonExtendEvent event) {
        event.setCancelled(event.getBlocks().stream().anyMatch(b -> at(b) != null));
    }

    @EventHandler(ignoreCancelled = true)
    public void onPull(BlockPistonRetractEvent event) {
        event.setCancelled(event.getBlocks().stream().anyMatch(b -> at(b) != null));
    }

    @EventHandler(ignoreCancelled = true)
    public void onMobChange(EntityChangeBlockEvent event) { // a wither breaks blocks it touches
        event.setCancelled(at(event.getBlock()) != null);
    }

    // HIGH, so that a shop or anything else that opens its own screen goes first
    @EventHandler(priority = EventPriority.HIGH)
    public void onInteract(PlayerInteractEvent event) {
        if (event.getHand() == null || !event.getAction().isRightClick()) {
            return;
        }
        Player p = event.getPlayer();
        Block clicked = event.getAction() == Action.RIGHT_CLICK_BLOCK ? event.getClickedBlock() : null;
        String id = at(clicked);
        boolean remote = isRemote(event.getItem());
        if (id != null) {
            if (event.useInteractedBlock() == Event.Result.DENY || !remote && p.isSneaking()
                    && !(p.getInventory().getItemInMainHand().isEmpty() && p.getInventory().getItemInOffHand().isEmpty())) {
                return; // sneaking places a block against it instead
            }
            event.setCancelled(true);
            if (remote) {
                link(p, event.getHand(), clicked, id);
            } else if (event.getHand() == EquipmentSlot.HAND) {
                open(new Window(p, clicked, id, false));
            }
        } else if (remote) {
            event.setUseItemInHand(Event.Result.DENY);
            if (event.getHand() == EquipmentSlot.OFF_HAND && !p.getInventory().getItemInMainHand().isEmpty()
                    || clicked != null && !p.isSneaking() && isUsed(clicked)) {
                return; // the click was meant for something else
            }
            event.setUseInteractedBlock(Event.Result.DENY);
            openWith(p, event.getItem());
        }
    }

    @SuppressWarnings("deprecation")
    private static boolean isUsed(Block block) {
        return block.getType().isInteractable();
    }

    // ---------------------------------------------------------------- the remote

    private void link(Player p, EquipmentSlot hand, Block heart, String id) {
        ItemStack item = p.getInventory().getItem(hand);
        String link = String.join(" ", heart.getWorld().getKey().asString(), "" + heart.getX(), "" + heart.getY(), "" + heart.getZ(), id);
        item.editPersistentDataContainer(data -> data.set(linkKey, PersistentDataType.STRING, link));
        item.setData(DataComponentTypes.LORE, ItemLore.lore(List.of(line("Right-click to open your storage", NamedTextColor.GRAY),
                line("Linked to " + heart.getX() + " " + heart.getY() + " " + heart.getZ(), NamedTextColor.DARK_GRAY))));
        p.getInventory().setItem(hand, item);
        say(p, "Linked. Right-click with the remote to open this storage from anywhere.", true);
        p.playSound(p, Sound.BLOCK_BEACON_ACTIVATE, SoundCategory.PLAYERS, .5f, 1.6f);
    }

    /** The five parts of a remote's link, or null if it has none. */
    private String[] linkOf(ItemStack item) {
        String link = isRemote(item) ? item.getPersistentDataContainer().get(linkKey, PersistentDataType.STRING) : null;
        return link == null ? null : link.split(" ");
    }

    private void openWith(Player p, ItemStack remote) {
        String[] link = linkOf(remote);
        if (link == null) {
            say(p, "Right-click a Storage Heart with this first, to link it.", false);
            return;
        }
        World world = getServer().getWorld(NamespacedKey.fromString(link[0]));
        if (world == null) {
            say(p, "The world of that storage is not loaded.", false);
            return;
        }
        open(new Window(p, world.getBlockAt(Integer.parseInt(link[1]), Integer.parseInt(link[2]), Integer.parseInt(link[3])), link[4], true));
    }

    private boolean carriesRemoteFor(Player p, String id) {
        return Stream.concat(Arrays.stream(p.getInventory().getContents()), Stream.of(p.getItemOnCursor())).anyMatch(item -> {
            String[] link = linkOf(item);
            return link != null && link[4].equals(id);
        });
    }

    // ---------------------------------------------------------------- opening and closing

    private static Window window(Player p) {
        return p.getOpenInventory().getTopInventory().getHolder(false) instanceof Window w ? w : null;
    }

    private static boolean canOpen(Player p) {
        InventoryType screen = p.getOpenInventory().getType();
        return p.isOnline() && !p.isDead() && p.getGameMode() != GameMode.SPECTATOR // a player caught in a Mob Net is a spectator
                && (screen == InventoryType.CRAFTING || screen == InventoryType.CREATIVE);
    }

    private void open(Window w) {
        if (canOpen(w.p) && windows.stream().noneMatch(o -> o.p == w.p)) {
            windows.add(w);
            load(w, Set.of(Chunk.getChunkKey(w.heart.getX() >> 4, w.heart.getZ() >> 4)));
        }
    }

    /** Loads these chunks and keeps them loaded, then goes on until every joined container is in a loaded one. */
    private void load(Window w, Set<Long> chunks) {
        World world = w.heart.getWorld();
        Set<Long> waiting = new HashSet<>(chunks);
        for (long key : chunks) {
            world.getChunkAtAsync((int) key, (int) (key >> 32), false, true, chunk -> {
                if (!windows.contains(w)) {
                    return;
                }
                if (chunk == null) {
                    w.absent.add(key);
                } else {
                    chunk.addPluginChunkTicket(this);
                    w.held.add(key);
                }
                waiting.remove(key);
                if (waiting.isEmpty()) {
                    loaded(w);
                }
            });
        }
    }

    private void loaded(Window w) {
        if (!canOpen(w.p)) {
            release(w);
            return;
        }
        String problem = problem(w);
        if (problem != null) {
            release(w);
            say(w.p, problem, false);
            return;
        }
        Network network = network(w);
        network.missing.removeAll(w.absent);
        if (!network.missing.isEmpty()) {
            load(w, network.missing);
            return;
        }
        if (network.inventories.isEmpty()) {
            release(w);
            say(w.p, network.refused > 0 ? "You may not open the chests here." : "Put chests or barrels against the Storage Heart first.", false);
            return;
        }
        render(w, network);
        if (w.p.openInventory(w.view) == null) {
            release(w);
            return;
        }
        w.p.playSound(w.p, Sound.BLOCK_BARREL_OPEN, SoundCategory.BLOCKS, .5f, 1.2f);
        w.refresh = getServer().getScheduler().runTaskTimer(this, () -> { // others change the same chests
            if (stillGood(w)) {
                render(w, network(w));
            }
        }, 20, 20);
    }

    private void release(Window w) {
        if (!windows.remove(w)) {
            return;
        }
        if (w.refresh != null) {
            w.refresh.cancel();
        }
        World world = w.heart.getWorld();
        for (long key : w.held) {
            if (windows.stream().noneMatch(o -> o.heart.getWorld().equals(world) && o.held.contains(key))) {
                world.removePluginChunkTicket((int) key, (int) (key >> 32), this);
            }
        }
    }

    @EventHandler
    public void onClose(InventoryCloseEvent event) {
        if (event.getInventory().getHolder(false) instanceof Window w) {
            release(w);
        }
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent event) {
        searching.remove(event.getPlayer().getUniqueId());
        windows.stream().filter(w -> w.p == event.getPlayer()).toList().forEach(this::release); // one still loading
    }

    /** Why this window can't be used any more, or null. */
    private String problem(Window w) {
        if (!w.id.equals(at(w.heart))) {
            return "That Storage Heart is gone.";
        }
        if (w.remote) {
            return carriesRemoteFor(w.p, w.id) ? null : "You need the remote to do that.";
        }
        return w.p.getWorld().equals(w.heart.getWorld()) && w.p.getLocation().distance(w.heart.getLocation().toCenterLocation()) <= REACH
                ? null : "You are too far away.";
    }

    private boolean stillGood(Window w) {
        String problem = problem(w);
        if (problem != null) {
            say(w.p, problem, false);
            getServer().getScheduler().runTask(this, () -> { // not in the middle of a click
                if (window(w.p) == w) {
                    w.p.closeInventory();
                }
            });
        }
        return problem == null;
    }

    private Network network(Window w) {
        int most = Math.clamp(getConfig().getInt("max-containers", 128), 1, 1000);
        return Network.find(w.heart, most, w.allowed, block -> mayOpen(w.p, block), this::isShop);
    }

    /** Asks protection plugins such as GriefPrevention with the event of a right-click, which they refuse if the player may not open it. */
    private static boolean mayOpen(Player p, Block block) {
        PlayerInteractEvent click = new PlayerInteractEvent(p, Action.RIGHT_CLICK_BLOCK, null, block, BlockFace.UP, EquipmentSlot.HAND);
        click.callEvent();
        return click.useInteractedBlock() != Event.Result.DENY;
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

    // ---------------------------------------------------------------- what the window shows

    private static String nameOf(Window w, ItemStack item) {
        return w.names.computeIfAbsent(item, i -> PlainTextComponentSerializer.plainText().serialize(i.effectiveName()));
    }

    private static boolean matches(Window w, ItemStack item) {
        if (w.query.isEmpty()) {
            return true;
        }
        StringBuilder text = new StringBuilder(nameOf(w, item)).append(' ').append(item.getType().getKey().getKey());
        List<Enchantment> enchantments = new ArrayList<>(item.getEnchantments().keySet());
        if (item.getItemMeta() instanceof EnchantmentStorageMeta book) {
            enchantments.addAll(book.getStoredEnchants().keySet());
        }
        enchantments.forEach(e -> text.append(' ').append(e.getKey().getKey()));
        String all = text.toString().replace('_', ' ').toLowerCase(Locale.ROOT);
        return Arrays.stream(w.query.toLowerCase(Locale.ROOT).split("[\\s_]+")).allMatch(all::contains);
    }

    private void render(Window w, Network network) {
        Tally tally = network.tally();
        List<Shown> all = new ArrayList<>();
        if (w.crafting) {
            if (crafts == null) {
                crafts = Crafting.all();
            }
            for (List<Craft> ways : crafts) {
                for (Craft craft : ways) {
                    Map<ItemStack, Integer> uses = craft.plan(tally.amounts, Map.of());
                    if (uses != null) {
                        ItemStack one = craft.result().asOne();
                        if (matches(w, one)) {
                            all.add(new Shown(one, tally.amounts.getOrDefault(one, 0), craft, uses));
                        }
                        break;
                    }
                }
            }
        } else {
            tally.amounts.forEach((item, amount) -> {
                if (matches(w, item)) {
                    all.add(new Shown(item, amount, null, null));
                }
            });
        }
        Comparator<Shown> order = Comparator.comparing((Shown s) -> nameOf(w, s.item), String.CASE_INSENSITIVE_ORDER)
                .thenComparing(s -> s.item.getType()).thenComparing(s -> s.item.hashCode());
        all.sort(w.byAmount ? Comparator.comparing((Shown s) -> -s.amount).thenComparing(order) : order);

        int pages = Math.max(1, (all.size() + PAGE - 1) / PAGE);
        w.page = Math.clamp(w.page, 0, pages - 1);
        w.shown = all.stream().skip((long) w.page * PAGE).limit(PAGE).toList();
        for (int i = 0; i < PAGE; i++) {
            w.view.setItem(i, i < w.shown.size() ? picture(w, w.shown.get(i)) : null);
        }
        for (int i = PAGE; i < SIZE; i++) {
            w.view.setItem(i, blank());
        }
        String page = "Page " + (w.page + 1) + " of " + pages;
        if (w.page > 0) {
            w.view.setItem(PREVIOUS, button(Material.ARROW, "Previous page", page));
        }
        if (w.page < pages - 1) {
            w.view.setItem(NEXT, button(Material.ARROW, "Next page", page));
        }
        w.view.setItem(SEARCH, w.query.isEmpty() ? button(Material.SPYGLASS, "Search")
                : button(Material.SPYGLASS, "Search: " + w.query, all.size() + " found", "Right-click to show everything"));
        w.view.setItem(SORT, button(Material.COMPARATOR, w.byAmount ? "Sorted by amount" : "Sorted by name", "Click to change"));
        List<String> info = new ArrayList<>(List.of(String.format(Locale.ROOT, "%,d items", tally.items),
                String.format(Locale.ROOT, "%,d of %,d slots used", tally.used, tally.slots), network.inventories.size() + " chests and barrels joined"));
        if (network.capped) {
            info.add("There are more, but only this many can join");
        }
        if (network.refused > 0) {
            info.add(network.refused + " you may not open");
        }
        info.addAll(w.crafting ? List.of("", "Click: make it once", "Shift-click: make a stack")
                : List.of("", "Click: take a stack", "Right-click: take half", "Shift-click your items: store them"));
        w.view.setItem(INFO, button(Material.BOOK, "Storage", info.toArray(String[]::new)));
        w.view.setItem(CRAFT, w.crafting ? button(Material.CHEST, "Show the items") : button(Material.CRAFTING_TABLE, "Crafting", "What the stored items can make"));
        w.view.setItem(STORE, button(Material.HOPPER, "Store all", "Keeps your hotbar, armour,", "backpacks and Mob Nets"));
    }

    private static ItemStack picture(Window w, Shown s) {
        ItemStack item = s.craft != null ? s.craft.result().clone() : s.item.asQuantity(Math.min(s.amount, s.item.getMaxStackSize()));
        ItemLore old = item.getData(DataComponentTypes.LORE);
        List<Component> lore = new ArrayList<>(old == null ? List.of() : old.lines());
        if (lore.size() > 200) { // the game allows 256 lines
            lore = new ArrayList<>(lore.subList(0, 200));
        }
        if (s.craft != null) {
            lore.add(line("Uses:", NamedTextColor.YELLOW));
            for (Map.Entry<ItemStack, Integer> use : s.uses.entrySet()) {
                lore.add(line("  " + use.getValue() + " " + nameOf(w, use.getKey()), NamedTextColor.YELLOW));
            }
        }
        lore.add(line(String.format(Locale.ROOT, "Stored: %,d", s.amount), NamedTextColor.AQUA));
        item.setData(DataComponentTypes.LORE, ItemLore.lore(lore));
        return item;
    }

    private static ItemStack button(Material material, String name, String... lines) {
        ItemStack item = ItemStack.of(material);
        item.setData(DataComponentTypes.CUSTOM_NAME, line(name, NamedTextColor.GREEN));
        item.setData(DataComponentTypes.LORE, ItemLore.lore(Arrays.stream(lines).map(l -> line(l, NamedTextColor.GRAY)).toList()));
        return item;
    }

    private static ItemStack blank() {
        ItemStack item = ItemStack.of(Material.GRAY_STAINED_GLASS_PANE);
        item.setData(DataComponentTypes.TOOLTIP_DISPLAY, TooltipDisplay.tooltipDisplay().hideTooltip(true));
        return item;
    }

    // ---------------------------------------------------------------- clicks

    @EventHandler(priority = EventPriority.HIGHEST, ignoreCancelled = true)
    public void onClick(InventoryClickEvent event) {
        if (!(event.getView().getTopInventory().getHolder(false) instanceof Window w) || event.getClickedInventory() == null) {
            return;
        }
        boolean top = event.getClickedInventory() == event.getView().getTopInventory();
        if (!top && !event.isShiftClick() && event.getClick() != ClickType.DOUBLE_CLICK) {
            return; // moves things about in the player's own inventory
        }
        event.setCancelled(true); // a double click too, as it gathers items from both halves
        if (!event.isLeftClick() && !event.isRightClick() || event.getClick() == ClickType.DOUBLE_CLICK || !stillGood(w)) {
            return;
        }
        Network network = network(w);
        ItemStack cursor = w.p.getItemOnCursor();
        int slot = event.getSlot();
        if (!top) {
            ItemStack item = w.p.getInventory().getItem(slot);
            if (item != null && !item.isEmpty()) {
                w.p.getInventory().setItem(slot, rest(item, store(w, network, item)));
            }
        } else if (slot >= PAGE) {
            press(w, network, slot, event.isRightClick());
        } else if (!cursor.isEmpty()) {
            ItemStack given = event.isRightClick() ? cursor.asOne() : cursor.clone();
            int stored = given.getAmount() - store(w, network, given);
            w.p.setItemOnCursor(rest(cursor, cursor.getAmount() - stored));
        } else if (slot < w.shown.size()) {
            Shown s = w.shown.get(slot);
            if (s.craft == null) {
                takeOut(w, network, s.item, event.isRightClick() && !event.isShiftClick());
            } else {
                craft(w, network, s.craft, event.isShiftClick());
            }
        }
        render(w, network(w));
    }

    @EventHandler(ignoreCancelled = true)
    public void onDrag(InventoryDragEvent event) {
        if (event.getView().getTopInventory().getHolder(false) instanceof Window && event.getRawSlots().stream().anyMatch(slot -> slot < SIZE)) {
            event.setCancelled(true);
        }
    }

    private void press(Window w, Network network, int slot, boolean right) {
        switch (slot) {
            case PREVIOUS -> w.page--;
            case NEXT -> w.page++;
            case SEARCH -> {
                w.page = 0;
                if (right) {
                    w.query = "";
                } else {
                    getServer().getScheduler().runTask(this, () -> {
                        if (window(w.p) == w) {
                            w.p.closeInventory();
                            searching.put(w.p.getUniqueId(), w);
                            (bedrock != null && bedrock.isBedrock(w.p) ? bedrock : java).askSearch(w.p, w.query);
                        }
                    });
                }
            }
            case SORT -> {
                w.byAmount = !w.byAmount;
                w.page = 0;
            }
            case CRAFT -> {
                w.crafting = !w.crafting;
                w.page = 0;
            }
            case STORE -> storeAll(w, network);
            default -> {
                return;
            }
        }
        w.p.playSound(w.p, Sound.UI_BUTTON_CLICK, SoundCategory.MASTER, .3f, 1.2f);
    }

    // ---------------------------------------------------------------- moving items

    private static ItemStack rest(ItemStack item, int left) {
        return left == 0 ? null : item.asQuantity(left);
    }

    /** Returns how many did not fit, which the player is told. */
    private int store(Window w, Network network, ItemStack item) {
        int left = network.put(item);
        if (left > 0) {
            say(w.p, "The storage is full.", false);
        } else {
            w.p.playSound(w.p, Sound.ITEM_BUNDLE_INSERT, SoundCategory.PLAYERS, .6f, 1);
        }
        return left;
    }

    private void storeAll(Window w, Network network) {
        int stored = 0;
        int left = 0;
        for (int i = 9; i < 36; i++) { // not the hotbar, armour and off hand
            ItemStack item = w.p.getInventory().getItem(i);
            if (item == null || item.isEmpty() || isKept(item)) {
                continue;
            }
            int over = network.put(item);
            stored += item.getAmount() - over;
            left += over;
            w.p.getInventory().setItem(i, rest(item, over));
        }
        say(w.p, left > 0 ? "The storage is full. Stored " + stored + ", " + left + " did not fit." : stored == 0 ? "Nothing to store." : "Stored " + stored + " items.", left == 0);
    }

    /** Backpacks, Mob Nets and remotes, all told by their look. */
    private static boolean isKept(ItemStack item) {
        Key model = item.getData(DataComponentTypes.ITEM_MODEL);
        return model != null && model.namespace().equals("mobnet")
                && (model.value().startsWith("net") || model.value().equals("backpack") || model.value().equals("storage_remote"));
    }

    /** How many of an item the player has room for. */
    private static int room(Player p, ItemStack item) {
        int room = 0;
        for (ItemStack there : p.getInventory().getStorageContents()) {
            room += there == null || there.isEmpty() ? item.getMaxStackSize() : there.isSimilar(item) ? Math.max(0, item.getMaxStackSize() - there.getAmount()) : 0;
        }
        return room;
    }

    /** Hands over items in stacks of the right size. There is room, as `room` said; if not, they land at the player's feet. */
    private static void give(Player p, ItemStack kind, int amount) {
        for (int left = amount; left > 0; left -= kind.getMaxStackSize()) {
            p.getInventory().addItem(kind.asQuantity(Math.min(left, kind.getMaxStackSize()))).values().forEach(over -> p.getWorld().dropItem(p.getLocation(), over));
        }
    }

    private void takeOut(Window w, Network network, ItemStack kind, boolean half) {
        int stack = Math.min(kind.getMaxStackSize(), network.tally().amounts.getOrDefault(kind, 0));
        int wanted = Math.min(half ? (stack + 1) / 2 : stack, room(w.p, kind));
        if (stack > 0 && wanted == 0) {
            say(w.p, "Your inventory is full.", false);
            return;
        }
        give(w.p, kind, network.take(kind, wanted));
        w.p.playSound(w.p, Sound.ENTITY_ITEM_PICKUP, SoundCategory.PLAYERS, .2f, 1.4f);
    }

    /** Makes it once, or as often as fits in a stack. All of it is worked out before anything moves. */
    private void craft(Window w, Network network, Craft craft, boolean stack) {
        ItemStack kind = craft.result().asOne();
        int each = craft.result().getAmount();
        int most = stack ? Math.max(1, kind.getMaxStackSize() / each) : 1;
        int room = room(w.p, kind);
        Map<ItemStack, Integer> have = network.tally().amounts;
        Map<ItemStack, Integer> spent = new LinkedHashMap<>();
        int times = 0;
        while (times < most && (times + 1) * each <= room) {
            Map<ItemStack, Integer> use = craft.plan(have, spent);
            if (use == null) {
                break;
            }
            use.forEach((item, amount) -> spent.merge(item, amount, Integer::sum));
            times++;
        }
        if (times == 0) {
            say(w.p, room < each ? "Your inventory is full." : "There is not enough for that any more.", false);
            return;
        }
        spent.forEach(network::take);
        give(w.p, kind, times * each);
        spent.forEach((item, amount) -> { // empty buckets and bottles
            Material left = item.getType().getCraftingRemainingItem();
            if (left != null && !left.isAir()) {
                ItemStack one = ItemStack.of(left);
                for (int n = amount; n > 0; n -= one.getMaxStackSize()) {
                    give(w.p, one, network.put(one.asQuantity(Math.min(n, one.getMaxStackSize()))));
                }
            }
        });
        w.p.playSound(w.p, Sound.BLOCK_CRAFTER_CRAFT, SoundCategory.PLAYERS, .6f, 1);
    }

    // ---------------------------------------------------------------- /storage

    private static void say(CommandSender to, String text, boolean good) {
        Component message = Component.text(text, good ? NamedTextColor.GREEN : NamedTextColor.RED);
        if (to instanceof Player p) {
            p.sendActionBar(message);
        } else {
            to.sendMessage(message);
        }
    }

    private final class StorageCommand implements BasicCommand {
        @Override
        public void execute(CommandSourceStack source, String[] args) {
            CommandSender sender = source.getSender();
            String what = args.length == 0 ? "" : args[0].toLowerCase(Locale.ROOT);
            if (what.equals("give") && sender.hasPermission("storage.give")) {
                Player to = args.length > 1 ? getServer().getPlayerExact(args[1]) : sender instanceof Player self ? self : null;
                if (to == null) {
                    say(sender, "Use /storage give <player> [heart|remote], with someone who is online.", false);
                    return;
                }
                give(to, args.length > 2 && args[2].equalsIgnoreCase("remote") ? remote() : heart(), 1);
                return;
            }
            if (!(sender instanceof Player p)) {
                sender.sendMessage("Only players can use this.");
                return;
            }
            Window before = searching.remove(p.getUniqueId());
            if (before != null && (what.equals("search") || what.equals("back"))) {
                Window w = before.again();
                if (what.equals("search")) {
                    String typed = String.join(" ", Arrays.copyOfRange(args, 1, args.length)).strip();
                    w.query = typed.substring(0, Math.min(typed.length(), Screens.LONGEST));
                }
                open(w);
                return;
            }
            Arrays.stream(p.getInventory().getContents()).filter(i -> linkOf(i) != null).findFirst().ifPresentOrElse(remote -> openWith(p, remote),
                    () -> say(p, "Right-click a Storage Heart, or link a Storage Remote to one.", false));
        }

        @Override
        public Collection<String> suggest(CommandSourceStack source, String[] args) {
            if (!source.getSender().hasPermission("storage.give")) {
                return List.of();
            }
            return args.length <= 1 ? List.of("give") : args.length == 2 ? getServer().getOnlinePlayers().stream().map(Player::getName).toList()
                    : args.length == 3 ? List.of("heart", "remote") : List.of();
        }
    }
}
