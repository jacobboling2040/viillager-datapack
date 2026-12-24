package dev.mobnet.shop;

import dev.mobnet.shop.Shop.Terms;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;
import java.util.UUID;
import java.util.stream.Stream;
import org.bukkit.Material;
import org.bukkit.block.Block;
import org.bukkit.block.Container;
import org.bukkit.enchantments.Enchantment;
import org.bukkit.entity.Player;
import org.bukkit.inventory.Inventory;
import org.bukkit.inventory.ItemStack;
import org.bukkit.inventory.meta.BlockStateMeta;
import org.bukkit.inventory.meta.BookMeta;
import org.bukkit.inventory.meta.BundleMeta;
import org.bukkit.inventory.meta.Damageable;
import org.bukkit.inventory.meta.EnchantmentStorageMeta;
import org.bukkit.inventory.meta.ItemMeta;
import org.bukkit.inventory.meta.PotionMeta;
import org.geysermc.cumulus.form.CustomForm;
import org.geysermc.cumulus.form.SimpleForm;
import org.geysermc.floodgate.api.FloodgateApi;

/** The shop screens for Bedrock players, as native forms. The only class that needs Floodgate. */
final class Forms {
    private static final int PAGE = 20;
    private static final List<Material> CURRENCIES = List.of(Material.EMERALD, Material.DIAMOND, Material.GOLD_INGOT,
            Material.IRON_INGOT, Material.NETHERITE_INGOT);

    private final ShopPlugin plugin;
    private final Map<UUID, Long> lastClick = new HashMap<>();

    Forms(ShopPlugin plugin) {
        this.plugin = plugin;
    }

    boolean isBedrock(Player p) {
        return FloodgateApi.getInstance().isFloodgatePlayer(p.getUniqueId());
    }

    /** What typing /shop opens. */
    void menu(Player p, Block looked) {
        ItemStack held = p.getInventory().getItemInMainHand().clone();
        Map<String, Runnable> buttons = new LinkedHashMap<>();
        Shop shop = plugin.at(looked);
        if (shop != null) {
            buttons.put("The shop I'm looking at", () -> open(p, shop, ""));
        } else {
            buttons.put("Make a shop", () -> {
                if (looked == null || held.isEmpty()) {
                    simple(p, "Make a shop", "Put down an empty chest, hold the item you want to sell, look at the chest and open this menu again.",
                            Map.of("OK", () -> { }));
                } else {
                    edit(p, looked, held, null, "", String.valueOf(held.getAmount()), "1", 0, "");
                }
            });
        }
        buttons.put("What's for sale", () -> list(p, plugin.forSale(), 0));
        buttons.put("My shops", () -> list(p, plugin.forSale().stream().filter(s -> s.owner.equals(p.getUniqueId())).toList(), 0));
        buttons.put(Guide.TITLE, () -> guide(p));
        simple(p, "Shops", "", buttons);
    }

    void guide(Player p) {
        Map<String, Runnable> buttons = new LinkedHashMap<>();
        for (int i = 1; i <= Guide.BEDROCK.size(); i++) {
            int number = i;
            buttons.put(Guide.BEDROCK.get(i - 1).title(), () -> guide(p, number));
        }
        buttons.put("Done", () -> { });
        simple(p, Guide.TITLE, Guide.INTRO, buttons);
    }

    /** The contents for page 0, or a page from 1. */
    void guide(Player p, int number) {
        if (number < 1 || number > Guide.BEDROCK.size()) {
            guide(p);
            return;
        }
        Guide.Page page = Guide.BEDROCK.get(number - 1);
        Map<String, Runnable> buttons = new LinkedHashMap<>();
        if (number < Guide.BEDROCK.size()) {
            buttons.put("Next: " + Guide.BEDROCK.get(number).title(), () -> guide(p, number + 1));
        }
        buttons.put("All topics", () -> guide(p));
        buttons.put("Done", () -> { });
        simple(p, page.title(), String.join("\n\n", page.lines()), buttons);
    }

    /** A click on a shop's chest. */
    void shop(Player p, Shop shop) {
        long now = System.currentTimeMillis();
        Long last = lastClick.put(p.getUniqueId(), now);
        if (last == null || now - last > 400) { // holding a finger on the chest clicks it over and over
            open(p, shop, "");
        }
    }

