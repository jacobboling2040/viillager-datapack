package dev.mobnet.waystone;

import dev.mobnet.waystone.Screens.Button;
import dev.mobnet.waystone.Waystone.Pos;
import io.papermc.paper.command.brigadier.BasicCommand;
import io.papermc.paper.command.brigadier.CommandSourceStack;
import io.papermc.paper.event.server.ServerResourcesReloadedEvent;
import io.papermc.paper.plugin.lifecycle.event.types.LifecycleEvents;
import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Stream;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import net.kyori.adventure.text.serializer.plain.PlainTextComponentSerializer;
import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.World;
import org.bukkit.block.Block;
import org.bukkit.block.data.BlockData;
import org.bukkit.command.CommandSender;
import org.bukkit.configuration.InvalidConfigurationException;
import org.bukkit.configuration.file.YamlConfiguration;
import org.bukkit.entity.Display;
import org.bukkit.entity.Enemy;
import org.bukkit.entity.Entity;
import org.bukkit.entity.Player;
import org.bukkit.entity.Projectile;
import org.bukkit.entity.TextDisplay;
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
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.entity.EntityExplodeEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.event.player.PlayerTeleportEvent.TeleportCause;
import org.bukkit.event.world.ChunkLoadEvent;
import org.bukkit.inventory.EquipmentSlot;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.ShapedRecipe;
import org.bukkit.inventory.meta.BlockDataMeta;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.scheduler.BukkitTask;

/** Craftable travel points. */
public final class WaystonePlugin extends JavaPlugin implements Listener {
    private static final String ADMIN = "waystones.admin";
    private static final int LONGEST_NAME = 24;
    private static final int REACH = 6;
    private static final int PAGE = 20;

    /** A mushroom stem with pores on every side: nothing in the game makes one on purpose, so the resource pack
     * (tools/draw_waystone.py) and Geyser (tools/build_bedrock.py) can give it the waystone's look. */
    private final BlockData look = Material.MUSHROOM_STEM.createBlockData("[down=false,east=false,north=false,south=false,up=false,west=false]");
    private final NamespacedKey key = new NamespacedKey(this, "waystone"); // of the recipe, and the mark on the item

    private final Map<Pos, Waystone> stones = new LinkedHashMap<>();
    private int nextId = 1;
    private final Map<UUID, BukkitTask> journeys = new HashMap<>();
    private final Map<UUID, Integer> lastFight = new HashMap<>(); // server tick
    private final Map<UUID, Long> lastClick = new HashMap<>();
    private final Screens java = new JavaDialogs();
    private BedrockForms bedrock; // null without Floodgate

    @Override
    public void onEnable() {
        saveDefaultConfig();
        load();
        if (getServer().getPluginManager().isPluginEnabled("floodgate")) {
            bedrock = new BedrockForms(this);
        }
        getServer().getPluginManager().registerEvents(this, this);
        getLifecycleManager().registerEventHandler(LifecycleEvents.COMMANDS, event ->
                event.registrar().register("waystone", "Travel to a waystone", List.of("waystones"), new WaystoneCommand()));
        addRecipe();
        List.copyOf(stones.values()).forEach(this::refresh);
    }

    @Override
    public void onDisable() {
        stones.values().forEach(WaystonePlugin::removeLabel);
    }

    // ---------------------------------------------------------------- the item

    private ItemStack item(String name) {
        ItemStack item = ItemStack.of(Material.MUSHROOM_STEM);
        item.editMeta(meta -> {
            meta.itemName(Component.text("Waystone"));
            meta.setItemModel(new NamespacedKey("mobnet", "waystone"));
            meta.lore(List.of(Component.text("Put it down to be able to travel there", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false)));
            meta.getPersistentDataContainer().set(key, PersistentDataType.BOOLEAN, true);
            ((BlockDataMeta) meta).setBlockData(look);
            if (name != null) {
                meta.customName(Component.text(name));
            }
        });
        return item;
    }

    private boolean isItem(ItemStack item) {
        return item.getType() == Material.MUSHROOM_STEM && item.getPersistentDataContainer().has(key);
    }

    private void addRecipe() {
        if (getServer().getRecipe(key) == null) {
            ShapedRecipe recipe = new ShapedRecipe(key, item(null));
            recipe.shape(" A ", "SPS", "SSS");
            recipe.setIngredient('A', Material.AMETHYST_SHARD);
            recipe.setIngredient('P', Material.ENDER_PEARL);
            recipe.setIngredient('S', Material.STONE_BRICKS);
            getServer().addRecipe(recipe);
        }
    }

