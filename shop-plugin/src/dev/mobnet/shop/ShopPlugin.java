package dev.mobnet.shop;

import dev.mobnet.shop.Shop.Pos;
import dev.mobnet.shop.Shop.Terms;
import io.papermc.paper.command.brigadier.BasicCommand;
import io.papermc.paper.command.brigadier.CommandSourceStack;
import io.papermc.paper.event.entity.ItemTransportingEntityValidateTargetEvent;
import io.papermc.paper.plugin.lifecycle.event.types.LifecycleEvents;
import java.io.File;
import java.io.IOException;
import java.lang.reflect.Method;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Base64;
import java.util.Collection;
import java.util.Comparator;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.function.Supplier;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.TranslatableComponent;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Sound;
import org.bukkit.block.Block;
import org.bukkit.block.BlockFace;
import org.bukkit.block.Chest;
import org.bukkit.configuration.InvalidConfigurationException;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Display;
import org.bukkit.entity.Entity;
import org.bukkit.entity.HappyGhast;
import org.bukkit.entity.Item;
import org.bukkit.entity.Player;
import org.bukkit.entity.TextDisplay;
import org.bukkit.event.Event;
import org.bukkit.event.EventException;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.block.Action;
import org.bukkit.event.block.BlockBreakEvent;
import org.bukkit.event.block.BlockExplodeEvent;
import org.bukkit.event.block.BlockPlaceEvent;
import org.bukkit.event.entity.EntityChangeBlockEvent;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.entity.ItemMergeEvent;
import org.bukkit.event.inventory.InventoryClickEvent;
import org.bukkit.event.inventory.InventoryCloseEvent;
import org.bukkit.event.inventory.InventoryDragEvent;
import org.bukkit.event.inventory.InventoryMoveItemEvent;
import org.bukkit.event.inventory.InventoryPickupItemEvent;
import org.bukkit.event.inventory.InventoryType;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.world.ChunkLoadEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.InventoryHolder;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scoreboard.Objective;
import org.bukkit.util.Vector;

/** Chest shops: players sell items for items. */
public final class ShopPlugin extends JavaPlugin implements Listener {
    private static final int MOST = 9 * 64; // of the goods or the payment in one sale
    private static final int REACH = 6;
    private static final int PAGE = 8;
    private static final int GOODS_SLOT = 11;
    private static final int BUY_SLOT = 15;

    private final Map<Pos, Shop> shops = new LinkedHashMap<>();
    private final NamespacedKey decoration = new NamespacedKey(this, "decoration");
    private final NamespacedKey toldOfGuide = new NamespacedKey(this, "told_of_guide");
    private Forms forms; // null without Floodgate

    @Override
    public void onEnable() {
        load();
        if (getServer().getPluginManager().isPluginEnabled("floodgate")) {
            forms = new Forms(this);
        }
        getServer().getPluginManager().registerEvents(this, this);
        if (getServer().getPluginManager().isPluginEnabled("GriefPrevention")) {
            letStrangersClickShopsInClaims();
        }
        getLifecycleManager().registerEventHandler(LifecycleEvents.COMMANDS, event ->
                event.registrar().register("shop", "Sell items from a chest, or see what others sell", new ShopCommand()));
        List.copyOf(shops.values()).forEach(this::refresh);
    }

    @Override
    public void onDisable() {
        for (Player p : getServer().getOnlinePlayers()) {
            if (p.getOpenInventory().getTopInventory().getHolder(false) instanceof Screen) {
                p.closeInventory(); // without this plugin its items could be taken
            }
        }
        shops.values().forEach(this::removeDecoration);
    }

    /** GriefPrevention refuses strangers any chest in a claim. By reflection, so that building needs no GriefPrevention jar. */
    private void letStrangersClickShopsInClaims() {
        try {
            Class<? extends Event> check = Class.forName("me.ryanhamshire.GriefPrevention.events.ClaimPermissionCheckEvent").asSubclass(Event.class);
            Method cause = check.getMethod("getTriggeringEvent");
            Method refuse = check.getMethod("setDenialReason", Supplier.class);
            getServer().getPluginManager().registerEvent(check, this, EventPriority.NORMAL, (listener, event) -> {
                try {
                    if (cause.invoke(event) instanceof PlayerInteractEvent click && click.getAction() == Action.RIGHT_CLICK_BLOCK
                            && at(click.getClickedBlock()) != null) {
                        refuse.invoke(event, (Object) null); // onInteract shows them the shop, not the chest
                    }
                } catch (ReflectiveOperationException e) {
                    throw new EventException(e);
                }
            }, this);
        } catch (ReflectiveOperationException e) {
            getSLF4JLogger().warn("This GriefPrevention is not supported: shops in claims only work for trusted players", e);
        }
    }

