package dev.mobnet.priest;

import io.papermc.paper.command.brigadier.BasicCommand;
import io.papermc.paper.command.brigadier.CommandSourceStack;
import io.papermc.paper.command.brigadier.Commands;
import io.papermc.paper.plugin.lifecycle.event.types.LifecycleEvents;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.HashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Random;
import java.util.UUID;
import java.util.function.Consumer;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Bukkit;
import org.bukkit.GameMode;
import org.bukkit.GameRules;
import org.bukkit.Location;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.Particle;
import org.bukkit.Sound;
import org.bukkit.Tag;
import org.bukkit.World;
import org.bukkit.WorldCreator;
import org.bukkit.attribute.Attribute;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Enemy;
import org.bukkit.entity.LivingEntity;
import org.bukkit.entity.Mob;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.entity.CreatureSpawnEvent;
import org.bukkit.event.entity.EntityDamageEvent;
import org.bukkit.event.entity.EntityResurrectEvent;
import org.bukkit.event.player.PlayerPortalEvent;
import org.bukkit.event.player.PlayerRespawnEvent;
import org.bukkit.event.player.PlayerTeleportEvent;
import org.bukkit.generator.ChunkGenerator;
import org.bukkit.generator.WorldInfo;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.java.JavaPlugin;
import org.bukkit.potion.PotionEffect;
import org.bukkit.potion.PotionEffectType;
import org.bukkit.util.Vector;

/** Commands for one player, the priest. Everyone else only feels the effects. */
public final class Priest extends JavaPlugin implements Listener {
    private static final int SECOND = 20;
    private static final int MINUTE = 60 * SECOND;
    // purgatory points; each consequence also applies above its own range
    private static final int NO_GREAT_BLESSINGS = 25;
    private static final int WEAK_RESPAWN = 50;
    private static final int BANISHED = 75;
    private static final int PURGATORY = 100;
    // numbers the request left open
    private static final double BENEDICTION_RANGE = 15;
    private static final double CONSECRATE_RANGE = 32;
    private static final long CONSECRATE_MS = 5 * 60_000L;
    private static final double EXORCISE_RANGE = 10;
    private static final long LAST_RITES_MS = 10 * 60_000L;

    private final NamespacedKey pointsKey = new NamespacedKey(this, "points");
    private final NamespacedKey lastRitesKey = new NamespacedKey(this, "last_rites");
    private final Map<UUID, Long> consecrated = new HashMap<>();
    private final Map<UUID, Integer> repelling = new HashMap<>();
    private World purgatory;

    private enum Indulgence {
        MINOR("Minor Indulgence", Material.EMERALD, 5, 5),
        GREATER("Greater Indulgence", Material.DIAMOND, 2, 15),
        PLENARY("Plenary Indulgence", Material.DIAMOND, 10, 50),
        PAPAL("Papal Pardon", Material.NETHERITE_INGOT, 2, Integer.MAX_VALUE);

        final String title;
        final Material price;
        final int amount;
        final int reduction;

        Indulgence(String title, Material price, int amount, int reduction) {
            this.title = title;
            this.price = price;
            this.amount = amount;
            this.reduction = reduction;
        }
    }

    @Override
    public void onEnable() {
        saveDefaultConfig();
        makePurgatory();
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getScheduler().runTaskTimer(this, this::everyHalfSecond, 10, 10);
        getLifecycleManager().registerEventHandler(LifecycleEvents.COMMANDS, event -> registerCommands(event.registrar()));
    }

    // ---------------------------------------------------------------- commands