    @EventHandler
    public void onReload(ServerResourcesReloadedEvent event) {
        addRecipe();
    }

    // ---------------------------------------------------------------- the waystones

    /** The waystone at a block, if it is still standing. */
    private Waystone at(Block block) {
        Waystone stone = block == null || stones.isEmpty() ? null : stones.get(Pos.of(block));
        if (stone != null && !block.getBlockData().equals(look)) { // a command or a world edit took it
            getLogger().warning("The waystone " + stone.name + " at " + stone.pos + " is not there any more, so it was removed.");
            remove(stone);
            return null;
        }
        return stone;
    }

    private Waystone byId(int id) {
        return stones.values().stream().filter(s -> s.id == id).findFirst().orElse(null);
    }

    private Waystone byName(String name) {
        return stones.values().stream().filter(s -> s.name.equalsIgnoreCase(name)).findFirst().orElse(null);
    }

    private static boolean mayUse(Player p, Waystone stone) {
        return !stone.hidden || stone.owner.equals(p.getUniqueId());
    }

    private static boolean mayChange(Player p, Waystone stone) {
        return stone.owner.equals(p.getUniqueId()) || p.hasPermission(ADMIN);
    }

    private void remove(Waystone stone) {
        stones.remove(stone.pos, stone);
        removeLabel(stone);
        save();
    }

    private static String cleanName(String typed) {
        String name = typed.replaceAll("[\\p{Cntrl}§]+", " ").replaceAll("\\s+", " ").strip();
        while (name.startsWith("#")) { // that is how commands name a waystone's number
            name = name.substring(1).strip();
        }
        return name.length() > LONGEST_NAME ? name.substring(0, LONGEST_NAME).strip() : name;
    }

    /** The name, with a number after it if another waystone has it. */
    private String freeName(String wanted) {
        String name = wanted;
        for (int n = 2; byName(name) != null; n++) {
            String end = " " + n;
            name = wanted.substring(0, Math.min(wanted.length(), LONGEST_NAME - end.length())).strip() + end;
        }
        return name;
    }

    // ---------------------------------------------------------------- the name above it

    /** Brings the floating name up to date. Does nothing while the chunk is not loaded. */
    private void refresh(Waystone stone) {
        Block block = stone.pos.block();
        if (block == null || at(block) != stone) {
            return;
        }
        if (stone.label == null || !stone.label.isValid()) {
            stone.label = block.getWorld().spawn(block.getLocation().add(.5, 2.05, .5), TextDisplay.class, text -> {
                text.setPersistent(false);
                text.setBillboard(Display.Billboard.CENTER);
            });
        }
        stone.label.text(Component.text(stone.name, stone.hidden ? NamedTextColor.GRAY : NamedTextColor.AQUA));
    }

    private static void removeLabel(Waystone stone) {
        if (stone.label != null) {
            stone.label.remove();
        }
    }

    @EventHandler
    public void onChunkLoad(ChunkLoadEvent event) {
        int x = event.getChunk().getX();
        int z = event.getChunk().getZ();
        for (Waystone stone : stones.values()) {
            if (stone.pos.x() >> 4 == x && stone.pos.z() >> 4 == z && stone.pos.world().equals(event.getWorld().getKey().asString())) {
                getServer().getScheduler().runTask(this, () -> refresh(stone));
            }
        }
    }

