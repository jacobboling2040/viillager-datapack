package dev.mobnet.menu;

import com.earth2me.essentials.Essentials;
import com.earth2me.essentials.User;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.IdentityHashMap;
import java.util.List;
import java.util.Locale;
import java.util.Map;
import java.util.Set;
import java.util.UUID;
import java.util.function.Consumer;
import java.util.stream.Stream;
import net.ess3.api.IUser;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.format.NamedTextColor;
import net.kyori.adventure.text.format.TextDecoration;
import org.bukkit.Bukkit;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.EventPriority;
import org.bukkit.event.Listener;
import org.bukkit.event.player.PlayerCommandSendEvent;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.event.player.PlayerQuitEvent;
import org.bukkit.inventory.ItemStack;
import org.bukkit.persistence.PersistentDataType;
import org.bukkit.plugin.Plugin;
import org.bukkit.plugin.java.JavaPlugin;
import org.geysermc.cumulus.form.CustomForm;
import org.geysermc.cumulus.form.ModalForm;
import org.geysermc.cumulus.form.SimpleForm;
import org.geysermc.cumulus.form.util.FormBuilder;
import org.geysermc.cumulus.response.CustomFormResponse;
import org.geysermc.floodgate.api.FloodgateApi;

/** Menus for Bedrock players. Every choice ends in a command run as that player, so the menu grants nothing. */
public final class BedrockMenu extends JavaPlugin implements Listener {
    private static final String ADMIN = "bedrockmenu.admin";
    private static final int MOST_RESULTS = 60; // long button lists are slow to scroll on a phone
    /** Commands from the full list that ask first. */
    private static final Set<String> RISKY = Set.of("ban", "ban-ip", "banip", "tempban", "tempbanip", "clear", "clearinventory",
            "kick", "kickall", "kill", "killall", "remove", "nuke", "op", "deop", "stop", "restart", "reload", "whitelist",
            "fill", "clone", "data", "datapack", "eco", "sudo", "worldborder", "forceload");

    private final NamespacedKey bookKey = new NamespacedKey(this, "menu");

    /** What the server offers each operator on Bedrock, to fill the full list with. */
    private final Map<UUID, Set<String>> offered = new HashMap<>();

    private record Blessing(String label, String command, String effect) {
    }

    private static final List<Blessing> BLESSINGS = List.of(
            new Blessing("Bless", "bless", "Regeneration II for 30 seconds"),
            new Blessing("Protection", "protection", "Resistance II for 3 minutes"),
            new Blessing("Absolution", "absolution", "Removes negative potion effects"),
            new Blessing("Sanctify", "sanctify", "Fire Resistance and Resistance for 5 minutes"),
            new Blessing("Divine Favor", "divinefavor", "Luck and Haste for 10 minutes"),
            new Blessing("Holy Strength", "holystrength", "Strength II for 2 minutes"),
            new Blessing("Pilgrimage", "pilgrimage", "Speed II for 5 minutes, Saturation for 10 seconds"),
            new Blessing("Anoint", "anoint", "4 extra absorption hearts for 2 minutes"),
            new Blessing("Exorcise", "exorcise", "Removes negative effects and pushes undead away"),
            new Blessing("Miracle", "miracle", "Fully restores health and hunger"),
            new Blessing("Last Rites", "lastrites", "One extra life for 10 minutes"));

    @Override
    public void onEnable() {
        getServer().getPluginManager().registerEvents(this, this);
        registerCommand("menu", "Opens the Bedrock menu; /menu item gives a book that opens it", (source, args) -> {
            CommandSender sender = source.getSender();
            if (!(sender instanceof Player p) || !isBedrock(p)) {
                sender.sendMessage(Component.text("The menu is for Bedrock players.", NamedTextColor.RED));
            } else if (args.length == 1 && args[0].equalsIgnoreCase("item")) {
                giveBook(p);
            } else {
                mainMenu(p);
            }
        });
    }

    // ---------------------------------------------------------------- the Menu book

    /** A knowledge book, because no recipe or villager takes one: it can be free without being worth anything. */
    private void giveBook(Player p) {
        for (ItemStack item : p.getInventory().getContents()) {
            if (isBook(item)) {
                say(p, "You already have a Menu book.");
                return;
            }
        }
        ItemStack book = new ItemStack(Material.KNOWLEDGE_BOOK);
        book.editMeta(meta -> {
            meta.itemName(Component.text("Menu", NamedTextColor.GOLD));
            meta.lore(List.of(Component.text("Use it to open the menu", NamedTextColor.GRAY).decoration(TextDecoration.ITALIC, false)));
            meta.getPersistentDataContainer().set(bookKey, PersistentDataType.BOOLEAN, true);
        });
        if (!p.getInventory().addItem(book).isEmpty()) {
            say(p, "Your inventory is full.");
        }
    }

