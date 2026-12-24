package dev.mobnet.feedback;

import com.google.gson.Gson;
import com.google.gson.GsonBuilder;
import com.google.gson.JsonParseException;
import dev.mobnet.feedback.Screens.Button;
import io.papermc.paper.command.brigadier.BasicCommand;
import io.papermc.paper.command.brigadier.CommandSourceStack;
import io.papermc.paper.datacomponent.DataComponentTypes;
import io.papermc.paper.plugin.lifecycle.event.types.LifecycleEvents;
import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.Collection;
import java.util.List;
import java.util.Locale;
import java.util.stream.Collectors;
import java.util.stream.Stream;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.Location;
import org.bukkit.NamespacedKey;
import org.bukkit.World;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerJoinEvent;
import org.bukkit.event.player.PlayerTeleportEvent.TeleportCause;
import org.bukkit.inventory.ItemStack;
import org.bukkit.plugin.Plugin;
import org.bukkit.plugin.java.JavaPlugin;

/** /report for players and /reports for operators. {@link GitHub} turns the reports into issues. */
public final class FeedbackPlugin extends JavaPlugin implements Listener {
    static final int LONGEST = 1000;
    private static final int SHORTEST = 10;
    private static final String REPORT = "feedback.report";
    private static final String ADMIN = "feedback.admin";
    private static final int PAGE = 20;
    private static final long DAY = 86_400_000;

    private final Gson gson = new GsonBuilder().setPrettyPrinting().disableHtmlEscaping().create();
    private final List<Report> reports = new ArrayList<>(); // oldest first
    private final JavaDialogs java = new JavaDialogs(this);
    private BedrockForms bedrock; // null without Floodgate
    private GitHub gitHub;

    @Override
    public void onEnable() {
        saveDefaultConfig();
        load();
        if (getServer().getPluginManager().isPluginEnabled("floodgate")) {
            bedrock = new BedrockForms(this);
        }
        gitHub = new GitHub(this);
        getServer().getPluginManager().registerEvents(this, this);
        getServer().getPluginManager().registerEvents(java, this);
        getLifecycleManager().registerEventHandler(LifecycleEvents.COMMANDS, event -> {
            event.registrar().register("report", "Report a bug or ask for a feature", new ReportCommand());
            event.registrar().register("reports", "See what players reported", new ReportsCommand());
        });
        getServer().getScheduler().runTaskTimer(this, gitHub::sync, 100, 100);
    }

    @Override
    public void onDisable() {
        if (gitHub != null) {
            gitHub.stop();
        }
    }

    List<Report> reports() {
        return reports;
    }

    /** Runs it on the main thread, if the player is still there. */
    void later(Player p, Runnable what) {
        if (isEnabled()) {
            getServer().getScheduler().runTask(this, () -> {
                if (p.isOnline()) {
                    what.run();
                }
            });
        }
    }

    /** This project's plugins. Others are left out, because issues are public. */
    String ours() {
        return Arrays.stream(getServer().getPluginManager().getPlugins()).filter(p -> p.getClass().getName().startsWith("dev.mobnet."))
                .map((Plugin p) -> p.getName() + " " + p.getPluginMeta().getVersion()).sorted().collect(Collectors.joining(", "));
    }

    private boolean isBedrock(Player p) {
        return bedrock != null && bedrock.isBedrock(p);
    }

    private Screens screens(Player p) {
        return isBedrock(p) ? bedrock : java;
    }

    private static void good(CommandSender to, String text) {
        to.sendMessage(Component.text(text, NamedTextColor.GREEN));
    }

    private static void bad(CommandSender to, String text) {
        to.sendMessage(Component.text(text, NamedTextColor.RED));
    }

    // ---------------------------------------------------------------- making a report

    /** Says why not, if the player has to wait. */
    private boolean mayReport(Player p) {
        if (!p.hasPermission(REPORT)) {
            bad(p, "You can't send reports.");
            return false;
        }
        long now = System.currentTimeMillis();
        List<Report> today = reports.stream().filter(r -> r.player.equals(p.getUniqueId()) && r.time > now - DAY).toList();
        if (today.size() >= getConfig().getInt("reports-per-day", 10)) {
            bad(p, "You've sent a lot of reports today. Try again tomorrow.");
            return false;
        }
        long wait = today.isEmpty() ? 0 : today.getLast().time + getConfig().getInt("minutes-between-reports", 2) * 60_000L - now;
        if (wait > 0) {
            bad(p, "Thanks for the last one! You can send another in " + (wait + 999) / 1000 + " seconds.");
            return false;
        }
        return true;
    }

    private void write(Player p, boolean bug, String problem, String current) {
        screens(p).write(p, bug, bug ? "Something's broken" : "I have an idea", problem
                + (bug ? "What went wrong, and what were you doing?" : "What would you like to see in the game?")
                + "\n\nWhat you write is posted on a public website, without your name. Leave out anything private.", current);
    }