    // ---------------------------------------------------------------- the shops

    Shop at(Block block) {
        return block == null ? null : shops.get(Pos.of(block));
    }

    boolean exists(Shop shop) {
        return shops.get(shop.pos) == shop;
    }

    boolean mayRemove(Player p, Shop shop) {
        return shop.owner.equals(p.getUniqueId()) || p.hasPermission("shop.admin");
    }

    /** Every shop, those with something to sell first. */
    List<Shop> forSale() {
        return shops.values().stream().sorted(Comparator.comparing(Shop::soldOut).thenComparing(s -> plainName(s.terms.item()))).toList();
    }

    static Inventory chest(Shop shop) {
        Block block = shop.pos.block();
        return block != null && isChest(block) && block.getState(false) instanceof Chest chest ? chest.getBlockInventory() : null;
    }

    private static boolean isChest(Block block) {
        return block.getType() == Material.CHEST || block.getType() == Material.TRAPPED_CHEST;
    }

    /** Opens a shop at a chest, or changes the player's own one there. Returns what is wrong, or null if it worked. */
    String create(Player p, Block block, ItemStack goods, String amountText, String priceText, String currencyText) {
        if (block == null || !isChest(block)) {
            return "Look at a chest, then try again.";
        }
        if (p.getGameMode() != GameMode.SURVIVAL && p.getGameMode() != GameMode.CREATIVE) {
            return "You can't make a shop in this game mode.";
        }
        if (goods.isEmpty()) {
            return "Hold the item you want to sell.";
        }
        Integer amount = number(amountText);
        Integer price = number(priceText);
        if (amount == null || price == null) {
            return "The amount and the price must be whole numbers from 1 to " + MOST + ".";
        }
        Material currency = Material.matchMaterial(currencyText.strip().replace(' ', '_'));
        if (currency == null || !currency.isItem() || currency.isAir()) {
            return "There is no item called \"" + currencyText.strip() + "\".";
        }
        Terms terms = new Terms(goods.asOne(), amount, price, currency);
        if (terms.item().isSimilar(ItemStack.of(currency))) {
            return "The price can't be the same item you are selling.";
        }
        Shop shop = at(block);
        if (shop != null) {
            if (!shop.owner.equals(p.getUniqueId())) {
                return "This shop belongs to " + shop.ownerName + ".";
            }
            shop.terms = terms;
        } else {
            if (((org.bukkit.block.data.type.Chest) block.getBlockData()).getType() != org.bukkit.block.data.type.Chest.Type.SINGLE) {
                return "A shop has to be a single chest, not a double one.";
            }
            Chest chest = (Chest) block.getState(false);
            if (chest.getLootTable() != null || !chest.getBlockInventory().isEmpty()) {
                return "Empty the chest first. You can stock it once the shop is made.";
            }
            if (onShip(block)) {
                return "This chest is part of a flying ship. Put the shop on the ground.";
            }
            // whoever may not break the chest, such as a stranger in a land claim, may not lock it either
            if (!new BlockBreakEvent(block, p).callEvent()) {
                return "You can't make a shop here.";
            }
            shop = new Shop(Pos.of(block), p.getUniqueId(), p.getName(), terms);
            shops.put(shop.pos, shop);
        }
        refresh(shop);
        save();
        return null;
    }

    private static Integer number(String text) {
        try {
            int n = Integer.parseInt(text.strip());
            return n >= 1 && n <= MOST ? n : null;
        } catch (NumberFormatException e) {
            return null;
        }
    }

