package dev.mobnet.fake;

import java.lang.reflect.Proxy;
import java.util.HashMap;
import java.util.Map;
import java.util.UUID;
import org.bukkit.Bukkit;
import org.bukkit.command.Command;
import org.bukkit.command.CommandSender;
import org.bukkit.entity.Player;
import org.bukkit.plugin.java.JavaPlugin;
import org.geysermc.cumulus.form.Form;
import org.geysermc.cumulus.form.impl.FormDefinition;
import org.geysermc.cumulus.form.impl.FormDefinitions;
import org.geysermc.cumulus.form.util.FormBuilder;
import org.geysermc.cumulus.form.util.FormCodec;
import org.geysermc.floodgate.api.FloodgateApi;
import org.geysermc.floodgate.api.InstanceHolder;

/** Stands in for Floodgate in tests: players whose name starts with a dot count as Bedrock players. */
public final class FakeFloodgate extends JavaPlugin {
    private final Map<UUID, Form> open = new HashMap<>();

    @Override
    public void onLoad() {
        FloodgateApi api = (FloodgateApi) Proxy.newProxyInstance(getClassLoader(), new Class<?>[]{FloodgateApi.class}, (self, method, args) ->
                switch (method.getName()) {
                    case "isFloodgatePlayer" -> {
                        Player p = Bukkit.getPlayer((UUID) args[0]);
                        yield p != null && p.getName().startsWith(".");
                    }
                    case "sendForm" -> {
                        open.put((UUID) args[0], args[1] instanceof FormBuilder<?, ?, ?> b ? b.build() : (Form) args[1]);
                        yield true;
                    }
                    default -> throw new UnsupportedOperationException(method.getName());
                });
        InstanceHolder.set(api, null, null, null, null, null, UUID.randomUUID());
    }

    @Override
    public boolean onCommand(CommandSender sender, Command command, String label, String[] args) {
        if (command.getName().equals("form")) {
            if (args.length > 1) { // "form <player> close"
                open.remove(Bukkit.getPlayerExact(args[0]).getUniqueId());
                return true;
            }
            Form form = open.get(Bukkit.getPlayerExact(args[0]).getUniqueId());
            FormCodec<Form, ?> codec = form == null ? null : FormDefinitions.instance().codecFor(form);
            sender.sendMessage(form == null ? "none" : codec.jsonData(form));
            return true;
        }
        Form form = open.remove(((Player) sender).getUniqueId());
        FormDefinition<Form, ?, ?> definition = FormDefinitions.instance().definitionFor(form);
        String answer = String.join(" ", args);
        // the real one answers from a network thread
        Thread.ofPlatform().start(() -> {
            try {
                definition.handleFormResponse(form, answer);
            } catch (Exception e) {
                getSLF4JLogger().error("form answer failed", e);
            }
        });
        return true;
    }
}
