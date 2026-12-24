# In-game bug reports and feature requests

**Why:** the owner hears about problems and ideas without being online, from Java and Bedrock players alike.

**Approach (owner's choice):** every report becomes a GitHub issue on this repo. Rejected: an in-game list only (easy to
forget), a Discord webhook (easy to notice, hard to track).

**What players see:** `/report`, or a button in the Bedrock `/menu`: "Something's broken" or "I have an idea", then a text
box. They get a report number, and a message when it is closed (at once, or the next time they join).

**What the owner sees:** issues labelled `bug` or `enhancement`. `/reports` in the game lists the open ones, teleports to
where each was made and closes it, on GitHub too. Closing the issue on GitHub closes the report.

**Rules**
- The repo is public: the player's name, the coordinates and other plugins stay on the server. The form says the text is public.
- Player text can't mention people or add formatting on GitHub: it goes in a code block.
- Every report is saved on the server before it is sent. Without a connection or a token it waits. A report whose answer got
  lost is looked up by its hidden marker first, so it is never posted twice.
- One report every 2 minutes and 10 a day per player.
- The token can only touch this repo's issues. It has its own file, `plugins/Feedback/token.txt`, and is never logged.

**Not included:** screenshots, comments back and forth, voting.