    /** Whether the datapack's ship list has this block: its ghast would fly off with the chest. Not for use inside a command. */
    private boolean onShip(Block block) {
        for (Entity ghast : block.getWorld().getNearbyEntities(block.getLocation(), 24, 24, 24, e -> e instanceof HappyGhast
                && e.getScoreboardTags().contains("mobnet.ship"))) {
            int[] n = Stream.of("ship", "ox", "oy", "oz").mapToInt(name -> {
                Objective o = getServer().getScoreboardManager().getMainScoreboard().getObjective("mobnet." + name);
                return o == null ? 0 : o.getScoreFor(ghast).getScore();
            }).toArray();
            Objective tmp = getServer().getScoreboardManager().getMainScoreboard().getObjective("mobnet.tmp");
            if (tmp == null) { // no datapack, no ships
                return false;
            }
            tmp.getScore("#shop").setScore(0);
            getServer().dispatchCommand(getServer().getConsoleSender(),
                    "minecraft:execute if data storage mobnet:ships list[{id:%d}].cells[{x:%d,y:%d,z:%d}] run scoreboard players set #shop mobnet.tmp 1".formatted(
                            n[0], block.getX() - n[1], block.getY() - n[2], block.getZ() - n[3]));
            if (tmp.getScore("#shop").getScore() == 1) {
                return true;
            }
        }
        return false;
    }

    /** Ends a shop. The chest and what is in it stay. */
    void remove(Shop shop) {
        shops.remove(shop.pos, shop);
        removeDecoration(shop);
        save();
    }

    /** Sells once. Returns why not, or null if it worked. `seen` is what the buyer's screen showed. */
    String buy(Player p, Shop shop, Terms seen) {
        Block block = shop.pos.block();
        Inventory chest = chest(shop);
        if (!exists(shop) || chest == null) {
            return "This shop is gone.";
        }
        if (!shop.terms.equals(seen)) {
            return "The seller just changed this shop. Check the new price.";
        }
        if (p.isDead() || p.getGameMode() == GameMode.SPECTATOR || p.getWorld() != block.getWorld()
                || p.getLocation().distance(block.getLocation()) > REACH + 4) {
            return "You are too far from the shop.";
        }
        ItemStack money = ItemStack.of(seen.currency());
        if (count(chest, seen.item()) < seen.amount()) {
            refresh(shop);
            return "Sold out.";
        }
        if (count(p.getInventory(), money) < seen.price()) {
            return "You need " + seen.price() + " × " + plainName(money) + ".";
        }
        // work it out on copies, so that a sale that does not fit changes nothing
        Inventory newChest = copy(chest);
        Inventory newPack = copy(p.getInventory());
        newChest.removeItem(stacks(seen.item(), seen.amount()));
        newPack.removeItem(stacks(money, seen.price()));
        if (!newPack.addItem(stacks(seen.item(), seen.amount())).isEmpty()) {
            return "You don't have enough room in your inventory.";
        }
        if (!newChest.addItem(stacks(money, seen.price())).isEmpty()) {
            return "The shop's chest is full. " + shop.ownerName + " has to collect the payment first.";
        }
        chest.setStorageContents(newChest.getStorageContents());
        p.getInventory().setStorageContents(newPack.getStorageContents());
        p.playSound(p, Sound.ENTITY_EXPERIENCE_ORB_PICKUP, 0.6f, 1.2f);
        Player owner = getServer().getPlayer(shop.owner);
        if (owner != null) {
            owner.sendMessage(Component.text(p.getName() + " bought ", NamedTextColor.GREEN).append(deal(seen, 1)));
        } else {
            shop.unseen++;
        }
        refresh(shop);
        save();
        return null;
    }

    static int count(Inventory inventory, ItemStack item) {
        return Arrays.stream(inventory.getStorageContents()).filter(s -> s != null && s.isSimilar(item)).mapToInt(ItemStack::getAmount).sum();
    }

    private static Inventory copy(Inventory from) {
        ItemStack[] contents = Arrays.stream(from.getStorageContents()).map(s -> s == null ? null : s.clone()).toArray(ItemStack[]::new);
        Inventory to = Bukkit.createInventory(null, contents.length);
        to.setStorageContents(contents);
        return to;
    }

