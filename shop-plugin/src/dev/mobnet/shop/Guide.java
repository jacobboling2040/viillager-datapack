package dev.mobnet.shop;

import io.papermc.paper.dialog.Dialog;
import io.papermc.paper.registry.data.dialog.ActionButton;
import io.papermc.paper.registry.data.dialog.DialogBase;
import io.papermc.paper.registry.data.dialog.action.DialogAction;
import io.papermc.paper.registry.data.dialog.body.DialogBody;
import io.papermc.paper.registry.data.dialog.type.DialogType;
import java.util.ArrayList;
import java.util.List;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.TextComponent;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.entity.Player;

/** How to use shops: the words for Java and Bedrock players, and the window Java players read them in. */
final class Guide {
    static final String TITLE = "How shops work";
    static final String INTRO = "Players sell items to each other from a chest, for items. A shop works even while its owner is offline.";

    /** `commands in backticks` are highlighted for Java players. */
    record Page(String title, List<String> lines) {
    }

    private static final Page RULES = new Page("Rules and problems", List.of(
            "A shop has to be a single chest, and empty when you make it. To put a chest next to a shop, sneak while you place it.",
            "Only the owner can open or break a shop. Explosions and hoppers can't touch it.",
            "In a land claim, anyone can buy. To make a shop there you need permission to build in that claim.",
            "Still says Sold out? The stock must be exactly like the item the shop was made with. A worn, renamed or enchanted one doesn't count.",
            "Chest full? Payments need room too. Buyers can't buy until the owner takes some out.",
            "Only plain items count as payment, not renamed or enchanted ones."));

    static final List<Page> JAVA = List.of(
            new Page("Buying", List.of(
                    "1. Look for a chest with an item floating above it. The text shows what you get, the price and how many are left.",
                    "2. Carry the payment in your inventory and right-click the chest.",
                    "3. Point at the item to check it, then click the green block. Each click buys once.",
                    "If you can't pay or have no room, nothing is taken.")),
            new Page("Making a shop", List.of(
                    "1. Put down a single chest and leave it empty.",
                    "2. Hold the item you want to sell and look at the chest.",
                    "3. Type `/shop create <amount> <price> [currency]`",
                    "`/shop create 16 5 diamond` sells 16 for 5 diamonds. Without a currency, the price is in emeralds. Amount and price can be 1 to 576.",
                    "4. Right-click the chest and put in what you're selling. It says Sold out until you do.")),
            new Page("Looking after your shop", List.of(
                    "Stock it: right-click the chest and add more of the same item.",
                    "Get paid: payments land in the same chest. Take them out whenever you like. If you were offline, you're told what sold when you next join.",
                    "Change the price or item: hold the item to sell, look at the chest and use `/shop create` again.",
                    "Close it: look at the chest and type `/shop remove`. What's in the chest stays, but then anyone can open it. Breaking the chest closes the shop too.")),
            new Page("Finding shops", List.of(
                    "`/shop list` shows what's for sale, who sells it and the coordinates.",
                    "`/shop list 2` shows the next page.",
                    "`/shop list bread` searches for bread.",
                    "Press F3 to see your own coordinates.")),
            RULES);

    static final List<Page> BEDROCK = List.of(
            new Page("Buying", List.of(
                    "1. Look for a chest with an item floating above it. The text shows what you get, the price and how many are left.",
                    "2. Carry the payment in your inventory and open the chest.",
                    "3. Read the details, then choose Buy. Each time buys once.",
                    "If you can't pay or have no room, nothing is taken.")),
            new Page("Making a shop", List.of(
                    "1. Put down a single chest and leave it empty.",
                    "2. Hold the item you want to sell and look at the chest.",
                    "3. Type /shop and choose Make a shop.",
                    "4. Fill in how many you sell at once, the price and what you're paid in. For anything not in the list, choose Another item and type its name. Amount and price can be 1 to 576.",
                    "5. Open the chest, choose Open the chest, and put in what you're selling. It says Sold out until you do.")),
            new Page("Looking after your shop", List.of(
                    "Open your shop's chest to see these choices:",
                    "Open the chest: add more stock, or take out your payments. Both are in the same chest. If you were offline, you're told what sold when you next join.",
                    "Change the item or price: to sell something else, hold it first.",
                    "Close this shop: what's in the chest stays, but then anyone can open it. Breaking the chest closes the shop too.")),
            new Page("Finding shops", List.of(
                    "Type /shop and choose What's for sale. Choose an offer to see its details and coordinates.",
                    "My shops lists your own, with how many are left.")),
            RULES);

    private Guide() {
    }

    /** The contents for page 0, or a page from 1. */
    static void show(Player p, int number) {
        List<DialogBody> body = new ArrayList<>();
        List<ActionButton> buttons = new ArrayList<>();
        String title = TITLE;
        if (number < 1 || number > JAVA.size()) {
            body.add(line(INTRO));
            for (int i = 1; i <= JAVA.size(); i++) {
                buttons.add(button(JAVA.get(i - 1).title(), i));
            }
        } else {
            Page page = JAVA.get(number - 1);
            title = page.title();
            page.lines().forEach(l -> body.add(line(l)));
            if (number < JAVA.size()) {
                buttons.add(button("Next: " + JAVA.get(number).title(), number + 1));
            }
            buttons.add(button("All topics", 0));
        }
        DialogBase base = DialogBase.builder(Component.text(title)).body(body).build();
        ActionButton done = ActionButton.builder(Component.text("Done")).build();
        p.showDialog(Dialog.create(d -> d.empty().base(base).type(DialogType.multiAction(buttons, done, 1))));
    }

    private static ActionButton button(String label, int page) {
        return ActionButton.builder(Component.text(label)).width(200)
                .action(DialogAction.staticAction(ClickEvent.runCommand("/shop help " + page))).build();
    }

    private static DialogBody line(String text) {
        TextComponent.Builder out = Component.text();
        String[] parts = text.split("`", -1);
        for (int i = 0; i < parts.length; i++) {
            out.append(Component.text(parts[i], i % 2 == 0 ? NamedTextColor.WHITE : NamedTextColor.YELLOW));
        }
        return DialogBody.plainMessage(out.build(), 320);
    }
}
