package dev.mobnet.feedback;

import java.util.UUID;

/** One report, as it is in reports.json. */
final class Report {
    int id;
    boolean bug; // or else an idea
    String text;
    long time;
    UUID player;
    String name;
    boolean bedrock;
    String held;
    String world;
    double x;
    double y;
    double z;
    /** The GitHub issue's number, 0 until there is one. */
    int issue;
    /** Sent at least once, so there may be an issue even though {@link #issue} is 0. */
    boolean tried;
    boolean closed;
    /** Closed in the game, and GitHub doesn't know yet. */
    boolean tellGitHub;
    /** What the player hears when they are next online, or null. */
    String news;

    /** In the issue but not shown there: finds it back. The time tells apart reports of a server that started over. */
    String marker() {
        return "<!-- server report " + id + "-" + time + " -->";
    }

    String title() {
        String line = text.lines().findFirst().orElse("").strip();
        return line.length() <= 70 ? line : line.substring(0, line.offsetByCodePoints(0, line.codePointCount(0, 69))) + "…";
    }
}
