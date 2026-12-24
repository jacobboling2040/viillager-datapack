# Player shops: design

**Why:** let players on the server buy from and sell to each other, including while the seller is offline.
(The owner approved the behaviour below on 2026-12-24 and added "GUI support for Bedrock players".)

**Goals**
- `/shop create <amount> <price> [currency]`, looking at a chest and holding the item, sells `amount` of exactly that
  item for `price` of the currency (emeralds by default).
- The item floats above the chest with seller, price and stock, or "Sold out".
- Buyers right-click for a small screen and click to buy. If they can't pay or have no room, nothing is taken.
- Payment goes into the shop's chest. The owner right-clicks it to restock and collect, and is told at the next login
  what sold.
- Only the owner can open or break it. Explosions, hoppers and flying ships can't empty or move it. Operators can
  remove any shop.
- Guns, full Mob Nets and enchanted gear sell exactly as they are.
- `/shop list` shows what is for sale and where.
- Bedrock players get native forms for all of it: buying, creating, their own shop, and the list.

**Non-goals:** dollar balances, a shop run by the server, buying from a distance, shops that buy items.

**Constraints:** Paper 26.3, Geyser/Floodgate, EssentialsX, a Raspberry Pi: no repeating tasks. No resource pack
needed. Works without Floodgate installed.

**Approaches**
1. *Picked:* items for items, goods and payment kept in the real chest. A crash can't copy or lose goods, because they
   are saved with the world like any chest.
2. EssentialsX dollars and sign shops: already there, but nobody has dollars, and it has no Bedrock forms.
3. One server shop: easy to farm with villagers that restock every 5 minutes.

**Builder's calls**
- A new shop needs an empty single chest or trapped chest, so nobody can lock others out of a chest that is in use.
  Shops can't be double chests, and a chest placed beside one can't join it.
- Running `/shop create` again on your own shop changes its item or price.
- Only plain items count as payment: a renamed emerald, a Mob Net or a Trade Ledger does not.
- Hoppers can't fill a shop either. Copper golems leave shops alone.
- A chest that is part of a ghast ship can't become a shop.
- If the price changes while a buyer has the screen open, the purchase is refused and the new price is shown.