    private boolean isBook(ItemStack item) {
        return item != null && item.getType() == Material.KNOWLEDGE_BOOK && item.getPersistentDataContainer().has(bookKey);
    }

    @EventHandler
    public void onUse(PlayerInteractEvent event) {
        if (event.getAction().isRightClick() && isBook(event.getItem())) {
            event.setCancelled(true); // using a knowledge book would use it up
            if (isBedrock(event.getPlayer())) {
                mainMenu(event.getPlayer());
            } else {
                say(event.getPlayer(), "The menu is for Bedrock players.");
            }
        }
    }

    // ---------------------------------------------------------------- menus for everyone

    private void mainMenu(Player p) {
        Buttons menu = new Buttons("Menu", "");
        User user = user(p);
        if (user != null) {
            for (IUser.TpaRequest request : requests(user)) {
                menu.add(request.getName() + (request.isHere() ? " wants you to come to them" : " wants to teleport to you"),
                        () -> answerRequest(p, request));
            }
            if (user.isAuthorized("essentials.home") || user.isAuthorized("essentials.sethome")) {
                menu.add("Homes", () -> homes(p));
            }
            if (user.isAuthorized("essentials.tpa") || user.isAuthorized("essentials.tpahere")) {
                menu.add("Teleport", () -> teleport(p));
            }
        }
        if (getServer().getPluginManager().isPluginEnabled("Shop")) {
            menu.add("Shops", () -> run(p, "shop"));
        }
        if (getServer().getPluginManager().isPluginEnabled("Waystones")) {
            menu.add("Waystones", () -> run(p, "waystone"));
        }
        menu.add("Find my graves", () -> run(p, "minecraft:trigger mobnet.graves"));
        if (getServer().getPluginManager().isPluginEnabled("Feedback") && p.hasPermission("feedback.report")) {
            menu.add("Report a bug or idea", () -> run(p, "report"));
        }
        if (isPriest(p)) {
            menu.add("Priest", () -> priest(p));
        }
        if (p.hasPermission(ADMIN)) {
            menu.add("Operator", () -> operator(p));
            menu.add("All commands", () -> search(p));
        }
        menu.show(p);
    }

    private void homes(Player p) {
        User user = user(p);
        List<String> names = user.getHomes();
        Buttons menu = new Buttons("Homes", names.isEmpty() ? "You have no homes yet." : "Tap a home to go there.");
        if (user.isAuthorized("essentials.home")) {
            for (String home : names) {
                menu.add(home, () -> run(p, "home " + home));
            }
        }
        if (user.isAuthorized("essentials.sethome")) {
            menu.add("Set a home here", () -> setHome(p));
        }
        if (!names.isEmpty() && user.isAuthorized("essentials.delhome")) {
            menu.add("Delete a home", () -> {
                Buttons delete = new Buttons("Delete a home", "");
                for (String home : names) {
                    delete.add(home, () -> confirm(p, "Delete the home " + home + "?", () -> run(p, "delhome " + home)));
                }
                delete.add("Back", () -> homes(p));
                delete.show(p);
            });
        }
        menu.add("Back", () -> mainMenu(p));
        menu.show(p);
    }

    private void setHome(Player p) {
        if (!user(p).isAuthorized("essentials.sethome.multiple")) {
            setHome(p, "home"); // EssentialsX ignores any other name
            return;
        }
        ask(p, CustomForm.builder().title("Set a home here").input("Name", "home", "home"), answer -> {
            String name = line(answer.asInput(0)).toLowerCase(Locale.ROOT).replaceAll("[^\\p{L}\\p{N}_-]+", "_");
            if (name.isEmpty()) {
                say(p, "Give the home a name.");
            } else {
                setHome(p, name);
            }
        });
    }

    private void setHome(Player p, String name) {
        if (user(p).getHomes().contains(name)) {
            confirm(p, "You already have a home called " + name + ". Move it here?", () -> run(p, "sethome " + name));
        } else {
            run(p, "sethome " + name);
        }
    }

