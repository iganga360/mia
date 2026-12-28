# Core Algorithms & Mathematical Model

All algorithms in Mia are deterministic, interpretable, and implemented in pure Python with zero black-box magic required for offline verification.

---

## 1. Ebbinghaus Salience Decay & Memory Retrieval

Each episodic memory $e$ stores:
- Base importance $I_e \in [0, 1]$ (boosted by emotional arousal $|A|$, explicit teaching, user correction, or task failure).
- Access/reinforcement count $r_e \ge 0$.
- Age in hours $\Delta t_e = \max(0, t_{\text{now}} - t_e)$.
- Effective stability $S_e = S_0 \cdot (1 + 0.65 \cdot r_e) \cdot (1 + 1.5 \cdot I_e)$, with default base half-life $S_0 = 72$ hours.

**Retention score**:
$$R(e, t_{\text{now}}) = \exp\left(-\frac{\Delta t_e}{S_e}\right)$$

**Hybrid retrieval score** for query $q$ with current user affect $(P_q, A_q, D_q)$:
$$\text{Score}(e, q) = 0.45 \cdot \text{LexicalOverlap}(e, q) + 0.25 \cdot R(e, t_{\text{now}}) + 0.20 \cdot I_e + 0.10 \cdot \text{AffectCongruence}(e, q)$$

During **Sleep Consolidation**, unreinforced low-importance episodes with $R(e, t) < 0.12$ and $I_e < 0.45$ are pruned (just like synaptic pruning during human slow-wave sleep), while high-salience episodes are replayed and reinforced.

---

## 2. Bi-Temporal Semantic Triple Invalidation (Graphiti-inspired)

Every semantic fact is stored as a quadruple with temporal validity:
$$(\text{subject}, \text{predicate}, \text{object}, \text{valid\_from}, \text{valid\_until}, \text{invalidated\_at}, \text{confidence}, \text{source\_episode\_id})$$

When a new fact $(s, p, o_{\text{new}})$ arrives for a **single-valued functional predicate** (e.g., `prefers_language`, `location`, `home_city`, `bedtime`, `active_mode`, `name`, `theme`):
1. If an active triple $(s, p, o_{\text{old}})$ exists with $o_{\text{old}} = o_{\text{new}}$: reinforce confidence via Bayesian-style smoothing:
   $$c' = 1 - (1 - c) \cdot 0.6$$
2. If $o_{\text{old}} \ne o_{\text{new}}$: close the old triple by setting `valid_until = now` and `invalidated_at = now` (preserving historical truth for "where did I live before?" queries), and insert the new active triple.

---

## 3. PAD Emotional State Dynamics

Mia maintains a continuous 3D affective vector:
$$\mathbf{m} = (P, A, D) \in [-1, 1]^3$$
- **Pleasure ($P$)**: valence — negative (frustrated/sad) to positive (joyful/grateful)
- **Arousal ($A$)**: activation — calm/tired to urgent/excited
- **Dominance ($D$)**: control/agency — overwhelmed/helpless to confident/decisive

On each user input with detected affect $\mathbf{u}$ and task outcome delta $\mathbf{o}$:
$$\mathbf{m}_{t+1} = \text{clip}\Big((1 - \alpha - \beta)\,\mathbf{m}_{\text{homeo}} + \alpha\,\mathbf{m}_t + \beta\,\mathbf{u} + \gamma\,\mathbf{o},\; -1,\; 1\Big)$$
with defaults: homeostatic baseline $\mathbf{m}_{\text{homeo}} = (0.25, 0.0, 0.25)$, inertia $\alpha = 0.55$, empathy coupling $\beta = 0.30$, outcome coupling $\gamma = 0.20$.

**Discrete Mood Mapping** (nearest prototype + threshold rules): `calm`, `happy`, `excited`, `curious`, `empathetic`, `focused`, `concerned`, `tired`.

---

## 4. Utility + Confidence + Curiosity Decision Score

Given candidate action/skill plans $\{a_1, \dots, a_k\}$ matching intent $q$:
$$U(a) = 0.40 \cdot \text{Relevance}(a, q) + 0.30 \cdot \text{HistoricalSuccess}(a) + 0.15 \cdot \text{CuriosityBonus}(a) + 0.15 \cdot \text{StageFit}(a) - \lambda_{\text{risk}} \cdot \text{RiskPenalty}(a)$$

where:
- **HistoricalSuccess** uses Laplace-smoothed Beta mean: $\frac{\text{success} + 1}{\text{success} + \text{failure} + 2}$.
- **CuriosityBonus** peaks inside Vygotsky's Zone of Proximal Development (moderate uncertainty $0.3 \le \text{unc} \le 0.7$, scaled by innate `curiosity` drive).
- **RiskPenalty** scales with action tier (`READ_ONLY = 0.0`, `LOW_IMPACT = 0.05`, `SENSITIVE = 0.25`, `CRITICAL = 0.55`).

If best candidate confidence $C^* < \tau_{\text{scaffold}}$ (default `0.45`, tighter for higher risk tiers), Mia activates **ZPD Scaffolding Mode**: instead of acting blindly, she explains what she understands and asks the user to confirm or teach the procedure.

---

## 5. Trajectory-to-Skill Crystallization (Sleep Consolidation)

During offline `consolidate()` ("sleep"):
1. **Replay & Decay**: scan recent episodes; apply Ebbinghaus decay; reinforce repeated or high-emotion traces.
2. **Semantic Extraction**: scan successful episodic metadata (`learned_facts`) and user preference statements to upsert bi-temporal triples.
3. **Pattern Mining**: group successful multi-step tool trajectories by normalized intent signature `(intent_key, tuple_of_(device, action))`.
   - Any trajectory observed $\ge 2$ times with success ratio $\ge 0.75$ (or once if explicitly demonstrated via `mia teach`) is crystallized into a versioned **Procedural Skill** with `verified = True` once $\ge 2$ successful executions occur.
4. **Curriculum Generation**: inspect low-confidence intents, recent failures, and unmet stage promotion criteria to emit the next **ZPD learning goals**.
5. **Developmental Re-evaluation**: recompute stage score and promote Stage $k \to k+1$ when all gates pass.