    private static ItemStack[] stacks(ItemStack item, int amount) {
        List<ItemStack> out = new ArrayList<>();
        for (int left = amount; left > 0; left -= item.getMaxStackSize()) {
            out.add(item.asQuantity(Math.min(left, item.getMaxStackSize())));
        }
        return out.toArray(ItemStack[]::new);
    }

    // ---------------------------------------------------------------- the floating item and text

    /** Brings the stock count, the floating item and the text up to date. Does nothing while the chunk is not loaded. */
    private void refresh(Shop shop) {
        Block block = shop.pos.block();
        if (block == null || !exists(shop)) {
            return;
        }
        Inventory chest = chest(shop);
        if (chest == null) { // a command or a world edit took the chest
            getLogger().warning("The shop of " + shop.ownerName + " at " + shop.pos.text() + " has no chest any more, so it was removed.");
            remove(shop);
            return;
        }
        shop.stock = count(chest, shop.terms.item());
        Location center = block.getLocation().add(0.5, 0, 0.5);
        Location iconAt = center.clone().add(0, 1.05, 0);
        // a real dropped item, because Bedrock players can't see item displays
        if (shop.icon == null || !shop.icon.isValid()) {
            shop.icon = block.getWorld().dropItem(iconAt, shop.terms.item(), item -> {
                mark(item);
                item.setCanPlayerPickup(false);
                item.setCanMobPickup(false);
                item.setUnlimitedLifetime(true);
                item.setWillAge(false);
                item.setGravity(false);
                item.setInvulnerable(true);
            });
        }
        shop.icon.setItemStack(shop.terms.item());
        shop.icon.setVelocity(new Vector());
        shop.icon.teleport(iconAt);
        if (shop.label == null || !shop.label.isValid()) {
            shop.label = block.getWorld().spawn(center.clone().add(0, 1.6, 0), TextDisplay.class, text -> {
                mark(text);
                text.setBillboard(Display.Billboard.CENTER);
            });
        }
        shop.label.text(Component.text()
                .append(goods(shop.terms, 1)).appendNewline()
                .append(price(shop.terms, 1)).appendNewline()
                .append(Component.text(shop.ownerName + " · ", NamedTextColor.GRAY))
                .append(shop.soldOut() ? Component.text("Sold out", NamedTextColor.RED) : Component.text(shop.stock + " left", NamedTextColor.GRAY))
                .build());
    }

    private void mark(Entity e) {
        e.setPersistent(false);
        e.getPersistentDataContainer().set(decoration, PersistentDataType.BOOLEAN, true);
    }

    private boolean isDecoration(Entity e) {
        return e.getPersistentDataContainer().has(decoration);
    }

    private void removeDecoration(Shop shop) {
        for (Entity e : new Entity[]{shop.icon, shop.label}) {
            if (e != null) {
                e.remove();
            }
        }
    }

    @EventHandler
    public void onChunkLoad(ChunkLoadEvent event) {
        int x = event.getChunk().getX();
        int z = event.getChunk().getZ();
        for (Shop shop : shops.values()) {
            if (shop.pos.x() >> 4 == x && shop.pos.z() >> 4 == z && shop.pos.world().equals(event.getWorld().getKey().asString())) {
                getServer().getScheduler().runTask(this, () -> refresh(shop));
            }
        }
    }

    @EventHandler
    public void onMerge(ItemMergeEvent event) {
        event.setCancelled(event.isCancelled() || isDecoration(event.getEntity()) || isDecoration(event.getTarget()));
    }

    @EventHandler
    public void onHopperPickup(InventoryPickupItemEvent event) {
        event.setCancelled(event.isCancelled() || isDecoration(event.getItem()));
    }

    // ---------------------------------------------------------------- words

    static String plain(Component c) {
        return PlainTextComponentSerializer.plainText().serialize(c);
    }

    /** The item's name as plain English, for forms and searches: the server can't translate vanilla names. */
    static String plainName(ItemStack item) {
        Component name = item.effectiveName();
        String text = name instanceof TranslatableComponent ? "" : plain(name).strip();
        return text.isEmpty() ? words(item.getType().getKey().getKey()) : text;
    }

