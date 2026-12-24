package dev.mobnet.feedback;

import java.util.List;
import org.bukkit.entity.Player;

/** The two things a screen can be, in Java dialogs or in Bedrock forms. */
interface Screens {
    /** A second line of the label, after a line break, is shown smaller or greyer. */
    record Button(String label, String command) {
    }

    void choose(Player p, String title, String text, List<Button> buttons);

    /** Asks for the text of a bug report or an idea, which goes to {@link FeedbackPlugin#submit}. */
    void write(Player p, boolean bug, String title, String text, String current);
}