    private void teleport(Player p) {
        User user = user(p);
        List<String> others = visibleOthers(p);
        Buttons menu = new Buttons("Teleport", others.isEmpty() ? "Nobody else is online." : "They have to accept first.");
        if (!others.isEmpty()) {
            if (user.isAuthorized("essentials.tpa")) {
                menu.add("Go to a player", () -> pickPlayer(p, "Go to a player", "", others, name -> run(p, "tpa " + name)));
            }
            if (user.isAuthorized("essentials.tpahere")) {
                menu.add("Ask a player to come here", () -> pickPlayer(p, "Ask a player to come here", "", others, name -> run(p, "tpahere " + name)));
            }
        }
        menu.add("Back", () -> mainMenu(p));
        menu.show(p);
    }

    private static List<IUser.TpaRequest> requests(User user) {
        if (!user.isAuthorized("essentials.tpaccept") || !user.hasPendingTpaRequests(false, false)) {
            return List.of();
        }
        List<IUser.TpaRequest> requests = new ArrayList<>();
        for (String name : List.copyOf(user.getPendingTpaKeys())) {
            IUser.TpaRequest request = user.getOutstandingTpaRequest(name, false);
            if (request != null) { // null once it has expired
                requests.add(request);
            }
        }
        return requests;
    }

    private void answerRequest(Player p, IUser.TpaRequest request) {
        Buttons menu = new Buttons("Teleport request", request.getName()
                + (request.isHere() ? " wants you to teleport to them." : " wants to teleport to you."));
        menu.add("Accept", () -> run(p, "tpaccept " + request.getName()));
        menu.add("Deny", () -> run(p, "tpdeny " + request.getName()));
        menu.add("Back", () -> mainMenu(p));
        menu.show(p);
    }

    // ---------------------------------------------------------------- the priest

    private void priest(Player p) {
        Buttons menu = new Buttons("Priest", "");
        for (Blessing b : BLESSINGS) {
            menu.add(b.label + "\n" + b.effect, () -> pickPlayer(p, b.label, b.effect, everyone(p), name -> run(p, b.command + " " + name)));
        }
        menu.add("Benediction\nBless everyone within 15 blocks", () -> run(p, "benediction"));
        menu.add("Consecrate\nNo hostile mobs spawn near you for 5 minutes", () -> run(p, "consecrate"));
        menu.add("Purgatory points", () -> purgatory(p));
        menu.add("Sell an indulgence", () -> indulgence(p));
        menu.add("Church grounds", () -> church(p));
        menu.add("Back", () -> mainMenu(p));
        menu.show(p);
    }

    private void purgatory(Player p) {
        List<String> players = everyone(p);
        List<String> actions = List.of("show", "add", "remove", "set");
        ask(p, CustomForm.builder().title("Purgatory points").dropdown("Player", players)
                .dropdown("What to do", List.of("Show points", "Add points", "Remove points", "Set points"))
                .input("Points", "0"), answer -> {
            String name = players.get(answer.asDropdown(0));
            int action = answer.asDropdown(1);
            run(p, "purgatory " + name + (action == 0 ? "" : " " + actions.get(action) + " " + line(answer.asInput(2))));
        });
    }

    private void indulgence(Player p) {
        List<String> players = everyone(p);
        List<String> kinds = List.of("minor", "greater", "plenary", "papal");
        ask(p, CustomForm.builder().title("Sell an indulgence").label("The price is taken from your inventory.").dropdown("Player", players)
                .dropdown("Indulgence", List.of("Minor: 5 emeralds, -5 points", "Greater: 2 diamonds, -15 points",
                        "Plenary: 10 diamonds, -50 points", "Papal Pardon: 2 netherite ingots, back to 0")), answer ->
                run(p, "indulgence " + players.get(answer.asDropdown(1)) + " " + kinds.get(answer.asDropdown(2))));
    }

    private void church(Player p) {
        Buttons menu = new Buttons("Church grounds", "");
        menu.add("Mark them around me", () -> ask(p, CustomForm.builder().title("Church grounds").slider("Radius in blocks", 3, 100, 1, 20),
                answer -> run(p, "church set " + Math.round(answer.asSlider(0)))));
        menu.add("Clear them", () -> confirm(p, "Clear the church grounds?", () -> run(p, "church clear")));
        menu.add("Back", () -> priest(p));
        menu.show(p);
    }

    // ---------------------------------------------------------------- operators

