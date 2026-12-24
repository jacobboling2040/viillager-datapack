package dev.mobnet.feedback;

import com.google.gson.JsonArray;
import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.Duration;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import java.util.function.Consumer;
import java.util.regex.Matcher;
import java.util.regex.Pattern;

/** Keeps GitHub up to date with the reports, one request at a time. Everything here runs on the main thread, except the waiting. */
final class GitHub {
    private static final Pattern BACKTICKS = Pattern.compile("`+");

    private final FeedbackPlugin plugin;
    private final HttpClient http = HttpClient.newBuilder().connectTimeout(Duration.ofSeconds(15)).build();
    private final String issues;
    private final long checkEvery;
    private final long firstWait;
    private final Set<Integer> refused = new HashSet<>(); // reports GitHub won't take; tried again after a restart
    private boolean busy;
    private boolean complained;
    private int failures;
    private long notBefore;
    private long nextCheck;

    GitHub(FeedbackPlugin plugin) {
        this.plugin = plugin;
        issues = plugin.getConfig().getString("api") + "/repos/" + plugin.getConfig().getString("repository") + "/issues";
        checkEvery = Math.max(1, plugin.getConfig().getLong("check-minutes", 10)) * 60_000;
        firstWait = Math.max(1, plugin.getConfig().getLong("retry-seconds", 60)) * 1000;
    }

    void stop() {
        http.shutdownNow();
    }

    /** Does the next thing there is to do, if any. Called every few seconds, and after each success. */
    void sync() {
        long now = System.currentTimeMillis();
        if (busy || now < notBefore) {
            return;
        }
        List<Report> reports = plugin.reports();
        Report close = reports.stream().filter(r -> r.tellGitHub && r.issue != 0).findFirst().orElse(null);
        // a closed one still has to be found if it may have got through
        Report send = reports.stream().filter(r -> r.issue == 0 && (!r.closed || r.tellGitHub && r.tried) && !refused.contains(r.id)).findFirst().orElse(null);
        boolean check = now >= nextCheck && reports.stream().anyMatch(r -> r.issue != 0 && !r.closed);
        if (close == null && send == null && !check) {
            return;
        }
        String token = token();
        if (token == null) {
            return;
        }
        if (close != null) {
            JsonObject body = new JsonObject();
            body.addProperty("state", "closed");
            request(token, "PATCH", issues + "/" + close.issue, body, answer -> {
                if (answer.statusCode() == 200 || answer.statusCode() == 404 || answer.statusCode() == 410) { // or it was deleted
                    close.tellGitHub = false;
                    plugin.save();
                    return true;
                }
                return false;
            });
        } else if (send != null && send.tried) {
            request(token, "GET", issues + "?state=all&sort=created&direction=desc&per_page=100", null, answer -> {
                if (answer.statusCode() != 200) {
                    return false;
                }
                for (JsonElement e : JsonParser.parseString(answer.body()).getAsJsonArray()) {
                    JsonElement text = e.getAsJsonObject().get("body");
                    if (text != null && !text.isJsonNull() && text.getAsString().contains(send.marker())) {
                        send.issue = e.getAsJsonObject().get("number").getAsInt();
                    }
                }
                if (send.issue == 0) {
                    send.tried = false; // it never arrived
                    send.tellGitHub = false;
                }
                plugin.save();
                return true;
            });
        } else if (send != null) {
            send.tried = true;
            plugin.save();
            request(token, "POST", issues, issue(send), answer -> {
                if (answer.statusCode() == 201) {
                    send.issue = JsonParser.parseString(answer.body()).getAsJsonObject().get("number").getAsInt();
                    plugin.save();
                    return true;
                }
                if (answer.statusCode() / 100 == 4) { // a clear no: there is no issue
                    send.tried = false;
                    plugin.save();
                }
                if (answer.statusCode() == 422) {
                    refused.add(send.id);
                }
                return false;
            });
        } else {
            nextCheck = now + checkEvery;
            request(token, "GET", issues + "?state=closed&sort=updated&direction=desc&per_page=100", null, answer -> {
                if (answer.statusCode() != 200) {
                    return false;
                }
                JsonArray closed = JsonParser.parseString(answer.body()).getAsJsonArray();
                for (JsonElement e : closed) {
                    JsonObject issue = e.getAsJsonObject();
                    int number = issue.get("number").getAsInt();
                    boolean declined = issue.has("state_reason") && !issue.get("state_reason").isJsonNull()
                            && !issue.get("state_reason").getAsString().equals("completed");
                    reports.stream().filter(r -> r.issue == number && !r.closed).findFirst().ifPresent(r -> plugin.close(r, !declined));
                }
                return true;
            });
        }
    }

