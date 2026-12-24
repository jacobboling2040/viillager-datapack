# Shop guide: design

**Why:** players should be able to buy and sell without asking the operator how. The Bedrock menu did not mention shops,
and Java players who typed `/shop` got three lines of chat.

**What players see**
- Bedrock: `Shops` in `/menu`, and `How shops work` in the `/shop` menu.
- Java: `/shop` opens the guide in one of the game's own dialog windows.
- Both: `/shop help` opens the guide; `/shop help 2` opens page 2.
- Five short pages: buying, making a shop, looking after it, finding shops, rules and problems. The steps differ between
  Java and Bedrock, because the controls do.
- One chat message pointing to the guide, the first time each player joins. Java players can click it.

**Non-goals:** opening the guide without being asked; translations.

**Approaches**
1. A window that opens on the first join: nobody misses it, but the menu's design ruled out unasked pop-ups.
2. *Picked:* a button plus one chat message.
3. A written book for each player: takes an inventory slot and gets lost.

**Builder's calls**
- The guide lives in the Shop plugin, so it works without the menu plugin. The menu button only runs `/shop`.
- "Has been told" is stored on the player, so there is no new file.