    void submit(Player p, boolean bug, String typed) {
        if (!mayReport(p)) {
            return;
        }
        String text = typed.replaceAll("§.?", "").replace("\r", "").replaceAll("[\\p{Cntrl}&&[^\n]]", " ").replaceAll("\n{3,}", "\n\n").strip();
        if (text.length() > LONGEST) {
            text = text.substring(0, LONGEST);
        }
        if (text.length() < SHORTEST) {
            write(p, bug, "Please write a little more.\n\n", text);
            return;
        }
        Report r = new Report();
        r.id = reports.isEmpty() ? 1 : reports.getLast().id + 1;
        r.bug = bug;
        r.text = text;
        r.time = System.currentTimeMillis();
        r.player = p.getUniqueId();
        r.name = p.getName();
        r.bedrock = isBedrock(p);
        r.held = held(p.getInventory().getItemInMainHand());
        Location at = p.getLocation();
        r.world = at.getWorld().getKey().asString();
        r.x = at.getX();
        r.y = at.getY();
        r.z = at.getZ();
        reports.add(r);
        if (!save()) {
            reports.remove(r);
            bad(p, "Your report could not be saved. Please tell an operator.");
            return;
        }
        good(p, "Thank you! This is report " + r.id + ". You'll hear about it here when it's dealt with.");
        gitHub.sync();
    }

    /** Never its name, which a player may have typed. */
    private static String held(ItemStack item) {
        if (item.isEmpty()) {
            return "nothing";
        }
        String type = item.getType().getKey().asString();
        Key model = item.getData(DataComponentTypes.ITEM_MODEL);
        return model == null || model.asString().equals(type) || !model.namespace().equals("mobnet") ? type : model.asString();
    }

    // ---------------------------------------------------------------- closing one

    void close(Report r, boolean done) {
        r.closed = true;
        r.news = (r.bug ? "The bug you reported " : "The idea you sent ") + "(\"" + r.title() + "\") "
                + (!done ? "was looked at and closed." : r.bug ? "has been dealt with. Thank you!" : "has been picked up. Thank you!");
        Player p = getServer().getPlayer(r.player);
        if (p != null) {
            tell(p);
        }
        save();
    }

    private boolean tell(Player p) {
        boolean told = false;
        for (Report r : reports) {
            if (r.news != null && r.player.equals(p.getUniqueId())) {
                good(p, r.news);
                r.news = null;
                told = true;
            }
        }
        return told;
    }

    @EventHandler
    public void onJoin(PlayerJoinEvent event) {
        getServer().getScheduler().runTaskLater(this, () -> { // after the other messages
            if (event.getPlayer().isOnline() && tell(event.getPlayer())) {
                save();
            }
        }, 40);
    }

    // ---------------------------------------------------------------- the commands

    private final class ReportCommand implements BasicCommand {
        @Override
        public void execute(CommandSourceStack source, String[] args) {
            if (!(source.getSender() instanceof Player p)) {
                source.getSender().sendMessage("Only players can use this.");
                return;
            }
            String kind = args.length == 0 ? "" : args[0].toLowerCase(Locale.ROOT);
            if (!mayReport(p)) {
                return;
            }
            if (!kind.equals("bug") && !kind.equals("idea")) {
                screens(p).choose(p, "Tell us", "What would you like to send?",
                        List.of(new Button("Something's broken", "report bug"), new Button("I have an idea", "report idea")));
            } else if (args.length == 1) {
                write(p, kind.equals("bug"), "", "");
            } else {
                submit(p, kind.equals("bug"), String.join(" ", Arrays.copyOfRange(args, 1, args.length)));
            }
        }

        @Override
        public Collection<String> suggest(CommandSourceStack source, String[] args) {
            return args.length <= 1 ? Stream.of("bug", "idea").filter(o -> args.length == 0 || o.startsWith(args[0].toLowerCase(Locale.ROOT))).toList() : List.of();
        }

        @Override
        public String permission() {
            return REPORT;
        }
    }

    private final class ReportsCommand implements BasicCommand {
        @Override
        public void execute(CommandSourceStack source, String[] args) {
            CommandSender sender = source.getSender();
            String last = args.length == 0 ? "" : args[args.length - 1];
            int number = last.matches("\\d{1,9}") ? Integer.parseInt(last) : 0;
            String what = args.length == 0 ? "page" : args.length == 1 && number > 0 ? "show" : args[0].toLowerCase(Locale.ROOT);
            if (what.equals("page")) {
                list(sender, Math.max(1, number));
                return;
            }
            Report r = reports.stream().filter(o -> o.id == number).findFirst().orElse(null);
            if (r == null) {
                bad(sender, number > 0 ? "There is no report " + number + "." : "/reports, /reports <number>, /reports go <number>, /reports close <number>");
                return;
            }
            switch (what) {
                case "show" -> show(sender, r);
                case "go" -> go(sender, r);
                case "close" -> {
                    if (r.closed) {
                        bad(sender, "Report " + r.id + " is already closed.");
                    } else {
                        r.tellGitHub = r.issue != 0 || r.tried;
                        close(r, true);
                        good(sender, "Closed report " + r.id + ". " + r.name + " will be told.");
                        gitHub.sync();
                    }
                }
                default -> bad(sender, "/reports, /reports <number>, /reports go <number>, /reports close <number>");
            }
        }

