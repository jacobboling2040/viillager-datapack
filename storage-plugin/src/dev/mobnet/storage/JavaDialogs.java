package dev.mobnet.storage;

import io.papermc.paper.dialog.Dialog;
import io.papermc.paper.registry.data.dialog.ActionButton;
import io.papermc.paper.registry.data.dialog.DialogBase;
import io.papermc.paper.registry.data.dialog.action.DialogAction;
import io.papermc.paper.registry.data.dialog.input.DialogInput;
import io.papermc.paper.registry.data.dialog.type.DialogType;
import java.util.List;
import net.kyori.adventure.text.Component;
import net.kyori.adventure.text.event.ClickEvent;
import org.bukkit.entity.Player;

final class JavaDialogs implements Screens {
    @Override
    public void askSearch(Player p, String current) {
        DialogBase base = DialogBase.builder(Component.text("Search the storage"))
                .inputs(List.of(DialogInput.text("typed", Component.text("Name")).initial(current).maxLength(LONGEST).build())).build();
        p.showDialog(Dialog.create(d -> d.empty().base(base).type(DialogType.confirmation(
                ActionButton.builder(Component.text("Search")).action(DialogAction.commandTemplate("/storage search $(typed)")).build(),
                ActionButton.builder(Component.text("Cancel")).action(DialogAction.staticAction(ClickEvent.runCommand("/storage back"))).build()))));
    }
}