    private void registerCommands(Commands commands) {
        blessing(commands, "bless", "Regeneration II for 30 seconds", false, this::bless);
        blessing(commands, "protection", "Resistance II for 3 minutes", false,
                p -> give(p, PotionEffectType.RESISTANCE, 3 * MINUTE, 2));
        blessing(commands, "absolution", "Removes negative potion effects", false, this::removeNegative);
        blessing(commands, "sanctify", "Fire Resistance and Resistance for 5 minutes", false, p -> {
            give(p, PotionEffectType.FIRE_RESISTANCE, 5 * MINUTE, 1);
            give(p, PotionEffectType.RESISTANCE, 5 * MINUTE, 1);
        });
        blessing(commands, "divinefavor", "Luck and Haste for 10 minutes", true, p -> {
            give(p, PotionEffectType.LUCK, 10 * MINUTE, 1);
            give(p, PotionEffectType.HASTE, 10 * MINUTE, 1);
        });
        blessing(commands, "holystrength", "Strength II for 2 minutes", true,
                p -> give(p, PotionEffectType.STRENGTH, 2 * MINUTE, 2));
        blessing(commands, "pilgrimage", "Speed II and Saturation", false, p -> {
            give(p, PotionEffectType.SPEED, 5 * MINUTE, 2);
            give(p, PotionEffectType.SATURATION, 10 * SECOND, 1);
        });
        blessing(commands, "anoint", "Extra absorption hearts", false,
                p -> give(p, PotionEffectType.ABSORPTION, 2 * MINUTE, 2));
        blessing(commands, "exorcise", "Removes negative effects and repels nearby undead", false, p -> {
            removeNegative(p);
            repelling.put(p.getUniqueId(), 20); // half-seconds
        });
        blessing(commands, "miracle", "Fully restores health and hunger", true, p -> {
            p.setHealth(p.getAttribute(Attribute.MAX_HEALTH).getValue());
            p.setFoodLevel(20);
            p.setSaturation(20);
        });
        blessing(commands, "lastrites", "A temporary extra life, like a Totem of Undying", true, this::lastRites);
        command(commands, "last", "/last rites <player>", (priest, args) -> {
            if (args.length != 2 || !args[0].equalsIgnoreCase("rites")) {
                usage(priest, "/last rites <player>");
            } else {
                blessOne(priest, args[1], "lastrites", true, this::lastRites);
            }
        }, args -> args.length <= 1 ? List.of("rites") : playerNames());

        command(commands, "benediction", "Blesses everyone within 15 blocks", (priest, args) -> {
            int blessed = 0;
            for (Player p : priest.getWorld().getPlayers()) {
                if (!p.isDead() && p.getLocation().distance(priest.getLocation()) <= BENEDICTION_RANGE) {
                    bless(p);
                    glow(p);
                    blessed++;
                }
            }
            say(priest, "You blessed " + blessed + (blessed == 1 ? " player." : " players."), NamedTextColor.GOLD);
        }, args -> List.of());
        command(commands, "consecrate", "Keeps hostile mobs from spawning near you for 5 minutes", (priest, args) -> {
            consecrated.put(priest.getUniqueId(), System.currentTimeMillis() + CONSECRATE_MS);
            glow(priest);
            say(priest, "No hostile mobs will spawn within 32 blocks of you for 5 minutes.", NamedTextColor.GOLD);
        }, args -> List.of());

        command(commands, "purgatory", "Shows or changes a player's purgatory points", this::purgatoryCommand,
                args -> args.length <= 1 ? playerNames() : args.length == 2 ? List.of("add", "remove", "set") : List.of());
        command(commands, "indulgence", "Sells a player an indulgence, paid from your inventory", this::indulgenceCommand,
                args -> args.length <= 1 ? playerNames() : args.length == 2 ? List.of("minor", "greater", "plenary", "papal") : List.of());
        command(commands, "church", "Marks the church grounds around you", this::churchCommand,
                args -> args.length <= 1 ? List.of("set", "clear") : List.of());
    }

    private interface Action {
        void run(Player priest, String[] args);
    }

    private void command(Commands commands, String name, String description, Action action,
                         java.util.function.Function<String[], List<String>> suggestions) {
        commands.register(name, description, new BasicCommand() {
            @Override
            public void execute(CommandSourceStack source, String[] args) {
                if (source.getSender() instanceof Player priest && isPriest(priest)) {
                    action.run(priest, args);
                }
            }

            @Override
            public Collection<String> suggest(CommandSourceStack source, String[] args) {
                String typed = args.length == 0 ? "" : args[args.length - 1].toLowerCase(Locale.ROOT);
                return suggestions.apply(args).stream().filter(s -> s.toLowerCase(Locale.ROOT).startsWith(typed)).toList();
            }

            @Override
            public boolean canUse(CommandSender sender) { // others do not even see the command
                return isPriest(sender);
            }
        });
    }

