package dev.mobnet.waystone;

import io.papermc.paper.dialog.Dialog;
import io.papermc.paper.registry.data.dialog.ActionButton;
import io.papermc.paper.registry.data.dialog.DialogBase;
import io.papermc.paper.registry.data.dialog.action.DialogAction;
import io.papermc.paper.registry.data.dialog.body.DialogBody;
import io.papermc.paper.registry.data.dialog.input.DialogInput;
import io.papermc.paper.registry.data.dialog.type.DialogType;
import java.util.List;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.TextComponent;
import net.kyori.adventure.text.event.ClickEvent;
import net.kyori.adventure.text.format.NamedTextColor;
import org.bukkit.entity.Player;

final class JavaDialogs implements Screens {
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
    public void ask(Player p, String title, String text, String current, int longest, String command) {
        DialogBase base = DialogBase.builder(Component.text(title))
                .body(List.of(DialogBody.plainMessage(Component.text(text), 300)))
                .inputs(List.of(DialogInput.text("typed", Component.text("Name")).initial(current).maxLength(longest).build())).build();
        p.showDialog(Dialog.create(d -> d.empty().base(base).type(DialogType.confirmation(
                ActionButton.builder(Component.text("Save")).action(DialogAction.commandTemplate("/" + command + " $(typed)")).build(),
                ActionButton.builder(Component.text("Cancel")).build()))));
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
