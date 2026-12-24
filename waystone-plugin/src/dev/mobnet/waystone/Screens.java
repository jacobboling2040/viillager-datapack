package dev.mobnet.waystone;

import java.util.List;
import org.bukkit.entity.Player;

/** The two things a screen can be, in Java dialogs or in Bedrock forms. Every choice ends in a command. */
interface Screens {
    /** A second line of the label, after a line break, is shown smaller or greyer. */
    record Button(String label, String command) {
    }

    void choose(Player p, String title, String text, List<Button> buttons);

    /** Runs the command with what was typed after it. */
    void ask(Player p, String title, String text, String current, int longest, String command);
}
