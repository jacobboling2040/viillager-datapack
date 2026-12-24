package dev.mobnet.feedback;

import io.papermc.paper.connection.PlayerGameConnection;
import io.papermc.paper.dialog.Dialog;
import io.papermc.paper.event.player.PlayerCustomClickEvent;
import io.papermc.paper.registry.data.dialog.ActionButton;
import io.papermc.paper.registry.data.dialog.DialogBase;
import io.papermc.paper.registry.data.dialog.action.DialogAction;
import io.papermc.paper.registry.data.dialog.body.DialogBody;
import io.papermc.paper.registry.data.dialog.input.DialogInput;
import io.papermc.paper.registry.data.dialog.input.TextDialogInput;
import io.papermc.paper.registry.data.dialog.type.DialogType;
import java.util.List;
import net.kyori.adventure.key.Key;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.TextComponent;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.entity.Player;
import org.bukkit.event.EventHandler;
import org.bukkit.event.Listener;

final class JavaDialogs implements Screens, Listener {
    private static final Key BUG = Key.key("mobnet", "report_bug");
    private static final Key IDEA = Key.key("mobnet", "report_idea");
    private final FeedbackPlugin plugin;

    JavaDialogs(FeedbackPlugin plugin) {
        this.plugin = plugin;
    }

    @Override
    public void choose(Player p, String title, String text, List<Button> buttons) {
        DialogBase base = DialogBase.builder(Component.text(title)).body(List.of(DialogBody.plainMessage(Component.text(text), 300))).build();
        ActionButton done = ActionButton.builder(Component.text("Done")).build();
        List<ActionButton> actions = buttons.stream().map(b -> ActionButton.builder(label(b.label())).width(300)
                .action(DialogAction.staticAction(ClickEvent.runCommand("/" + b.command()))).build()).toList();
        p.showDialog(Dialog.create(d -> d.empty().base(base)
                .type(actions.isEmpty() ? DialogType.notice(done) : DialogType.multiAction(actions, done, 1))));
    }

    @Override
    public void write(Player p, boolean bug, String title, String text, String current) {
        DialogBase base = DialogBase.builder(Component.text(title)).body(List.of(DialogBody.plainMessage(Component.text(text), 300)))
                .inputs(List.of(DialogInput.text("typed", Component.text("Your report")).labelVisible(false).width(300).initial(current)
                        .maxLength(FeedbackPlugin.LONGEST).multiline(TextDialogInput.MultilineOptions.create(null, 100)).build())).build();
        p.showDialog(Dialog.create(d -> d.empty().base(base).type(DialogType.confirmation(
                // not a command: a line break in one gets the player kicked
                ActionButton.builder(Component.text("Send")).action(DialogAction.customClick(bug ? BUG : IDEA, null)).build(),
                ActionButton.builder(Component.text("Cancel")).build()))));
    }

    /** Runs on a network thread, and anyone can send one at any time. */
    @EventHandler
    public void onSend(PlayerCustomClickEvent event) {
        boolean bug = event.getIdentifier().equals(BUG);
        if ((bug || event.getIdentifier().equals(IDEA)) && event.getCommonConnection() instanceof PlayerGameConnection connection
                && event.getDialogResponseView() != null) {
            String typed = event.getDialogResponseView().getText("typed");
            Player p = connection.getPlayer();
            plugin.later(p, () -> plugin.submit(p, bug, typed == null ? "" : typed));
        }
    }

    private static Component label(String text) {
        String[] lines = text.split("\n", 2);
        TextComponent.Builder out = Component.text().content(lines[0]);
        if (lines.length > 1) {
            out.append(Component.text("  " + lines[1], NamedTextColor.GRAY));
        }
        return out.build();
    }
}