    private void open(Player p, Shop shop, String news) {
        if (!plugin.exists(shop)) {
            simple(p, "Shop", "This shop is gone.", Map.of("OK", () -> { }));
            return;
        }
        Terms terms = shop.terms;
        boolean owner = shop.owner.equals(p.getUniqueId());
        List<String> text = new ArrayList<>();
        if (!news.isEmpty()) {
            text.add(news + "\n");
        }
        text.add(ShopPlugin.plainDeal(terms));
        text.addAll(details(terms.item()));
        text.add(shop.soldOut() ? "Sold out" : shop.stock + " left");
        Map<String, Runnable> buttons = new LinkedHashMap<>();
        if (owner) {
            // the client needs a moment to close the form before it can show a chest
            buttons.put("Open the chest\nstock it or collect payment", () -> plugin.getServer().getScheduler().runTaskLater(plugin, () -> chest(p, shop), 5));
            buttons.put("Change the item or price", () -> {
                ItemStack held = p.getInventory().getItemInMainHand().clone();
                int known = CURRENCIES.indexOf(terms.currency());
                edit(p, shop.pos.block(), held, shop, "", String.valueOf(terms.amount()), String.valueOf(terms.price()),
                        known < 0 ? CURRENCIES.size() : known, known < 0 ? terms.currency().getKey().getKey() : "");
            });
        } else {
            ItemStack money = ItemStack.of(terms.currency());
            text.add("You have " + ShopPlugin.count(p.getInventory(), money) + " × " + ShopPlugin.plainName(money));
            if (!shop.soldOut()) {
                buttons.put("Buy", () -> {
                    String problem = plugin.buy(p, shop, terms);
                    open(p, shop, problem == null ? "You bought " + ShopPlugin.plainDeal(terms) + "." : problem);
                });
            }
        }
        if (plugin.mayRemove(p, shop)) {
            buttons.put(owner ? "Close this shop" : "Remove this shop (operator)", () -> simple(p, "Close shop",
                    "Stop selling here? The chest and everything in it stay, and anyone can open it then.",
                    ordered("Yes, close the shop", () -> {
                        if (plugin.exists(shop)) {
                            plugin.remove(shop);
                            ShopPlugin.good(p, "The shop is closed.");
                        }
                    }, "No", () -> open(p, shop, ""))));
        }
        buttons.put("Done", () -> { });
        simple(p, owner ? "Your shop" : shop.ownerName + "'s shop", String.join("\n", text), buttons);
    }

    private void chest(Player p, Shop shop) {
        Inventory chest = ShopPlugin.chest(shop);
        if (p.isOnline() && !p.isDead() && plugin.exists(shop) && chest != null && p.getWorld() == chest.getLocation().getWorld()
                && p.getLocation().distance(chest.getLocation()) <= 10) {
            p.openInventory(chest);
        } else {
            ShopPlugin.bad(p, "You are too far from your shop.");
        }
    }

    /** Makes a shop (`shop` is null) or changes one. A mistake opens the form again with what was typed. */
    private void edit(Player p, Block block, ItemStack held, Shop shop, String problem, String amount, String price, int currency, String other) {
        ItemStack selling = shop == null ? held : shop.terms.item();
        boolean canSwap = shop != null && !held.isEmpty() && !held.isSimilar(selling);
        List<String> names = Stream.concat(CURRENCIES.stream().map(m -> ShopPlugin.plainName(ItemStack.of(m))), Stream.of("Another item")).toList();
        CustomForm.Builder form = CustomForm.builder().title(shop == null ? "Make a shop" : "Change your shop")
                .label((problem.isEmpty() ? "" : problem + "\n\n") + "Selling: " + ShopPlugin.plainName(selling))
                .input("How many in one sale", "16", amount)
                .input("Price", "5", price)
                .dropdown("Paid in", names, currency)
                .input("If another item, its name", "copper ingot", other);
        if (canSwap) {
            form.toggle("Sell the " + ShopPlugin.plainName(held) + " I'm holding instead", false);
        }
        form.validResultHandler(answer -> {
            String newAmount = text(answer.asInput());
            String newPrice = text(answer.asInput());
            int newCurrency = answer.asDropdown();
            String newOther = text(answer.asInput());
            boolean swap = canSwap && answer.asToggle();
            later(p, () -> {
                String paidIn = newCurrency < CURRENCIES.size() ? CURRENCIES.get(newCurrency).getKey().getKey() : newOther;
                String wrong = shop != null && !plugin.exists(shop) ? "This shop is gone."
                        : plugin.create(p, block, swap ? held : selling, newAmount, newPrice, paidIn);
                if (wrong != null) {
                    edit(p, block, held, shop, wrong, newAmount, newPrice, newCurrency, newOther);
                } else if (shop == null) {
                    ShopPlugin.created(p);
                } else {
                    open(p, shop, "Changed.");
                }
            });
        });
        FloodgateApi.getInstance().sendForm(p.getUniqueId(), form);
    }

