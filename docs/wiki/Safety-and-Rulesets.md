# Safety, Privacy & Branch Rulesets

## Agent Safety (4-Tier Policy Gate)

- **READ_ONLY** (battery, device list): executes immediately
- **LOW_IMPACT** (lights, volume, open app): executes immediately unless kill switch is active
- **SENSITIVE** (messages): requires explicit human confirmation ticket
- **CRITICAL** (payments, door unlocks, deletes): always requires explicit human confirmation ticket
- **Global Kill Switch**: pauses all device actuations instantly (`mia kill` / `POST /api/safety/kill` / HUD button)

## GitHub Repository Rulesets

Active rulesets on [`iganga360/mia`](https://github.com/iganga360/mia):

| Ruleset | ID | Target | Key Protections |
| --- | --- | --- | --- |
| **Protect main** | [`30684022`](https://github.com/iganga360/mia/rules/30684022) | `~DEFAULT_BRANCH` (`main`) | Block delete & force-push, linear history (squash/rebase only), PR required (1 review + resolved threads, admin bypass `pull_request`), strict required checks (`web-syntax`, `android`) |
| **Protect release tags** | [`30684038`](https://github.com/iganga360/mia/rules/30684038) | `refs/tags/v*` | Block deletion, force-updates, and moves (zero bypass) |

> **Note**: Once PR #3 (`feat/v1.2.0-universal-devices`) merges and updates CI from `python` to the `python (3.11)` / `python (3.12)` matrix, add both matrix checks to **Protect main**.