    private void blessing(Commands commands, String name, String description, boolean great, Consumer<Player> effect) {
        command(commands, name, description, (priest, args) -> {
            if (args.length != 1) {
                usage(priest, "/" + name + " <player>");
            } else {
                blessOne(priest, args[0], name, great, effect);
            }
        }, args -> args.length <= 1 ? playerNames() : List.of());
    }

    private void blessOne(Player priest, String targetName, String blessing, boolean great, Consumer<Player> effect) {
        Player target = find(priest, targetName);
        if (target == null) {
            return;
        }
        if (target.isDead()) {
            say(priest, target.getName() + " is dead. Wait until they respawn.", NamedTextColor.RED);
            return;
        }
        if (great && points(target) >= NO_GREAT_BLESSINGS) {
            say(priest, target.getName() + " has " + points(target) + " purgatory points and cannot receive this blessing.", NamedTextColor.RED);
            return;
        }
        effect.accept(target);
        glow(target);
        say(priest, "You gave " + target.getName() + " the blessing: " + blessing + ".", NamedTextColor.GOLD);
        if (target != priest) {
            say(target, priest.getName() + " gave you a blessing: " + blessing + ".", NamedTextColor.GOLD);
        }
    }

    private void purgatoryCommand(Player priest, String[] args) {
        if (args.length != 1 && args.length != 3) {
            usage(priest, "/purgatory <player> [add|remove|set <points>]");
            return;
        }
        Player target = find(priest, args[0]);
        if (target == null) {
            return;
        }
        if (args.length == 3) {
            int n;
            try {
                n = Integer.parseInt(args[2]);
            } catch (NumberFormatException e) {
                n = -1;
            }
            if (n < 0 || n > 100_000) {
                say(priest, "Points must be a whole number from 0 up.", NamedTextColor.RED);
                return;
            }
            switch (args[1].toLowerCase(Locale.ROOT)) {
                case "add" -> setPoints(target, points(target) + n);
                case "remove" -> setPoints(target, points(target) - n);
                case "set" -> setPoints(target, n);
                default -> {
                    usage(priest, "/purgatory <player> [add|remove|set <points>]");
                    return;
                }
            }
        }
        say(priest, target.getName() + " has " + points(target) + " purgatory points.", NamedTextColor.GOLD);
    }

    private void indulgenceCommand(Player priest, String[] args) {
        Indulgence kind = null;
        if (args.length == 2) {
            for (Indulgence i : Indulgence.values()) {
                if (i.name().equalsIgnoreCase(args[1])) {
                    kind = i;
                }
            }
        }
        if (kind == null) {
            usage(priest, "/indulgence <player> <minor|greater|plenary|papal>");
            return;
        }
        Player target = find(priest, args[0]);
        if (target == null) {
            return;
        }
        if (points(target) == 0) {
            say(priest, target.getName() + " has no purgatory points.", NamedTextColor.RED);
            return;
        }
        // plain items only, so a named or enchanted keepsake is never spent
        ItemStack price = new ItemStack(kind.price);
        if (!priest.getInventory().containsAtLeast(price, kind.amount)) {
            say(priest, "A " + kind.title + " costs " + kind.amount + " " + words(kind.price)
                    + ". Collect it from " + target.getName() + " and hold it in your inventory.", NamedTextColor.RED);
            return;
        }
        price.setAmount(kind.amount);
        priest.getInventory().removeItem(price);
        setPoints(target, kind.reduction == Integer.MAX_VALUE ? 0 : points(target) - kind.reduction);
        glow(target);
        say(priest, target.getName() + " received a " + kind.title + " and has " + points(target) + " purgatory points.", NamedTextColor.GOLD);
        if (target != priest) {
            say(target, "You received a " + kind.title + ". You have " + points(target) + " purgatory points.", NamedTextColor.GOLD);
        }
    }