    private void operator(Player p) {
        Buttons menu = new Buttons("Operator", "");
        menu.add("Teleport to a player now", () -> pickPlayer(p, "Teleport now", "", visibleOthers(p),
                name -> run(p, "minecraft:tp " + name)));
        menu.add("Bring a player here now", () -> pickPlayer(p, "Bring here now", "", visibleOthers(p),
                name -> run(p, "minecraft:tp " + name + " " + p.getName())));
        if (getServer().getPluginManager().isPluginEnabled("Feedback") && p.hasPermission("feedback.admin")) {
            menu.add("Reports from players", () -> run(p, "reports"));
        }
        menu.add("Kick a player", () -> withReason(p, "Kick", "kick"));
        menu.add("Ban a player", () -> withReason(p, "Ban", "ban"));
        menu.add("Clear a player's inventory", () -> pickPlayer(p, "Clear inventory", "", everyone(p),
                name -> confirm(p, "Delete everything " + name + " is carrying?", () -> run(p, "minecraft:clear " + name))));
        menu.add("Give me a Mob Net", () -> run(p, "minecraft:function mobnet:give"));
        menu.add("Give me an Unbreakable Upgrade", () -> run(p, "minecraft:function mobnet:give_upgrade"));
        menu.add("Guns hurt players: on", () -> run(p, "minecraft:function mobnet:gun/pvp_on"));
        menu.add("Guns hurt players: off", () -> run(p, "minecraft:function mobnet:gun/pvp_off"));
        menu.add("Back", () -> mainMenu(p));
        menu.show(p);
    }

    private void withReason(Player p, String title, String command) {
        List<String> players = visibleOthers(p);
        if (players.isEmpty()) {
            say(p, "Nobody else is online.");
            return;
        }
        ask(p, CustomForm.builder().title(title).dropdown("Player", players).input("Reason", "optional"), answer -> {
            String name = players.get(answer.asDropdown(0));
            confirm(p, title + " " + name + "?", () -> run(p, command + " " + name + " " + line(answer.asInput(1))));
        });
    }

    private void search(Player p) {
        ask(p, CustomForm.builder().title("All commands").input("Search", "leave empty to see the first " + MOST_RESULTS), answer -> {
            String typed = line(answer.asInput(0)).toLowerCase(Locale.ROOT);
            String wanted = typed.startsWith("/") ? typed.substring(1) : typed;
            Map<Command, String> found = commands(p);
            // names that match come before descriptions that do
            List<Map.Entry<Command, String>> results = Stream.concat(
                    found.entrySet().stream().filter(e -> named(e, wanted)).sorted(Map.Entry.comparingByValue()),
                    found.entrySet().stream().filter(e -> !named(e, wanted) && e.getKey().getDescription().toLowerCase(Locale.ROOT).contains(wanted))
                            .sorted(Map.Entry.comparingByValue())).toList();
            Buttons menu = new Buttons("All commands", results.isEmpty() ? "No command matches " + wanted + "."
                    : results.size() > MOST_RESULTS ? "Showing " + MOST_RESULTS + " of " + results.size() + ". Search to narrow it down." : "");
            menu.add("Search again", () -> search(p));
            results.stream().limit(MOST_RESULTS).forEach(e -> menu.add("/" + e.getValue(), () -> arguments(p, e.getKey(), e.getValue())));
            menu.show(p);
        });
    }

    private static boolean named(Map.Entry<Command, String> entry, String wanted) {
        return entry.getValue().contains(wanted) || entry.getKey().getAliases().stream().anyMatch(a -> a.toLowerCase(Locale.ROOT).contains(wanted));
    }

    /** Every command the player may use, once each, with the name to type for it. */
    private Map<Command, String> commands(Player p) {
        Map<Command, String> found = new IdentityHashMap<>();
        for (String label : offered.getOrDefault(p.getUniqueId(), Set.of())) {
            Command command = Bukkit.getCommandMap().getCommand(label);
            if (!label.contains(":") && command != null) {
                // several labels can lead to one command: its own name wins, then the first in the alphabet
                found.merge(command, label, (a, b) ->
                        a.equals(command.getName()) || !b.equals(command.getName()) && a.compareTo(b) < 0 ? a : b);
            }
        }
        return found;
    }

    /** Sent on joining and whenever permissions change. Asking each command instead lets operators see the priest's. */
    @EventHandler(priority = EventPriority.MONITOR)
    public void onCommandsOffered(PlayerCommandSendEvent event) {
        Player p = event.getPlayer();
        if (p.hasPermission(ADMIN) && isBedrock(p)) {
            offered.put(p.getUniqueId(), Set.copyOf(event.getCommands()));
        }
    }

