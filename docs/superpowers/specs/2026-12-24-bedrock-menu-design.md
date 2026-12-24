# Bedrock menu: design

**Why:** typing commands on a phone or controller is painful. Bedrock players should reach them by tapping.

**Goals**
- Regular Bedrock players: homes (go, set, delete), teleporting to a player, answering teleport requests, finding graves.
- The priest: every priest command. Operators: common admin commands plus a searchable list of every command.
- A button shows only if the player may use it. Commands run as the player through the normal chat path, so
  permissions, jails and cooldowns still apply. The menu never grants anything.

**Non-goals:** menus for Java players; a full command list for regular players; pop-ups the player did not ask for.

**Constraints:** Paper 26.3 with Floodgate, EssentialsX and LuckPerms on a Raspberry Pi: no per-tick work.

**Approaches**
1. Only this project's commands: simple, but regular players would see one button.
2. *Picked:* everything the player may run, with admin commands kept to operators ("not ban and clear inventory,
   leave that for me").

It is a plugin because a datapack cannot see EssentialsX commands, homes or permissions.

**Opening it:** `/menu`, or right-click with the Menu book from `/menu item` (one per player; a knowledge book, because
no recipe or villager takes one). Java players are told it is for Bedrock.

**Builder's calls**
- Operator means the permission `bedrockmenu.admin` (operators by default).
- Teleporting sends a request (`/tpa`, `/tpahere`); operators also get an instant teleport.
- Ban, kick, clear inventory, deleting or replacing a home, and risky commands from the full list ask first.