    private void churchCommand(Player priest, String[] args) {
        if (args.length == 1 && args[0].equalsIgnoreCase("clear")) {
            getConfig().set("church", null);
            saveConfig();
            say(priest, "The church grounds are no longer marked.", NamedTextColor.GOLD);
            return;
        }
        int radius = -1;
        if (args.length == 2 && args[0].equalsIgnoreCase("set")) {
            try {
                radius = Integer.parseInt(args[1]);
            } catch (NumberFormatException ignored) {
                // falls through to the usage line
            }
        }
        if (radius < 3 || radius > 100) {
            usage(priest, "/church set <radius from 3 to 100>, or /church clear");
            return;
        }
        Location at = priest.getLocation();
        getConfig().set("church.world", at.getWorld().getName());
        getConfig().set("church.x", at.getBlockX() + .5);
        getConfig().set("church.z", at.getBlockZ() + .5);
        getConfig().set("church.radius", radius);
        saveConfig();
        say(priest, "The church grounds are now " + radius + " blocks around you.", NamedTextColor.GOLD);
    }

    // ---------------------------------------------------------------- blessings

    private void bless(Player p) {
        give(p, PotionEffectType.REGENERATION, 30 * SECOND, 2);
    }

    private void lastRites(Player p) {
        p.getPersistentDataContainer().set(lastRitesKey, PersistentDataType.LONG, System.currentTimeMillis() + LAST_RITES_MS);
        say(p, "If you die in the next 10 minutes, you will be saved once.", NamedTextColor.GOLD);
    }

    private static void give(Player p, PotionEffectType type, int ticks, int level) {
        p.addPotionEffect(new PotionEffect(type, ticks, level - 1));
    }

    private void removeNegative(Player p) {
        for (PotionEffect effect : new ArrayList<>(p.getActivePotionEffects())) {
            if (effect.getType().getEffectCategory() == PotionEffectType.Category.HARMFUL) {
                p.removePotionEffect(effect.getType());
            }
        }
    }

    // MONITOR would be too late to change the result; without a totem the event arrives cancelled
    @EventHandler(priority = EventPriority.HIGH)
    public void onAlmostDead(EntityResurrectEvent event) {
        if (!(event.getEntity() instanceof Player p) || !event.isCancelled()) {
            return; // a real totem goes first
        }
        Long until = p.getPersistentDataContainer().get(lastRitesKey, PersistentDataType.LONG);
        if (until == null) {
            return;
        }
        p.getPersistentDataContainer().remove(lastRitesKey);
        if (System.currentTimeMillis() < until) {
            event.setCancelled(false);
        }
    }

    @EventHandler(ignoreCancelled = true)
    public void onSpawn(CreatureSpawnEvent event) {
        if (!(event.getEntity() instanceof Enemy)) {
            return;
        }
        switch (event.getSpawnReason()) {
            case NATURAL, SPAWNER, TRIAL_SPAWNER, REINFORCEMENTS, PATROL, JOCKEY, MOUNT, DEFAULT -> { }
            default -> {
                return; // eggs, commands, golems and wither builds still work
            }
        }
        for (Map.Entry<UUID, Long> entry : consecrated.entrySet()) {
            Player priest = Bukkit.getPlayer(entry.getKey());
            if (priest != null && entry.getValue() > System.currentTimeMillis()
                    && priest.getWorld() == event.getLocation().getWorld()
                    && priest.getLocation().distanceSquared(event.getLocation()) <= CONSECRATE_RANGE * CONSECRATE_RANGE) {
                event.setCancelled(true);
                return;
            }
        }
    }

    // ---------------------------------------------------------------- purgatory points

    private int points(Player p) {
        return p.getPersistentDataContainer().getOrDefault(pointsKey, PersistentDataType.INTEGER, 0);
    }

