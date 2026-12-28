# Safety, Capability Gates, Limitations & Rulesets

## Infrastructure & Authority Requirements

Capabilities that require external systems, permissions, or human authority:

| Capability | Requirement |
| --- | --- |
| Camera feeds and vision infrastructure | Requires live camera streams and vision infrastructure |
| Industrial machine control | PLC, SCADA and safety systems |
| Unattended phone automation | Supported mobile automation software |
| Guaranteed 24/7 autonomous operations | Reliable hosting and monitoring infrastructure |
| Live GPS workforce tracking | GPS application and location permissions |
| Automatic bank transfers | Authorised banking integration |
| Production machine scheduling | MES/ERP and live production data |
| Fully autonomous legal approval | Qualified human authority |
| Guaranteed error-free decisions | Human verification and quality controls |

## System Limitations

| Area | Reality |
| --- | --- |
| Unlimited memory | Memory and context have limits |
| Autonomous decision-making | Important decisions may require approval |
| Access to private accounts | Requires connection and permissions |
| Guaranteed video rendering | Depends on available video-generation tools |
| Direct phone control | Cannot freely control every Android application |
| Guaranteed delivery | Cannot guarantee that external systems accept an action |
| Self-improvement | Cannot independently rewrite its underlying model |
| Unlimited multi-agent teams | Coordination depends on available tools and infrastructure |

## Agent Safety (4-Tier Policy Gate)

- **READ_ONLY**, **LOW_IMPACT**, **SENSITIVE** (confirm), **CRITICAL** (confirm), plus instant **Global Kill Switch**.

## GitHub Repository Rulesets

- **`Protect main`** ([`#30684022`](https://github.com/iganga360/mia/rules/30684022)) — blocks delete & force-push, linear history, PR review + resolved threads, required checks (`web-syntax`, `android`).
- **`Protect release tags`** ([`#30684038`](https://github.com/iganga360/mia/rules/30684038)) — protects `refs/tags/v*`.