    static String words(String key) {
        return Arrays.stream(key.split("_")).filter(w -> !w.isEmpty())
                .map(w -> w.substring(0, 1).toUpperCase(Locale.ROOT) + w.substring(1)).collect(Collectors.joining(" "));
    }

    private static Component goods(Terms t, int times) {
        return Component.text((long) t.amount() * times + " × ", NamedTextColor.WHITE)
                .append(t.item().effectiveName().hoverEvent(t.item().asHoverEvent()));
    }

    private static Component price(Terms t, int times) {
        return Component.text((long) t.price() * times + " × ", NamedTextColor.AQUA).append(ItemStack.of(t.currency()).effectiveName());
    }

    private static Component deal(Terms t, int times) {
        return Component.text().append(goods(t, times)).append(Component.text(" for ", NamedTextColor.GRAY)).append(price(t, times)).build();
    }

    static String plainDeal(Terms t) {
        return t.amount() + " × " + plainName(t.item()) + " for " + t.price() + " × " + plainName(ItemStack.of(t.currency()));
    }

    static void good(Player p, String text) {
        p.sendMessage(Component.text(text, NamedTextColor.GREEN));
    }

    static void bad(Player p, String text) {
        p.sendMessage(Component.text(text, NamedTextColor.RED));
    }

    static void created(Player p) {
        good(p, "Your shop is ready. Right-click the chest to stock it and to collect your payment.");
    }

    // ---------------------------------------------------------------- the chest screen

    private static final class Screen implements InventoryHolder {
        final Shop shop;
        final Inventory inventory;
        Terms shown;

        Screen(Shop shop) {
            this.shop = shop;
            inventory = Bukkit.createInventory(this, 27, Component.text(shop.ownerName + "'s shop"));
            fill();
        }

        void fill() {
            shown = shop.terms;
            inventory.setItem(GOODS_SLOT, shown.item().asQuantity(Math.min(shown.amount(), shown.item().getMaxStackSize())));
            ItemStack button = ItemStack.of(shop.soldOut() ? Material.RED_CONCRETE : Material.LIME_CONCRETE);
            button.editMeta(meta -> {
                meta.displayName(Component.text(shop.soldOut() ? "Sold out" : "Click to buy", shop.soldOut() ? NamedTextColor.RED : NamedTextColor.GREEN)
                        .decoration(TextDecoration.ITALIC, false));
                meta.lore(Stream.of(goods(shown, 1), Component.text("for ", NamedTextColor.GRAY).append(price(shown, 1)),
                        Component.text(shop.stock + " left", NamedTextColor.GRAY)).map(c -> c.decoration(TextDecoration.ITALIC, false)).toList());
            });
            inventory.setItem(BUY_SLOT, button);
        }

        @Override
        public Inventory getInventory() {
            return inventory;
        }
    }

    @EventHandler
    public void onClick(InventoryClickEvent event) {
        if (!(event.getView().getTopInventory().getHolder(false) instanceof Screen screen)) {
            return;
        }
        event.setCancelled(true);
        if (event.getRawSlot() != BUY_SLOT || !(event.isLeftClick() || event.isRightClick()) || !(event.getWhoClicked() instanceof Player p)) {
            return;
        }
        Terms shown = screen.shown;
        String problem = buy(p, screen.shop, shown);
        if (problem == null) {
            p.sendMessage(Component.text("You bought ", NamedTextColor.GREEN).append(deal(shown, 1)));
        } else {
            bad(p, problem);
        }
        // a screen may not be closed or changed freely inside its own click event
        getServer().getScheduler().runTask(this, () -> {
            if (exists(screen.shop)) {
                screen.fill();
            } else if (p.getOpenInventory().getTopInventory() == screen.inventory) {
                p.closeInventory();
            }
        });
    }

    @EventHandler
    public void onDrag(InventoryDragEvent event) {
        if (event.getView().getTopInventory().getHolder(false) instanceof Screen) {
            event.setCancelled(true);
        }
    }

    @EventHandler
    public void onClose(InventoryCloseEvent event) { // the owner may have changed the stock
        if (isShop(event.getInventory())) {
            refresh(shops.get(Pos.of(event.getInventory().getLocation())));
            save();
        }
    }

    // ---------------------------------------------------------------- using and protecting the chest