    private void setPoints(Player p, int points) {
        int now = Math.clamp(points, 0, 100_000);
        p.getPersistentDataContainer().set(pointsKey, PersistentDataType.INTEGER, now);
        if (now < PURGATORY && p.getWorld().equals(purgatory)) {
            leavePurgatory(p);
        }
    }

    private void everyHalfSecond() {
        String churchWorld = getConfig().getString("church.world");
        for (Player p : Bukkit.getOnlinePlayers()) {
            if (p.getWorld().equals(purgatory)) {
                // died or logged off here, and was forgiven since
                if (points(p) < PURGATORY && !p.isDead() && !isPriest(p)) {
                    leavePurgatory(p);
                }
            } else if (churchWorld != null && points(p) >= BANISHED && p.getWorld().getName().equals(churchWorld)) {
                keepOutOfChurch(p);
            }
        }
        repelling.replaceAll((id, left) -> {
            Player p = Bukkit.getPlayer(id);
            if (p != null) {
                repelUndead(p);
            }
            return left - 1;
        });
        repelling.values().removeIf(left -> left <= 0);
    }

    private void keepOutOfChurch(Player p) {
        double x = getConfig().getDouble("church.x");
        double z = getConfig().getDouble("church.z");
        double radius = getConfig().getDouble("church.radius");
        Vector out = new Vector(p.getX() - x, 0, p.getZ() - z);
        if (out.length() > radius || p.isDead() || p.getGameMode() == GameMode.SPECTATOR) {
            return;
        }
        if (out.lengthSquared() < .01) {
            out = new Vector(1, 0, 0);
        }
        out.normalize().multiply(radius + 2);
        Location to = new Location(p.getWorld(), x + out.getX(), 0, z + out.getZ(), p.getYaw(), p.getPitch());
        to.setY(p.getWorld().getHighestBlockYAt(to) + 1);
        p.leaveVehicle();
        p.teleport(to);
        say(p, "You are banished from the church grounds.", NamedTextColor.RED);
    }

    private void repelUndead(Player p) {
        for (LivingEntity mob : p.getLocation().getNearbyLivingEntities(EXORCISE_RANGE)) {
            if (!Tag.ENTITY_TYPES_UNDEAD.isTagged(mob.getType())) {
                continue;
            }
            Vector away = mob.getLocation().toVector().subtract(p.getLocation().toVector()).setY(0);
            if (away.lengthSquared() < .01) {
                away = new Vector(1, 0, 0);
            }
            mob.setVelocity(away.normalize().multiply(.8).setY(.25));
            if (mob instanceof Mob m && p.equals(m.getTarget())) {
                m.setTarget(null);
            }
        }
    }

    // ---------------------------------------------------------------- the purgatory dimension

    private void makePurgatory() {
        purgatory = WorldCreator.ofKey(new NamespacedKey(this, "purgatory")).environment(World.Environment.NETHER)
                .generateStructures(false).generator(new PurgatoryGround()).createWorld();
        purgatory.setSpawnLocation(new Location(purgatory, .5, 65, .5));
        purgatory.getWorldBorder().setCenter(.5, .5);
        purgatory.getWorldBorder().setSize(96);
        purgatory.setGameRule(GameRules.SPAWN_MOBS, false);
        purgatory.setGameRule(GameRules.KEEP_INVENTORY, true);
        purgatory.setViewDistance(4);
        purgatory.setSimulationDistance(3);
    }

    /** Bare soul sand flats with a few basalt pillars. */
    private static final class PurgatoryGround extends ChunkGenerator {
        @Override
        public void generateNoise(WorldInfo world, Random random, int chunkX, int chunkZ, ChunkData chunk) {
            chunk.setRegion(0, 58, 0, 16, 59, 16, Material.BEDROCK);
            chunk.setRegion(0, 59, 0, 16, 64, 16, Material.SOUL_SOIL);
            chunk.setRegion(0, 64, 0, 16, 65, 16, Material.SOUL_SAND);
            if (chunkX != 0 || chunkZ != 0) {
                int x = 3 + random.nextInt(10);
                int z = 3 + random.nextInt(10);
                int height = 3 + random.nextInt(8);
                chunk.setRegion(x, 65, z, x + 2, 65 + height, z + 2, Material.POLISHED_BASALT);
                chunk.setBlock(x, 65 + height, z, Material.SOUL_LANTERN);
            }
        }