        @Override
        public Collection<String> suggest(CommandSourceStack source, String[] args) {
            return args.length <= 1 ? Stream.of("go", "close").filter(o -> args.length == 0 || o.startsWith(args[0].toLowerCase(Locale.ROOT))).toList() : List.of();
        }

        @Override
        public String permission() {
            return ADMIN;
        }
    }

    private void list(CommandSender sender, int page) {
        List<Report> open = reports.reversed().stream().filter(r -> !r.closed).toList();
        List<Report> shown = open.stream().skip((page - 1L) * PAGE).limit(PAGE).toList();
        String text = open.isEmpty() ? "There are no open reports." : shown.isEmpty() ? "There is no page " + page + "."
                : open.size() + " open, newest first." + (open.size() > PAGE ? " Page " + page + "." : "");
        if (!(sender instanceof Player p)) {
            sender.sendMessage(text);
            shown.forEach(r -> sender.sendMessage(r.id + ". " + (r.bug ? "Bug" : "Idea") + " from " + r.name + ", " + ago(r) + ": " + r.title()));
            return;
        }
        List<Button> buttons = new ArrayList<>(shown.stream().map(r ->
                new Button(r.id + ". " + r.title() + "\n" + (r.bug ? "bug" : "idea") + " from " + r.name + ", " + ago(r), "reports " + r.id)).toList());
        if (open.size() > page * (long) PAGE) {
            buttons.add(new Button("Older ones", "reports page " + (page + 1)));
        }
        screens(p).choose(p, "Reports", text, buttons);
    }

    private void show(CommandSender sender, Report r) {
        String text = r.text + "\n\n" + (r.bug ? "Bug" : "Idea") + " from " + r.name + " (" + (r.bedrock ? "Bedrock" : "Java") + "), " + ago(r)
                + "\nIn " + r.world + " at " + (int) Math.floor(r.x) + " " + (int) Math.floor(r.y) + " " + (int) Math.floor(r.z) + ", holding " + r.held
                + "\n" + (r.issue == 0 ? "Not on GitHub" + (r.closed ? "" : " yet") : "GitHub issue " + r.issue) + (r.closed ? ", closed" : "");
        if (sender instanceof Player p) {
            List<Button> buttons = new ArrayList<>(List.of(new Button("Go there", "reports go " + r.id)));
            if (!r.closed) {
                buttons.add(new Button("Close it", "reports close " + r.id));
            }
            buttons.add(new Button("Back", "reports"));
            screens(p).choose(p, "Report " + r.id, text, buttons);
        } else {
            sender.sendMessage(text);
        }
    }

    private void go(CommandSender sender, Report r) {
        NamespacedKey key = NamespacedKey.fromString(r.world);
        World world = key == null ? null : getServer().getWorld(key);
        if (!(sender instanceof Player p)) {
            sender.sendMessage("Only players can use this.");
        } else if (world == null) {
            bad(p, "That world isn't there any more.");
        } else {
            p.teleportAsync(new Location(world, r.x, r.y, r.z, p.getYaw(), p.getPitch()), TeleportCause.COMMAND).thenAccept(arrived -> {
                if (!arrived) {
                    bad(p, "You can't go there right now.");
                }
            });
        }
    }

    private static String ago(Report r) {
        long minutes = (System.currentTimeMillis() - r.time) / 60_000;
        return minutes < 1 ? "just now" : minutes < 60 ? minutes + " min ago" : minutes < 48 * 60 ? minutes / 60 + " h ago" : minutes / 1440 + " days ago";
    }

    // ---------------------------------------------------------------- reports.json

    private Path file() {
        return getDataFolder().toPath().resolve("reports.json");
    }

    private void load() {
        if (!Files.exists(file())) {
            return;
        }
        try {
            reports.addAll(Arrays.asList(gson.fromJson(Files.readString(file()), Report[].class)));
        } catch (IOException | JsonParseException | NullPointerException e) { // the next save would lose what is in it
            reports.clear();
            Path kept = getDataFolder().toPath().resolve("reports-broken-" + System.currentTimeMillis() + ".json");
            getSLF4JLogger().error("reports.json can't be read, so it is kept as {}", kept.getFileName(), e);
            try {
                Files.copy(file(), kept);
            } catch (IOException e2) {
                getSLF4JLogger().error("and could not be copied", e2);
            }
        }
    }

    boolean save() {
        try { // written beside it first, so that a crash can't leave half a file
            Path half = getDataFolder().toPath().resolve("reports.json.new");
            Files.writeString(half, gson.toJson(reports));
            Files.move(half, file(), StandardCopyOption.REPLACE_EXISTING);
            return true;
        } catch (IOException e) {
            getSLF4JLogger().error("could not save reports.json", e);
            return false;
        }
    }
}
