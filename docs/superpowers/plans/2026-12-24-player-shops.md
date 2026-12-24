# Player Shops Implementation Plan

**Goal:** chest shops where players trade items for items, with chest screens on Java and native forms on Bedrock.

**Architecture:** one plugin, `Shop.jar`. `Shop.java` holds shops, protection, commands and the Java screen;
`Forms.java` is the only class that touches Floodgate and loads only when it is installed. `shops.yml` holds who sells
what where; goods and payment stay in the chest. A sale is worked out on copies of both inventories, then applied whole.

**Tech Stack:** Java 25, Paper API 26.3, Floodgate/Cumulus, the Python bots in `tests/`.

**Spec:** `docs/superpowers/specs/2026-12-24-player-shops-design.md`

## Global Constraints
- No repeating tasks. Form answers are handled on the main thread, only if the player is online.
- Floodgate is optional (`softdepend`).

## Review Focus
- Price changed while a buyer's screen is open: refused, new price shown.
- Buyer's inventory full, or the chest too full for the payment: nothing moves.
- Shift-clicks and number keys in the shop screen: no item can be taken out.
- Another chest placed beside a shop: does not join it.
- Server restart: shops, floating items and unread sales survive.

### Task 1: the plugin
**Files:** `shop-plugin/{plugin.yml,build.py,src/dev/mobnet/shop/{Shop,Forms}.java}`, `tests/test_shop.py`

- [ ] Write `tests/test_shop.py`: create and its refusals, buy and its refusals, screen theft, protection (open, break,
  explosion, hopper, joining chest, ship), special items, offline sales message, restart, list, Bedrock forms
- [ ] Implement until it prints `all passed`
### Task 2: README section; run the priest and pack tests again