    // ---------------------------------------------------------------- placing and breaking

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onPlace(BlockPlaceEvent event) {
        Player p = event.getPlayer();
        int most = getConfig().getInt("max-per-player", 10);
        if (isItem(event.getItemInHand()) && !p.hasPermission(ADMIN) && List.copyOf(stones.values()).stream()
                .filter(s -> s.owner.equals(p.getUniqueId()) && (s.pos.block() == null || at(s.pos.block()) == s)).count() >= most) {
            event.setCancelled(true);
            bad(p, "You already have " + most + " waystones. Break one first.");
        }
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onPlaced(BlockPlaceEvent event) {
        ItemStack item = event.getItemInHand();
        if (!event.canBuild() || !isItem(item)) {
            return;
        }
        Player p = event.getPlayer();
        Block block = event.getBlockPlaced();
        Component custom = item.getItemMeta().customName();
        String wanted = custom == null ? "" : cleanName(PlainTextComponentSerializer.plainText().serialize(custom));
        String name = freeName(wanted.isEmpty() ? cleanName(p.getName() + "'s waystone") : wanted);
        Pos pos = Pos.of(block);
        Waystone old = stones.get(pos); // of a waystone that a command replaced
        if (old != null) {
            remove(old);
        }
        Waystone stone = new Waystone(nextId++, pos, p.getUniqueId(), p.getName(), name);
        stones.put(pos, stone);
        save();
        getServer().getScheduler().runTask(this, () -> {
            refresh(stone);
            if (stones.get(pos) != stone || !p.isOnline()) {
                return;
            }
            good(p, name + " is ready, and everyone can travel here. Right-click it to rename it or make it private.");
            if (Arrival.beside(block) == null) {
                bad(p, "There is no safe place to stand beside it yet, so nobody can arrive.");
            }
            if (wanted.isEmpty()) {
                askName(p, stone);
            }
        });
    }

    @EventHandler(priority = EventPriority.HIGH, ignoreCancelled = true)
    public void onBreak(BlockBreakEvent event) {
        Waystone stone = at(event.getBlock());
        if (stone != null && !mayChange(event.getPlayer(), stone)) {
            event.setCancelled(true);
            bad(event.getPlayer(), "This waystone belongs to " + stone.ownerName + ".");
        }
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onBroken(BlockBreakEvent event) {
        Waystone stone = at(event.getBlock());
        if (stone == null) {
            return;
        }
        remove(stone);
        event.setDropItems(false);
        if (event.getPlayer().getGameMode() != GameMode.CREATIVE) {
            event.getBlock().getWorld().dropItemNaturally(event.getBlock().getLocation(), item(stone.name)); // it keeps its name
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

    // ---------------------------------------------------------------- the screens

    private Screens screens(Player p) {
        return bedrock != null && bedrock.isBedrock(p) ? bedrock : java;
    }

    @EventHandler(priority = EventPriority.HIGH)
    public void onInteract(PlayerInteractEvent event) {
        Waystone stone = event.getAction() == Action.RIGHT_CLICK_BLOCK ? at(event.getClickedBlock()) : null;
        if (stone == null || event.useInteractedBlock() == Event.Result.DENY) {
            return;
        }
        Player p = event.getPlayer();
        if (p.isSneaking() && !(p.getInventory().getItemInMainHand().isEmpty() && p.getInventory().getItemInOffHand().isEmpty())) {
            return; // places a block against it instead
        }
        event.setCancelled(true);
        long now = System.currentTimeMillis();
        Long last = event.getHand() == EquipmentSlot.HAND ? lastClick.put(p.getUniqueId(), now) : Long.valueOf(now);
        if (last == null || now - last > 400) { // holding the button, or a finger on it, clicks over and over
            list(p, 1, stone);
        }
    }

    /** Where the player can go. `here` is the waystone they clicked, or null. */
    private void list(Player p, int page, Waystone here) {
        List<Waystone> all = stones.values().stream().filter(s -> s != here && mayUse(p, s))
                .sorted((a, b) -> String.CASE_INSENSITIVE_ORDER.compare(a.name, b.name)).toList();
        int pages = Math.max(1, (all.size() + PAGE - 1) / PAGE);
        int shown = Math.clamp(page, 1, pages);
        List<Button> buttons = new ArrayList<>();
        all.stream().skip((shown - 1L) * PAGE).limit(PAGE).forEach(s -> buttons.add(new Button(s.name + "\n" + details(p, s), "waystone go #" + s.id)));
        if (shown < pages) {
            buttons.add(new Button("More", "waystone list " + (shown + 1)));
        }
        if (here != null && mayChange(p, here)) {
            buttons.add(new Button("Rename this waystone", "waystone rename #" + here.id));
            buttons.add(here.hidden ? new Button("Make it public\neveryone can travel here", "waystone public #" + here.id)
                    : new Button("Make it private\nonly " + (here.owner.equals(p.getUniqueId()) ? "you" : here.ownerName) + " can travel here", "waystone private #" + here.id));
        }
        String text = all.isEmpty() ? here == null ? "There are no waystones yet. Craft one and put it down to be able to travel there."
                : "There are no other waystones to travel to yet." : "Where do you want to go?";
        screens(p).choose(p, here == null ? "Waystones" : here.name, text, buttons);
    }

    private static String details(Player p, Waystone s) {
        String where = s.pos.world().equals(p.getWorld().getKey().asString())
                ? Math.round(Math.hypot(s.pos.x() + .5 - p.getX(), s.pos.z() + .5 - p.getZ())) + " blocks away" : s.pos.dimension();
        return (s.hidden ? "private" : "by " + s.ownerName) + ", " + where;
    }

    private void askName(Player p, Waystone stone) {
        screens(p).ask(p, "Name this waystone", "This is the name everyone sees in the list.", stone.name, LONGEST_NAME, "waystone rename #" + stone.id);
    }

    // ---------------------------------------------------------------- travelling

    /** Why the player can't travel now, or null. */
    private String whyNot(Player p) {
        if (p.isDead() || p.getGameMode() == GameMode.SPECTATOR) { // a player caught in a Mob Net is a spectator
            return "You can't travel like this.";
        }
        if (p.isInsideVehicle()) {
            return "Get off what you are riding first.";
        }
        Integer fight = lastFight.get(p.getUniqueId());
        int left = fight == null ? 0 : fight + 20 * getConfig().getInt("combat-seconds", 10) - Bukkit.getCurrentTick();
        return left > 0 ? "You were just in a fight. Wait " + (left + 19) / 20 + " more seconds." : null;
    }

    private void travel(Player p, Waystone stone) {
        String problem = whyNot(p);
        if (problem != null) {
            bad(p, problem);
            return;
        }
        endJourney(p);
        Location from = p.getLocation();
        int ends = Bukkit.getCurrentTick() + 20 * getConfig().getInt("stand-still-seconds", 3);
        good(p, "Travelling to " + stone.name + ". Stand still.");
        p.playSound(p, Sound.BLOCK_PORTAL_TRIGGER, .3f, 1.6f);
        journeys.put(p.getUniqueId(), getServer().getScheduler().runTaskTimer(this, () -> {
            if (stopped(p, from)) {
                endJourney(p);
            } else if (Bukkit.getCurrentTick() >= ends) {
                endJourney(p);
                depart(p, stone, from);
            } else {
                p.getWorld().spawnParticle(Particle.PORTAL, p.getLocation().add(0, 1, 0), 12, .3, .5, .3, .4);
            }
        }, 1, 5));
    }

    private void endJourney(Player p) {
        BukkitTask task = journeys.remove(p.getUniqueId());
        if (task != null) {
            task.cancel();
        }
    }

    /** Whether the player moved or can't travel any more, which they are then told. */
    private boolean stopped(Player p, Location from) {
        String problem = !p.getWorld().equals(from.getWorld()) || p.getLocation().distanceSquared(from) > .25
                ? "You moved, so you stay here." : whyNot(p);
        if (problem != null) {
            bad(p, problem);
        }
        return problem != null;
    }

    private void depart(Player p, Waystone stone, Location from) {
        World world = stone.pos.bukkitWorld();
        if (world == null) {
            bad(p, "The world of " + stone.name + " is not loaded.");
            return;
        }
        int x = stone.pos.x();
        int z = stone.pos.z();
        world.getChunksAtAsync((x - 1) >> 4, (z - 1) >> 4, (x + 1) >> 4, (z + 1) >> 4, true, () -> {
            if (!p.isOnline() || stopped(p, from)) {
                return;
            }
            Block block = world.getBlockAt(x, stone.pos.y(), z);
            if (at(block) != stone || !mayUse(p, stone)) {
                bad(p, stone.name + " is gone.");
                return;
            }
            Location to = Arrival.beside(block);
            if (to == null) {
                bad(p, "There is no safe place to stand beside " + stone.name + ".");
                return;
            }
            p.teleportAsync(to, TeleportCause.COMMAND).thenAccept(arrived -> {
                if (arrived) {
                    p.setFallDistance(0);
                    from.getWorld().playSound(from, Sound.ENTITY_ENDERMAN_TELEPORT, .7f, 1.1f);
                    world.playSound(to, Sound.ENTITY_ENDERMAN_TELEPORT, .7f, 1.1f);
                    world.spawnParticle(Particle.REVERSE_PORTAL, to.clone().add(0, 1, 0), 30, .3, .6, .3, .05);
                    good(p, "Welcome to " + stone.name + ".");
                } else {
                    bad(p, "Something stopped you from travelling.");
                }
            });
        });
    }

    @EventHandler(priority = EventPriority.MONITOR, ignoreCancelled = true)
    public void onDamage(EntityDamageEvent event) {
        Player victim = event.getEntity() instanceof Player p ? p : null;
        if (event instanceof EntityDamageByEntityEvent hit) {
            Entity attacker = hit.getDamager() instanceof Projectile shot && shot.getShooter() instanceof Entity shooter ? shooter : hit.getDamager();
            if (attacker != victim) {
                if (victim != null) {
                    lastFight.put(victim.getUniqueId(), Bukkit.getCurrentTick());
                }
                if (attacker instanceof Player p && (victim != null || event.getEntity() instanceof Enemy)) {
                    lastFight.put(p.getUniqueId(), Bukkit.getCurrentTick());
                }
            }
        }
        if (victim != null && journeys.containsKey(victim.getUniqueId())) {
            endJourney(victim);
            bad(victim, "You were hurt, so you stay here.");
        }
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent event) {
        endJourney(event.getPlayer());
        lastClick.remove(event.getPlayer().getUniqueId());
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent event) {
        Player p = event.getPlayer();
        p.discoverRecipe(key);
        boolean renamed = false;
        for (Waystone stone : stones.values()) {
            if (stone.owner.equals(p.getUniqueId()) && !stone.ownerName.equals(p.getName())) {
                stone.ownerName = p.getName();
                renamed = true;
            }
        }
        if (renamed) {
            save();
        }
    }

    // ---------------------------------------------------------------- the command

    private static void good(CommandSender to, String text) {
        to.sendMessage(Component.text(text, NamedTextColor.GREEN));
    }

    private static void bad(CommandSender to, String text) {
        to.sendMessage(Component.text(text, NamedTextColor.RED));
    }

    private final class WaystoneCommand implements BasicCommand {
        @Override
        public void execute(CommandSourceStack source, String[] args) {
            CommandSender sender = source.getSender();
            String what = args.length == 0 ? "list" : args[0].toLowerCase(Locale.ROOT);
            if (what.equals("give") && sender.hasPermission(ADMIN)) {
                Player to = args.length > 1 ? getServer().getPlayerExact(args[1]) : sender instanceof Player self ? self : null;
                if (to == null) {
                    bad(sender, "Give it to who? /waystone give <player>");
                } else {
                    to.getInventory().addItem(item(null)).values().forEach(rest -> to.getWorld().dropItem(to.getLocation(), rest));
                    good(sender, "Gave a waystone to " + to.getName() + ".");
                }
                return;
            }
            if (!(sender instanceof Player p)) {
                sender.sendMessage("Only players can use this.");
                return;
            }
            boolean numbered = args.length > 1 && args[1].matches("#\\d{1,9}");
            Waystone given = numbered ? byId(Integer.parseInt(args[1].substring(1))) : null;
            String rest = String.join(" ", Arrays.copyOfRange(args, Math.min(args.length, numbered ? 2 : 1), args.length));
            switch (what) {
                case "list" -> list(p, rest.matches("\\d{1,4}") ? Integer.parseInt(rest) : 1, null);
                case "go" -> {
                    Waystone stone = numbered ? given : byName(rest.strip());
                    if (stone == null || !mayUse(p, stone)) {
                        bad(p, numbered ? "That waystone is gone." : "There is no waystone called \"" + rest + "\".");
                    } else {
                        travel(p, stone);
                    }
                }
                case "rename", "private", "public" -> {
                    Waystone stone = numbered ? given : at(p.getTargetBlockExact(REACH));
                    if (stone == null) {
                        bad(p, numbered ? "That waystone is gone." : "Look at a waystone, then try again.");
                    } else if (!mayChange(p, stone)) {
                        bad(p, "This waystone belongs to " + stone.ownerName + ".");
                    } else if (what.equals("rename")) {
                        rename(p, stone, rest);
                    } else {
                        stone.hidden = what.equals("private");
                        refresh(stone);
                        save();
                        good(p, stone.hidden ? "Only " + (stone.owner.equals(p.getUniqueId()) ? "you" : stone.ownerName) + " can travel to " + stone.name + " now."
                                : "Everyone can travel to " + stone.name + " now.");
                    }
                }
                default -> p.sendMessage(Component.text("""
                        /waystone - choose where to travel
                        /waystone go <name>
                        /waystone rename <new name>, private or public - the waystone you look at""", NamedTextColor.YELLOW));
            }
        }

        @Override
        public Collection<String> suggest(CommandSourceStack source, String[] args) {
            Stream<String> options = Stream.of();
            if (args.length <= 1) {
                options = Stream.of("list", "go", "rename", "private", "public");
                if (source.getSender().hasPermission(ADMIN)) {
                    options = Stream.concat(options, Stream.of("give"));
                }
            } else if (args.length == 2 && args[0].equalsIgnoreCase("go") && source.getSender() instanceof Player p) {
                options = stones.values().stream().filter(s -> mayUse(p, s)).map(s -> s.name);
            } else if (args.length == 2 && args[0].equalsIgnoreCase("give") && source.getSender().hasPermission(ADMIN)) {
                options = getServer().getOnlinePlayers().stream().map(Player::getName);
            }
            String typed = args.length == 0 ? "" : args[args.length - 1].toLowerCase(Locale.ROOT);
            return options.filter(o -> o.toLowerCase(Locale.ROOT).startsWith(typed)).toList();
        }
    }

    private void rename(Player p, Waystone stone, String typed) {
        String name = cleanName(typed);
        Waystone other = byName(name);
        if (name.isEmpty()) {
            askName(p, stone);
        } else if (other != null && other != stone) {
            bad(p, "Another waystone is already called " + other.name + ".");
        } else {
            stone.name = name;
            refresh(stone);
            save();
            good(p, "This waystone is now called " + name + ".");
        }
    }

    // ---------------------------------------------------------------- waystones.yml

    private void load() {
        File file = new File(getDataFolder(), "waystones.yml");
        if (!file.exists()) {
            return;
        }
        boolean broken = false;
        YamlConfiguration yaml = new YamlConfiguration();
        try {
            yaml.load(file);
        } catch (IOException | InvalidConfigurationException e) {
            getSLF4JLogger().error("waystones.yml can't be read", e);
            broken = true;
        }
        nextId = yaml.getInt("next-id", 1);
        for (Map<?, ?> m : yaml.getMapList("waystones")) {
            try {
                Pos pos = new Pos((String) m.get("world"), (Integer) m.get("x"), (Integer) m.get("y"), (Integer) m.get("z"));
                Waystone stone = new Waystone((Integer) m.get("id"), pos, UUID.fromString((String) m.get("owner")),
                        (String) m.get("owner-name"), (String) m.get("name"));
                stone.hidden = (Boolean) m.get("private");
                stones.put(pos, stone);
                nextId = Math.max(nextId, stone.id + 1);
            } catch (RuntimeException e) {
                getSLF4JLogger().error("a waystone in waystones.yml can't be read: {}", m, e);
                broken = true;
            }
        }
        if (broken) { // the next save would lose what could not be read
            try {
                File kept = new File(getDataFolder(), "waystones-broken-" + System.currentTimeMillis() + ".yml");
                Files.copy(file.toPath(), kept.toPath());
                getLogger().severe("Kept a copy of the unreadable waystones.yml as " + kept.getName());
            } catch (IOException e) {
                getSLF4JLogger().error("could not copy waystones.yml", e);
            }
        }
    }

    private void save() {
        YamlConfiguration yaml = new YamlConfiguration();
        yaml.set("next-id", nextId);
        yaml.set("waystones", stones.values().stream().map(s -> {
            Map<String, Object> m = new LinkedHashMap<>();
            m.put("id", s.id);
            m.put("name", s.name);
            m.put("owner", s.owner.toString());
            m.put("owner-name", s.ownerName);
            m.put("private", s.hidden);
            m.put("world", s.pos.world());
            m.put("x", s.pos.x());
            m.put("y", s.pos.y());
            m.put("z", s.pos.z());
            return m;
        }).toList());
        try { // written beside it first, so that a crash can't leave half a file
            File half = new File(getDataFolder(), "waystones.yml.new");
            yaml.save(half);
            Files.move(half.toPath(), new File(getDataFolder(), "waystones.yml").toPath(), StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException e) {
            getSLF4JLogger().error("could not save waystones.yml", e);
        }
    }
}
