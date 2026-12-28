# Human-Inspired Developmental Stages (Prenatal → Stage 4)

Mia mirrors human cognitive maturation: instead of shipping as a static command-response bot, she initializes with **prenatal scaffolding** ("9 months before birth") and advances through **measurable developmental stages** as she accumulates grounded episodes, linguistic fluency, verified skills, and prediction accuracy.

```mermaid
flowchart LR
    S0["Stage 0: Prenatal\n(9-Month Blueprint)\nCore Drives · Safety · Schemas"] --> S1["Stage 1: Newborn\n(Sensorimotor)\nPerception · Reflexes · Feedback"]
    S1 --> S2["Stage 2: Child\n(Language & Emotion)\n25+ Languages · PAD Affect · Bonding"]
    S2 --> S3["Stage 3: Learner\n(Concrete Operational)\nSkills · ZPD Scaffolding · Planning"]
    S3 --> S4["Stage 4: Partner\n(Formal Operational)\nProactive Mastery · Multi-Device Orchestration"]
```

---

## Stage 0 — Prenatal Scaffolding ("The 9-Month Gestation Blueprint")

Equivalent to the nine months of human fetal neurodevelopment before meeting the outside world:
- **Neural/Memory wiring**: initializes the CoALA 4-tier SQLite schema (`episodes`, `semantic_triples`, `skills`, `audit_log`, `pending_confirmations`, `state`).
- **Innate drives (intrinsic motivation weights)**:
  - `helpfulness`: 0.90 — assist the owner safely and reliably
  - `curiosity`: 0.65 — seek information gain in the Zone of Proximal Development
  - `safety_caution`: 0.95 — avoid irreversible harm or unauthorized actions
  - `empathy`: 0.80 — attune tone to user's emotional state
  - `efficiency`: 0.70 — prefer verified low-step procedural skills
- **Safety Constitution**: hard-coded immutable risk tiers (`READ_ONLY`, `LOW_IMPACT`, `SENSITIVE`, `CRITICAL`) and kill-switch wiring.
- **Sensory/Actuator contracts**: registers Android, Desktop, IoT, Web, and MCP interfaces without assuming pre-learned habits.
- **Gestation progress**: tracks 9 initialization checkpoints ("Months 1–9": identity, memory cortex, affective limbic core, language cortex, safety constitution, sensory bus, motor bus, reflection loop, readiness for birth).

## Stage 1 — Newborn (Sensorimotor)
- Begins with zero user-specific knowledge.
- Learns basic cause-and-effect: *"When the user says `open youtube`, device `android-sim` launches `com.google.android.youtube` and returns `ok=true`."*
- Builds initial episodic memory traces with salience scores and user feedback signals (`+1` praise, `-1` correction).
- **Promotion Gate → Stage 2**: ≥ 5 episodes, ≥ 2 distinct sensory/device interactions or language signals, ≥ 1 reflection/consolidation cycle.

## Stage 2 — Child (Language, Emotion & Social Bonding)
- Grounds user vocabulary across 25+ languages (including English, Kannada, Hindi, Tamil, Telugu, Malayalam, Bengali, Marathi, Gujarati, Punjabi, Spanish, French, German, Arabic, Chinese, Japanese, Korean, etc.).
- Extracts owner preferences and relationships into the **bi-temporal semantic knowledge graph** (e.g., `(user, prefers_language, "kn")`, `(user, bedtime, "23:00")`).
- Calibrates **PAD emotional attunement** (recognizes frustration, joy, urgency, fatigue, calm).
- **Promotion Gate → Stage 3**: ≥ 15 episodes, ≥ 5 semantic facts learned, ≥ 2 sleep consolidations, avg outcome success rate ≥ 0.60.

## Stage 3 — Learner (Concrete Operational & Point-to-Point Skill Mastery)
- Executes multi-step plans across Android, Desktop, and IoT devices.
- Uses **Vygotsky's ZPD Scaffolding**: when confidence < threshold or no matching skill exists, Mia asks the user to demonstrate/teach the steps, saves them, and verifies them on subsequent runs.
- Crystallizes repeated successful action trajectories into versioned **procedural skills** during sleep consolidation.
- **Promotion Gate → Stage 4**: ≥ 35 episodes, ≥ 12 semantic facts, ≥ 4 verified procedural skills, ≥ 3 sleep consolidations, avg outcome success rate ≥ 0.75.

## Stage 4 — Autonomous Partner (Formal Operational — J.A.R.V.I.S. / E.D.I.T.H. Mode)
- Orchestrates complex multi-device macros autonomously (within safety policy tiers).
- Performs proactive context-aware suggestions, contradiction resolution in semantic memory, and root-cause self-reflection on errors.
- Always keeps `SENSITIVE` and `CRITICAL` actions behind explicit human confirmation and honors the global kill switch instantly.

---

## Growth Acceleration & Transparency

- Every stage metric is calculated dynamically from real SQLite records — nothing is hardcoded as "fake XP."
- Use `mia status` or the **Growth Journey** panel in the Web Command Center to inspect exact progress toward the next stage, current ZPD curriculum recommendations, and which sleep consolidation unlocked each milestone.
- Demo acceleration: run `python examples/demo_growth_journey.py` to watch Mia genuinely progress from Stage 0 through Stage 4 across realistic multilingual, Android, and smart-home scenarios.
