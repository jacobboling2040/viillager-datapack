package dev.mobnet.feedback;

import java.util.List;
import org.bukkit.entity.Player;
import org.geysermc.cumulus.form.CustomForm;
import org.geysermc.cumulus.form.SimpleForm;
import org.geysermc.floodgate.api.FloodgateApi;

/** The only class that needs Floodgate. */
final class BedrockForms implements Screens {
    private final FeedbackPlugin plugin;

    BedrockForms(FeedbackPlugin plugin) {
        this.plugin = plugin;
    }

    boolean isBedrock(Player p) {
        return FloodgateApi.getInstance().isFloodgatePlayer(p.getUniqueId());
    }

    @Override
    public void choose(Player p, String title, String text, List<Button> buttons) {
        SimpleForm.Builder form = SimpleForm.builder().title(title).content(text);
        buttons.forEach(b -> form.button(b.label()));
        form.button("Done");
        form.validResultHandler(answer -> {
            if (answer.clickedButtonId() < buttons.size()) {
                plugin.later(p, () -> p.chat("/" + buttons.get(answer.clickedButtonId()).command())); // the same path as typing it
            }
        });
        FloodgateApi.getInstance().sendForm(p.getUniqueId(), form);
    }

    @Override
    public void write(Player p, boolean bug, String title, String text, String current) {
        FloodgateApi.getInstance().sendForm(p.getUniqueId(), CustomForm.builder().title(title).label(text).input("Your report", "Type here", current)
                .validResultHandler(answer -> {
                    String typed = answer.asInput(1);
                    plugin.later(p, () -> plugin.submit(p, bug, typed == null ? "" : typed));
                }));
    }
}
