package dev.mobnet.storage;

import org.bukkit.entity.Player;

/** Asks what to search for, in a Java dialog or a Bedrock form. The answer comes back as a command. */
interface Screens {
    int LONGEST = 40;

    void askSearch(Player p, String current);
}