    @EventHandler(priority = EventPriority.HIGH)
    public void onInteract(PlayerInteractEvent event) {
        Shop shop = event.getAction() == Action.RIGHT_CLICK_BLOCK ? at(event.getClickedBlock()) : null;
        if (shop == null || event.useInteractedBlock() == Event.Result.DENY) {
            return;
        }
        Player p = event.getPlayer();
        if (p.isSneaking() && !(p.getInventory().getItemInMainHand().isEmpty() && p.getInventory().getItemInOffHand().isEmpty())) {
            return; // places a block against the chest instead of opening it
        }
        boolean owner = shop.owner.equals(p.getUniqueId());
        boolean bedrock = forms != null && forms.isBedrock(p);
        if (owner && !bedrock) {
            return;
        }
        event.setCancelled(true);
        if (event.getHand() != EquipmentSlot.HAND || p.getGameMode() == GameMode.SPECTATOR) {
            return;
        }
        refresh(shop);
        if (!exists(shop)) {
            return;
        }
        if (bedrock) {
            forms.shop(p, shop);
        } else {
            p.openInventory(new Screen(shop).inventory);
        }
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onBreak(BlockBreakEvent event) {
        Shop shop = at(event.getBlock());
        if (shop != null && !mayRemove(event.getPlayer(), shop)) {
            event.setCancelled(true);
            bad(event.getPlayer(), "This shop belongs to " + shop.ownerName + ".");
        }
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onBroken(BlockBreakEvent event) {
        Shop shop = at(event.getBlock());
        if (shop != null) {
            remove(shop);
            good(event.getPlayer(), "The shop is closed.");
        }
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onPlace(BlockPlaceEvent event) {
        Block block = event.getBlockPlaced();
        if (block.getBlockData() instanceof org.bukkit.block.data.type.Chest chest && chest.getType() != org.bukkit.block.data.type.Chest.Type.SINGLE) {
            Vector ahead = chest.getFacing().getDirection();
            int side = chest.getType() == org.bukkit.block.data.type.Chest.Type.LEFT ? 1 : -1; // clockwise of the way it faces
            if (at(block.getRelative(-ahead.getBlockZ() * side, 0, ahead.getBlockX() * side)) != null) {
                event.setCancelled(true);
                bad(event.getPlayer(), "A chest can't join a shop. Sneak while you place it to keep them apart.");
                return;
            }
        }
        Shop below = at(block.getRelative(BlockFace.DOWN)); // a block on top keeps a chest shut
        if (below != null && !below.owner.equals(event.getPlayer().getUniqueId())) {
            event.setCancelled(true);
            bad(event.getPlayer(), "You can't build on top of " + below.ownerName + "'s shop.");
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

    @EventHandler
    public void onMobChange(EntityChangeBlockEvent event) { // a wither breaks blocks it touches
        if (at(event.getBlock()) != null) {
            event.setCancelled(true);
        }
    }

    @EventHandler
    public void onHopper(InventoryMoveItemEvent event) {
        if (isShop(event.getSource()) || isShop(event.getDestination())) {
            event.setCancelled(true);
        }
    }

    @EventHandler
    public void onGolem(ItemTransportingEntityValidateTargetEvent event) {
        if (at(event.getBlock()) != null) {
            event.setAllowed(false);
        }
    }

    private boolean isShop(Inventory inventory) {
        if (shops.isEmpty() || inventory.getType() != InventoryType.CHEST) { // hoppers ask this a lot
            return false;
        }
        Location at = inventory.getLocation();
        return at != null && at.getWorld() != null && shops.containsKey(Pos.of(at));
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent event) {
        Player p = event.getPlayer();
        tellOfGuide(p);
        List<Shop> own = shops.values().stream().filter(s -> s.owner.equals(p.getUniqueId())).toList();
        if (own.isEmpty()) {
            return;
        }
        for (Shop shop : own) {
            if (!shop.ownerName.equals(p.getName())) {
                shop.ownerName = p.getName();
                refresh(shop);
            }
        }
        getServer().getScheduler().runTaskLater(this, () -> { // after the other messages of joining
            if (!p.isOnline() || own.stream().allMatch(s -> s.unseen == 0)) {
                return;
            }
            p.sendMessage(Component.text("While you were away, you sold:", NamedTextColor.GREEN));
            for (Shop shop : own) {
                if (shop.unseen > 0) {
                    p.sendMessage(Component.text(" ").append(deal(shop.terms, shop.unseen))
                            .append(Component.text(" at " + shop.pos.text(), NamedTextColor.GRAY)));
                    shop.unseen = 0;
                }
            }
            save();
        }, 40);
    }

    /** Once per player, ever. */
    private void tellOfGuide(Player p) {
        if (p.getPersistentDataContainer().has(toldOfGuide)) {
            return;
        }
        getServer().getScheduler().runTaskLater(this, () -> { // after the other messages of joining
            if (p.isOnline()) {
                p.sendMessage(Component.text("New: player shops! Type /shop help to see how they work.", NamedTextColor.GREEN)
                        .clickEvent(ClickEvent.runCommand("/shop help")));
                p.getPersistentDataContainer().set(toldOfGuide, PersistentDataType.BOOLEAN, true);
            }
        }, 60);
    }

    // ---------------------------------------------------------------- the command

    private final class ShopCommand implements BasicCommand {
        @Override
        public void execute(CommandSourceStack source, String[] args) {
            if (!(source.getSender() instanceof Player p)) {
                source.getSender().sendMessage("Only players can use this.");
                return;
            }
            String what = args.length == 0 ? "" : args[0].toLowerCase(Locale.ROOT);
            Block looked = p.getTargetBlockExact(REACH);
            if (what.equals("create") && (args.length == 3 || args.length == 4)) {
                ItemStack held = p.getInventory().getItemInMainHand().clone();
                // next tick: a command run inside another one (see onShip) only starts once the outer one is over
                getServer().getScheduler().runTask(ShopPlugin.this, () -> {
                    String problem = create(p, looked, held, args[1], args[2], args.length == 4 ? args[3] : "emerald");
                    if (problem == null) {
                        created(p);
                    } else {
                        bad(p, problem);
                    }
                });
            } else if (what.equals("remove")) {
                Shop shop = at(looked);
                if (shop == null) {
                    bad(p, "Look at a shop, then try again.");
                } else if (!mayRemove(p, shop)) {
                    bad(p, "This shop belongs to " + shop.ownerName + ".");
                } else {
                    remove(shop);
                    good(p, "The shop is closed. What was in the chest is still there.");
                }
            } else if (what.equals("list")) {
                list(p, String.join(" ", Arrays.copyOfRange(args, 1, args.length)));
            } else if (args.length == 0 || what.equals("help")) {
                Integer page = args.length > 1 ? number(args[1]) : null;
                if (forms == null || !forms.isBedrock(p)) {
                    Guide.show(p, page == null ? 0 : page);
                } else if (args.length == 0) {
                    forms.menu(p, looked);
                } else {
                    forms.guide(p, page == null ? 0 : page);
                }
            } else {
                p.sendMessage(Component.text("""
                        /shop create <amount> <price> [currency] - hold what you sell and look at an empty chest
                        /shop remove - close the shop you look at
                        /shop list [item or page] - what is for sale, and where
                        /shop help - how shops work, step by step""", NamedTextColor.YELLOW));
            }
        }

        @Override
        public Collection<String> suggest(CommandSourceStack source, String[] args) {
            String typed = args.length == 0 ? "" : args[args.length - 1].toLowerCase(Locale.ROOT);
            Stream<String> options = Stream.of();
            if (args.length <= 1) {
                options = Stream.of("create", "remove", "list", "help");
            } else if (args[0].equalsIgnoreCase("create") && args.length <= 3) {
                options = args.length == 2 ? Stream.of("1", "16", "64") : Stream.of("1", "5", "10");
            } else if (args[0].equalsIgnoreCase("create") && args.length == 4) {
                options = typed.isEmpty() ? Stream.of("emerald", "diamond", "gold_ingot", "iron_ingot", "netherite_ingot")
                        : Arrays.stream(Material.values()).filter(m -> !m.isLegacy() && m.isItem() && !m.isAir()).map(m -> m.getKey().getKey());
            }
            return options.filter(o -> o.startsWith(typed)).toList();
        }
    }

    private void list(Player p, String search) {
        Integer page = number(search);
        String words = page == null ? search.toLowerCase(Locale.ROOT).replace('_', ' ').strip() : "";
        List<Shop> found = forSale().stream().filter(s -> plainDeal(s.terms).toLowerCase(Locale.ROOT).contains(words)
                || words(s.terms.item().getType().getKey().getKey()).toLowerCase(Locale.ROOT).contains(words)).toList();
        if (found.isEmpty()) {
            bad(p, words.isEmpty() ? "There are no shops yet. Make one with /shop create." : "No shop sells \"" + words + "\".");
            return;
        }
        int pages = (found.size() + PAGE - 1) / PAGE;
        int shown = Math.min(page == null ? 1 : page, pages);
        p.sendMessage(Component.text("Shops (page " + shown + " of " + pages + ")", NamedTextColor.GREEN));
        found.stream().skip((shown - 1L) * PAGE).limit(PAGE).forEach(s -> p.sendMessage(Component.text()
                .append(deal(s.terms, 1))
                .append(Component.text(" · " + s.ownerName + " · " + (s.soldOut() ? "sold out" : s.stock + " left") + " · " + s.pos.text(), NamedTextColor.GRAY))));
    }

    // ---------------------------------------------------------------- shops.yml

    private void load() {
        File file = new File(getDataFolder(), "shops.yml");
        if (!file.exists()) {
            return;
        }
        boolean broken = false;
        YamlConfiguration yaml = new YamlConfiguration();
        try {
            yaml.load(file);
        } catch (IOException | InvalidConfigurationException e) {
            getSLF4JLogger().error("shops.yml can't be read", e);
            broken = true;
        }
        for (Map<?, ?> m : yaml.getMapList("shops")) {
            try {
                Pos pos = new Pos((String) m.get("world"), (Integer) m.get("x"), (Integer) m.get("y"), (Integer) m.get("z"));
                ItemStack item = ItemStack.deserializeBytes(Base64.getDecoder().decode((String) m.get("item")));
                Material currency = Material.matchMaterial((String) m.get("currency"));
                Shop shop = new Shop(pos, UUID.fromString((String) m.get("owner")), (String) m.get("owner-name"),
                        new Terms(item, (Integer) m.get("amount"), (Integer) m.get("price"), java.util.Objects.requireNonNull(currency)));
                shop.stock = (Integer) m.get("stock");
                shop.unseen = (Integer) m.get("unseen");
                shops.put(pos, shop);
            } catch (RuntimeException e) {
                getSLF4JLogger().error("a shop in shops.yml can't be read: {}", m, e);
                broken = true;
            }
        }
        if (broken) { // the next save would lose what could not be read
            try {
                File kept = new File(getDataFolder(), "shops-broken-" + System.currentTimeMillis() + ".yml");
                Files.copy(file.toPath(), kept.toPath());
                getLogger().severe("Kept a copy of the unreadable shops.yml as " + kept.getName());
            } catch (IOException e) {
                getSLF4JLogger().error("could not copy shops.yml", e);
            }
        }
    }

    private void save() {
        YamlConfiguration yaml = new YamlConfiguration();
        yaml.set("shops", shops.values().stream().map(s -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("world", s.pos.world());
            m.put("x", s.pos.x());
            m.put("y", s.pos.y());
            m.put("z", s.pos.z());
            m.put("owner", s.owner.toString());
            m.put("owner-name", s.ownerName);
            m.put("item", Base64.getEncoder().encodeToString(s.terms.item().serializeAsBytes()));
            m.put("amount", s.terms.amount());
            m.put("price", s.terms.price());
            m.put("currency", s.terms.currency().getKey().asString());
            m.put("stock", s.stock);
            m.put("unseen", s.unseen);
            return m;
        }).toList());
        try { // written beside it first, so that a crash can't leave half a file
            File half = new File(getDataFolder(), "shops.yml.new");
            yaml.save(half);
            Files.move(half.toPath(), new File(getDataFolder(), "shops.yml").toPath(), StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException e) {
            getSLF4JLogger().error("could not save shops.yml", e);
        }
    }
}