        @Override
        public Location getFixedSpawnLocation(World world, Random random) {
            return new Location(world, .5, 65, .5);
        }
    }

    @EventHandler(priority = EventPriority.HIGHEST)
    public void onRespawn(PlayerRespawnEvent event) {
        if (event.getRespawnReason() != PlayerRespawnEvent.RespawnReason.DEATH) {
            return; // walking home through the End portal
        }
        Player p = event.getPlayer();
        if (points(p) >= PURGATORY) {
            event.setRespawnLocation(purgatory.getSpawnLocation());
            getServer().getScheduler().runTask(this, () ->
                    say(p, "You have " + points(p) + " purgatory points. You stay in purgatory until the priest forgives you.", NamedTextColor.RED));
        }
        if (points(p) >= WEAK_RESPAWN) {
            getServer().getScheduler().runTask(this, () -> give(p, PotionEffectType.WEAKNESS, 2 * MINUTE, 1));
        }
    }

    private void leavePurgatory(Player p) {
        Location home = p.getRespawnLocation();
        p.teleport(home != null && !home.getWorld().equals(purgatory) ? home : Bukkit.getWorlds().getFirst().getSpawnLocation());
        say(p, "You have been released from purgatory.", NamedTextColor.GOLD);
    }

    /** No /home, ender pearl or friend gets a player out early. */
    @EventHandler(priority = EventPriority.HIGHEST, ignoreCancelled = true)
    public void onTeleport(PlayerTeleportEvent event) {
        if (event.getFrom().getWorld().equals(purgatory) && !event.getTo().getWorld().equals(purgatory)
                && points(event.getPlayer()) >= PURGATORY) {
            event.setCancelled(true);
        }
    }

    @EventHandler(ignoreCancelled = true)
    public void onPortal(PlayerPortalEvent event) {
        if (event.getFrom().getWorld().equals(purgatory)) {
            event.setCancelled(true);
        }
    }

    /** Nobody can die in purgatory, so nothing is lost there. */
    @EventHandler(ignoreCancelled = true)
    public void onDamage(EntityDamageEvent event) {
        if (event.getEntity() instanceof Player p && p.getWorld().equals(purgatory)
                && event.getCause() != EntityDamageEvent.DamageCause.KILL) {
            event.setCancelled(true);
        }
    }

    // ---------------------------------------------------------------- helpers

    private boolean isPriest(CommandSender sender) {
        return sender instanceof Player && getConfig().getStringList("priest").stream().anyMatch(sender.getName()::equalsIgnoreCase);
    }

    private static List<String> playerNames() {
        return Bukkit.getOnlinePlayers().stream().map(Player::getName).toList();
    }

    private static Player find(Player priest, String name) {
        Player target = Bukkit.getPlayerExact(name);
        if (target == null) {
            say(priest, "No player named " + name + " is online.", NamedTextColor.RED);
        }
        return target;
    }

    private static void usage(Player priest, String usage) {
        say(priest, "Use: " + usage, NamedTextColor.RED);
    }

    private static void say(Player p, String text, NamedTextColor colour) {
        p.sendMessage(Component.text(text, colour));
    }

    private static String words(Material material) {
        return String.join(" ", Arrays.asList(material.name().toLowerCase(Locale.ROOT).split("_"))) + "s";
    }

    private static void glow(Player p) {
        p.getWorld().spawnParticle(Particle.END_ROD, p.getLocation().add(0, 1, 0), 20, .4, .7, .4, .03);
        p.getWorld().playSound(p.getLocation(), Sound.BLOCK_BEACON_ACTIVATE, .6f, 1.6f);
    }
}
