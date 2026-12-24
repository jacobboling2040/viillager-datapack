# Bedrock menu Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** a tap-through menu that lets Bedrock players use the commands they are allowed to use.

**Architecture:** one plugin, `BedrockMenu.jar`, sends Cumulus forms through Floodgate and runs the chosen command as
the player with `player.chat("/...")`. Tests swap Floodgate for a stand-in with the same API and the real Cumulus
encoder, so bots named `.Something` can read and answer the same form data a Bedrock client gets.

**Tech Stack:** Java 25, Paper API 26.3, Floodgate/Cumulus, EssentialsX API, the Python bots in `tests/`.

**Spec:** `docs/superpowers/specs/2026-12-24-bedrock-menu-design.md`

## Global Constraints
- No repeating tasks. Form answers are handled on the main thread, and only if the player is still online.
- Floodgate is required; EssentialsX and Priest are optional.

## Review Focus
- The menu was opened, then the player lost permission: the command itself refuses.
- Free text with newlines or spaces: always one command, and a home name is one word.
- The chosen player left: the command says so, nothing breaks.
- A teleport request expired while the menu was open: no error.
- `/menu item` repeated: one book, no free stock to trade.

### Task 1: menu plugin and stand-in
**Files:** create `menu-plugin/{plugin.yml,build.py,src/dev/mobnet/menu/BedrockMenu.java}`,
`tests/fake-floodgate/FakeFloodgate.java`, `tests/test_menu.py`.

**Interfaces:** the stand-in adds `/form <player>` (console: prints the open form as JSON) and
`/answer <json>` (player: answers it). `build.py [--plugins DIR]` finds the Floodgate and EssentialsX jars.

- [x] Write `test_menu.py`: Java is refused; a regular player sees homes, teleport and graves but no Operator, All
  commands or Priest; set/go/delete home; request and accept; graves; priest blesses; operator bans only after
  confirming, searches and runs a command; the book opens the menu and is given once
- [x] Run it, see it fail; implement; run until it prints `all passed`; commit
### Task 2: README section with install steps and the LuckPerms grants; run the existing Paper and priest tests; commit