    /** What everyone on the internet can read: nothing about who or where. */
    private JsonObject issue(Report r) {
        Matcher m = BACKTICKS.matcher(r.text);
        int longest = 2;
        while (m.find()) {
            longest = Math.max(longest, m.end() - m.start());
        }
        String fence = "`".repeat(longest + 1); // in a code block, nothing is a mention, a link or a picture
        JsonObject body = new JsonObject();
        body.addProperty("title", r.title());
        body.addProperty("body", fence + "text\n" + r.text + "\n" + fence + "\n\n"
                + "- **Plays on:** " + (r.bedrock ? "Bedrock" : "Java") + "\n"
                + "- **Dimension:** `" + r.world + "`\n"
                + "- **Holding:** `" + r.held + "`\n"
                + "- **Server:** Paper " + plugin.getServer().getMinecraftVersion() + ", " + plugin.ours() + "\n\n"
                + "Sent from the game. `/reports " + r.id + "` on the server shows who and where.\n" + r.marker());
        JsonArray labels = new JsonArray();
        labels.add(r.bug ? "bug" : "enhancement");
        body.add("labels", labels);
        return body;
    }

    /** The handler says whether it worked; if not, there is a pause before the next request. */
    private void request(String token, String method, String url, JsonObject body, java.util.function.Predicate<HttpResponse<String>> handler) {
        HttpRequest request;
        try {
            request = HttpRequest.newBuilder(URI.create(url)).timeout(Duration.ofSeconds(30))
                    .header("Accept", "application/vnd.github+json").header("X-GitHub-Api-Version", "2022-11-28")
                    .header("User-Agent", "minecraft-feedback-plugin").header("Authorization", "Bearer " + token)
                    .method(method, body == null ? HttpRequest.BodyPublishers.noBody() : HttpRequest.BodyPublishers.ofString(body.toString())).build();
        } catch (IllegalArgumentException e) { // without its text, which can have the token in it
            failed("the token, repository or api setting is not usable");
            return;
        }
        busy = true;
        http.sendAsync(request, HttpResponse.BodyHandlers.ofString()).whenComplete((answer, error) -> onMain(done -> {
            busy = false;
            if (error != null) {
                failed("no answer (" + (error.getCause() == null ? error : error.getCause()).getClass().getSimpleName() + ")");
                return;
            }
            boolean ok;
            try {
                ok = handler.test(answer);
            } catch (RuntimeException e) { // not the JSON it should be
                failed("an answer that makes no sense");
                return;
            }
            if (ok) {
                failures = 0;
                complained = false;
                sync();
            } else {
                failed(answer.statusCode() + switch (answer.statusCode()) {
                    case 401 -> ", the token is wrong or has expired";
                    case 403, 429 -> ", the token may not write issues, or there were too many requests";
                    case 404, 410 -> ", the repository doesn't exist, has no issues, or the token can't see it";
                    default -> "";
                });
            }
        }));
    }

    private void onMain(Consumer<Void> what) {
        if (plugin.isEnabled()) {
            plugin.getServer().getScheduler().runTask(plugin, () -> what.accept(null));
        }
    }

    private void failed(String why) {
        notBefore = System.currentTimeMillis() + Math.min(firstWait << Math.min(failures++, 10), 3_600_000);
        if (!complained) {
            complained = true;
            plugin.getLogger().warning("GitHub: " + why + ". Reports are kept here and sent later.");
        }
    }

    /** Read again each time, so that a new one works without a restart. */
    private String token() {
        Path file = plugin.getDataFolder().toPath().resolve("token.txt");
        String token = "";
        try {
            token = Files.exists(file) ? Files.readString(file).strip() : "";
        } catch (IOException e) {
            token = "";
        }
        if (token.isEmpty()) {
            if (!complained) {
                complained = true;
                plugin.getLogger().warning("There is no GitHub token in plugins/Feedback/token.txt. Reports are kept here until there is.");
            }
            return null;
        }
        return token;
    }
}
