package dev.mobnet.storage;

import org.bukkit.entity.Player;
import org.geysermc.cumulus.form.CustomForm;
import org.geysermc.floodgate.api.FloodgateApi;

/** The only class that needs Floodgate. */
final class BedrockForms implements Screens {
    private final StoragePlugin plugin;

    BedrockForms(StoragePlugin plugin) {
        this.plugin = plugin;
    }

    boolean isBedrock(Player p) {
        return FloodgateApi.getInstance().isFloodgatePlayer(p.getUniqueId());
    }

    @Override
    public void askSearch(Player p, String current) {
        FloodgateApi.getInstance().sendForm(p.getUniqueId(), CustomForm.builder().title("Search the storage").input("Name", "diamond", current)
                .closedOrInvalidResultHandler(() -> run(p, "storage back"))
                .validResultHandler(answer -> {
                    String typed = answer.asInput(0);
                    run(p, "storage search " + (typed == null ? "" : typed.replaceAll("[\\p{Cntrl}§]+", " ")));
                }));
    }

    /** Answers arrive on a network thread, perhaps after the player has left. */
    private void run(Player p, String command) {
        if (plugin.isEnabled()) {
            plugin.getServer().getScheduler().runTask(plugin, () -> {
                if (p.isOnline()) {
                    p.chat("/" + command.strip()); // the same path as typing it
                }
            });
        }
    }
}
