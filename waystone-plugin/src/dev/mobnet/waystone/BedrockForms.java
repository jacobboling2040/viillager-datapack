package dev.mobnet.waystone;

import java.util.List;
import org.bukkit.entity.Player;
import org.geysermc.cumulus.form.CustomForm;
import org.geysermc.cumulus.form.SimpleForm;
import org.geysermc.floodgate.api.FloodgateApi;

/** The only class that needs Floodgate. */
final class BedrockForms implements Screens {
    private final WaystonePlugin plugin;

    BedrockForms(WaystonePlugin plugin) {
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
                run(p, buttons.get(answer.clickedButtonId()).command());
            }
        });
        FloodgateApi.getInstance().sendForm(p.getUniqueId(), form);
    }

    @Override
    public void ask(Player p, String title, String text, String current, int longest, String command) {
        FloodgateApi.getInstance().sendForm(p.getUniqueId(), CustomForm.builder().title(title).label(text).input("Name", current, current)
                .validResultHandler(answer -> {
                    String typed = answer.asInput(1);
                    run(p, command + " " + (typed == null ? "" : typed.replaceAll("\\p{Cntrl}+", " ")));
                }));
    }

    /** Answers arrive on a network thread, perhaps after the player has left. */
    private void run(Player p, String command) {
        if (plugin.isEnabled()) {
            plugin.getServer().getScheduler().runTask(plugin, () -> {
                if (p.isOnline()) {
                    p.chat("/" + command); // the same path as typing it
                }
            });
        }
    }
}