    private static String text(String s) {
        return s == null ? "" : s;
    }

    private void list(Player p, List<Shop> shops, int page) {
        Map<String, Runnable> buttons = new LinkedHashMap<>();
        shops.stream().skip((long) page * PAGE).limit(PAGE).forEach(s -> {
            String name = ShopPlugin.plainDeal(s.terms) + "\n" + s.ownerName + ", " + (s.soldOut() ? "sold out" : s.stock + " left");
            while (buttons.containsKey(name)) { // two shops can offer the same
                name += " ";
            }
            buttons.put(name, () -> simple(p, s.ownerName + "'s shop", String.join("\n", Stream.of(Stream.of(ShopPlugin.plainDeal(s.terms)),
                    details(s.terms.item()).stream(), Stream.of(s.soldOut() ? "Sold out" : s.stock + " left", "It is at " + s.pos.text()))
                    .flatMap(x -> x).toList()), ordered("Back", () -> list(p, shops, page), "Done", () -> { })));
        });
        if (shops.size() > (page + 1) * PAGE) {
            buttons.put("More", () -> list(p, shops, page + 1));
        }
        buttons.put("Done", () -> { });
        simple(p, "Shops", shops.isEmpty() ? "There are no shops here yet." : "", buttons);
    }

    /** What a Java player would read by pointing at the item. */
    private static List<String> details(ItemStack item) {
        List<String> out = new ArrayList<>();
        String type = ShopPlugin.words(item.getType().getKey().getKey());
        if (!item.hasItemMeta()) {
            return out;
        }
        ItemMeta meta = item.getItemMeta();
        if (meta.hasCustomName() && !ShopPlugin.plainName(item).equals(type)) {
            out.add("Renamed. It is really: " + (meta.hasItemName() ? ShopPlugin.plain(meta.itemName()) : type));
        }
        Map<Enchantment, Integer> enchantments = new LinkedHashMap<>(meta.getEnchants());
        if (meta instanceof EnchantmentStorageMeta book) {
            enchantments.putAll(book.getStoredEnchants());
        }
        enchantments.forEach((e, level) -> out.add(ShopPlugin.words(e.getKey().getKey()) + (e.getMaxLevel() > 1 ? " " + level : "")));
        if (meta.isUnbreakable()) {
            out.add("Unbreakable");
        } else if (meta instanceof Damageable d && d.hasDamage()) {
            int most = d.hasMaxDamage() ? d.getMaxDamage() : item.getType().getMaxDurability();
            out.add("Durability: " + (most - d.getDamage()) + " of " + most);
        }
        if (meta instanceof PotionMeta potion && potion.getBasePotionType() != null) {
            out.add("Potion: " + ShopPlugin.words(potion.getBasePotionType().getKey().getKey()));
        }
        if (meta instanceof BookMeta book && book.hasTitle()) {
            out.add("\"" + book.getTitle() + "\" by " + book.getAuthor());
        }
        if (meta instanceof BlockStateMeta block && block.hasBlockState() && block.getBlockState() instanceof Container box) {
            contents(out, java.util.Arrays.asList(box.getInventory().getContents()));
        }
        if (meta instanceof BundleMeta bundle) {
            contents(out, bundle.getItems());
        }
        if (meta.hasLore()) {
            meta.lore().forEach(line -> out.add(ShopPlugin.plain(line)));
        }
        return out;
    }

    private static void contents(List<String> out, List<ItemStack> items) {
        out.add("Contains:");
        items.stream().filter(i -> i != null && !i.isEmpty()).forEach(i -> out.add("  " + i.getAmount() + " × " + ShopPlugin.plainName(i)));
    }

    private static Map<String, Runnable> ordered(String a, Runnable doA, String b, Runnable doB) {
        Map<String, Runnable> out = new LinkedHashMap<>();
        out.put(a, doA);
        out.put(b, doB);
        return out;
    }

    private void simple(Player p, String title, String content, Map<String, Runnable> buttons) {
        SimpleForm.Builder form = SimpleForm.builder().title(title).content(content);
        buttons.keySet().forEach(form::button);
        List<Runnable> actions = List.copyOf(buttons.values());
        form.validResultHandler(answer -> later(p, actions.get(answer.clickedButtonId())));
        FloodgateApi.getInstance().sendForm(p.getUniqueId(), form);
    }

    /** Answers arrive on a network thread. */
    private void later(Player p, Runnable action) {
        plugin.getServer().getScheduler().runTask(plugin, () -> {
            if (p.isOnline()) {
                action.run();
            }
        });
    }
}