    @EventHandler
    public void onQuit(PlayerQuitEvent event) {
        offered.remove(event.getPlayer().getUniqueId());
    }

    private void arguments(Player p, Command command, String label) {
        String usage = command.getUsage().replace("<command>", label);
        String help = Stream.of(command.getDescription(), usage).filter(s -> !s.isBlank()).reduce((a, b) -> a + "\n" + b).orElse("/" + label);
        ask(p, CustomForm.builder().title("/" + label).label(help).input("What comes after /" + label, "leave empty for nothing"), answer -> {
            String full = (label + " " + line(answer.asInput(1))).strip();
            if (RISKY.contains(label) || RISKY.contains(command.getName())) {
                confirm(p, "Run /" + full + "?", () -> run(p, full));
            } else {
                run(p, full);
            }
        });
    }

    // ---------------------------------------------------------------- helpers

    /** A list of buttons, each with what it does. */
    private final class Buttons {
        private final SimpleForm.Builder form;
        private final List<Runnable> actions = new ArrayList<>();

        Buttons(String title, String text) {
            form = SimpleForm.builder().title(title).content(text);
        }

        void add(String label, Runnable action) {
            form.button(label);
            actions.add(action);
        }

        void show(Player p) {
            send(p, form.validResultHandler(answer -> later(p, actions.get(answer.clickedButtonId()))));
        }
    }

    private void ask(Player p, CustomForm.Builder form, Consumer<CustomFormResponse> then) {
        send(p, form.validResultHandler(answer -> later(p, () -> then.accept(answer))));
    }

    private void confirm(Player p, String question, Runnable then) {
        send(p, ModalForm.builder().title("Are you sure?").content(question).button1("Yes").button2("No").validResultHandler(answer -> {
            if (answer.clickedFirst()) {
                later(p, then);
            }
        }));
    }

    private void pickPlayer(Player p, String title, String text, List<String> players, Consumer<String> then) {
        if (players.isEmpty()) {
            say(p, "Nobody else is online.");
            return;
        }
        Buttons menu = new Buttons(title, text);
        for (String name : players) {
            menu.add(name, () -> then.accept(name));
        }
        menu.add("Back", () -> mainMenu(p));
        menu.show(p);
    }

    private static void send(Player p, FormBuilder<?, ?, ?> form) {
        FloodgateApi.getInstance().sendForm(p.getUniqueId(), form);
    }

    /** Answers arrive on a network thread, perhaps after the player has left. */
    private void later(Player p, Runnable action) {
        if (isEnabled()) {
            getServer().getScheduler().runTask(this, () -> {
                if (p.isOnline()) {
                    action.run();
                }
            });
        }
    }

    /** The same path as typing it, so jails, cooldowns and permissions all still count. */
    private static void run(Player p, String command) {
        p.chat("/" + command.strip());
    }

    private static boolean isBedrock(Player p) {
        return FloodgateApi.getInstance().isFloodgatePlayer(p.getUniqueId());
    }

    private static User user(Player p) {
        return Bukkit.getPluginManager().isPluginEnabled("Essentials")
                ? ((Essentials) Bukkit.getPluginManager().getPlugin("Essentials")).getUser(p) : null;
    }

    private static boolean isPriest(Player p) {
        Plugin priest = Bukkit.getPluginManager().getPlugin("Priest");
        return priest != null && priest.isEnabled()
                && priest.getConfig().getStringList("priest").stream().anyMatch(p.getName()::equalsIgnoreCase);
    }

    /** Online players this one can see, so vanished operators stay hidden. */
    private static List<String> visibleOthers(Player p) {
        return Bukkit.getOnlinePlayers().stream().filter(o -> o != p && p.canSee(o)).map(Player::getName)
                .sorted(String.CASE_INSENSITIVE_ORDER).toList();
    }

    private static List<String> everyone(Player p) {
        return Stream.concat(Stream.of(p.getName()), visibleOthers(p).stream()).toList();
    }

    /** Typed text as a single line. */
    private static String line(String typed) {
        return typed == null ? "" : typed.replaceAll("[\\p{Cntrl}§]+", " ").strip();
    }

    private static void say(Player p, String text) {
        p.sendMessage(Component.text(text, NamedTextColor.RED));
    }
}
