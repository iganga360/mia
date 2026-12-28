(() => {
  const prefersReduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (!prefersReduced) {
    document.body.classList.add("js-motion");
  }

  // 1. WCAG 2.2.2 Pause / Play Motion toggle (no aria-pressed because label changes)
  const motionBtn = document.getElementById("motionToggleBtn");
  let paused = false;
  motionBtn.addEventListener("click", () => {
    paused = !paused;
    document.body.classList.toggle("motion-paused", paused);
    motionBtn.textContent = paused ? "Play Motion" : "Pause Motion";
  });

  // 2. Fallback scroll progress bar when native animation-timeline: scroll() is unsupported
  if (!CSS.supports("animation-timeline", "scroll()") && !prefersReduced) {
    const bar = document.getElementById("scroll-progress");
    const updateProgress = () => {
      if (paused) return;
      const scrollable = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
      bar.style.transform = `scaleX(${Math.min(1, Math.max(0, window.scrollY / scrollable))})`;
    };
    window.addEventListener("scroll", updateProgress, { passive: true });
    updateProgress();
  }

  // 3. Fallback parallax when native view-timeline/animation-range is unsupported
  if (!CSS.supports("(animation-timeline: view()) and (animation-range: entry)") && !prefersReduced) {
    const layers = document.querySelectorAll(".parallax-layer");
    const updateParallax = () => {
      if (paused) return;
      const y = window.scrollY;
      if (y > window.innerHeight * 1.4) return;
      layers.forEach((el) => {
        const depth = Number(el.dataset.depth || 0);
        el.style.transform = `translateY(${(-y * depth).toFixed(1)}px)`;
      });
    };
    window.addEventListener("scroll", updateParallax, { passive: true });
    updateParallax();
  }

  // 4. Reveal-on-scroll IntersectionObserver
  const reveals = document.querySelectorAll(".reveal");
  if (!prefersReduced && "IntersectionObserver" in window) {
    const revealObs = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("is-visible");
            revealObs.unobserve(entry.target);
          }
        });
      },
      { threshold: 0.14 },
    );
    reveals.forEach((el) => revealObs.observe(el));
  } else {
    reveals.forEach((el) => el.classList.add("is-visible"));
  }

  // 5. Sticky Scrollytelling Developmental Stage Dial (Stages 0 -> 4)
  const stageData = [
    { idx: "00", name: "Prenatal", pct: "20%", caption: "9-month gestation blueprint: core drives, memory cortex, and immutable safety constitution." },
    { idx: "01", name: "Newborn", pct: "40%", caption: "Sensorimotor reflexes: reads devices, logs episodes, and learns from direct feedback." },
    { idx: "02", name: "Child", pct: "60%", caption: "25+ languages, continuous PAD emotion attunement, and bi-temporal user preferences." },
    { idx: "03", name: "Learner", pct: "80%", caption: "Vygotsky ZPD scaffolding asks when unsure and crystallizes skills during sleep." },
    { idx: "04", name: "Partner", pct: "100%", caption: "Autonomous multi-device mastery with explicit human confirmation on high-risk actions." },
  ];

  const activateStage = (stageNum) => {
    const info = stageData[stageNum] || stageData[0];
    document.getElementById("dialIndex").textContent = info.idx;
    document.getElementById("dialName").textContent = info.name;
    document.getElementById("dialCaption").textContent = info.caption;
    document.getElementById("stageRing").style.setProperty("--dial-pct", info.pct);
    document.querySelectorAll("#stageIndexList li").forEach((li) => {
      li.classList.toggle("is-active", Number(li.dataset.stage) === stageNum);
    });
  };

  if ("IntersectionObserver" in window) {
    const stageObs = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            activateStage(Number(entry.target.dataset.stage));
          }
        });
      },
      { rootMargin: "-35% 0px -45% 0px", threshold: 0.05 },
    );
    document.querySelectorAll(".stage-chapter").forEach((ch) => stageObs.observe(ch));
  }
  activateStage(0);

  // 6. Interactive CoALA 4-Tier Memory tabs
  const memContent = {
    working: {
      heading: "Working Memory",
      desc: "Fixed-capacity FIFO + salience attention buffer holding the active turn context, live Android telemetry, and recalled traces ready for decision scoring.",
      formula: "capacity = 12 slots · ranked by salience ∈ [0, 1]",
    },
    episodic: {
      heading: "Episodic Memory + Ebbinghaus Decay",
      desc: "Timestamped lived experiences enriched with emotion, actions, outcome, and reflection notes. Retention decays smoothly unless reinforced or high-salience.",
      formula: "R(e, t) = exp(−Δt / (S₀ · (1 + 0.65·r) · (1 + 1.5·I)))",
    },
    semantic: {
      heading: "Bi-Temporal Semantic Knowledge Graph",
      desc: "Zep/Graphiti-inspired triples tracking valid_from, valid_until, and invalidated_at. Moving from Bengaluru to Mysuru preserves history instead of overwriting truth.",
      formula: "(user, home_city, Mysuru) supersedes Bengaluru · history preserved",
    },
    procedural: {
      heading: "Procedural Skills Library",
      desc: "Versioned multi-step routines learned via user teaching (ZPD) or auto-crystallized during sleep consolidation from repeated successful trajectories.",
      formula: "success_rate = (success + 1) / (success + failure + 2)",
    },
  };

  document.querySelectorAll(".mem-tab").forEach((btn) => {
    btn.addEventListener("click", () => {
      document.querySelectorAll(".mem-tab").forEach((b) => {
        b.classList.remove("is-active");
        b.setAttribute("aria-selected", "false");
      });
      btn.classList.add("is-active");
      btn.setAttribute("aria-selected", "true");
      const item = memContent[btn.dataset.mem];
      document.getElementById("memHeading").textContent = item.heading;
      document.getElementById("memDesc").textContent = item.desc;
      document.getElementById("memFormula").textContent = item.formula;
    });
  });

  // 7. Sleep Consolidation interactive preview
  let sleepCycle = 0;
  const sleepSamples = [
    ["Reviewed 10 episodes chronologically", "Extracted 6 semantic facts (name, home_city, bedtime, language)", "Promoted Stage 1 Newborn → Stage 2 Child"],
    ["Reviewed 24 episodes · pruned 2 low-salience chatter logs", "Crystallized skill: auto_iot_light_set_light", "Promoted Stage 2 Child → Stage 3 Learner"],
    ["Reviewed 42 episodes · reinforced 5 high-emotion memories", "Updated bi-temporal fact: home_city → Mysuru (Bengaluru archived)", "Promoted Stage 3 Learner → Stage 4 Autonomous Partner"],
  ];
  document.getElementById("runSleepSimBtn").addEventListener("click", () => {
    const log = document.getElementById("sleepLog");
    const lines = sleepSamples[sleepCycle % sleepSamples.length];
    sleepCycle += 1;
    log.replaceChildren();
    const head = document.createElement("p");
    head.textContent = `> Sleep Cycle #${sleepCycle} started...`;
    log.appendChild(head);
    lines.forEach((line, idx) => {
      const p = document.createElement("p");
      if (idx === lines.length - 1) p.className = "ok";
      p.textContent = `  ✓ ${line}`;
      log.appendChild(p);
    });
  });

  // 8. Interactive Multilingual & PAD Affect Demo
  const langSamples = {
    kn: {
      user: "“ನಮಸ್ಕಾರ ಮಿಯಾ, ನನಗೆ ಕನ್ನಡ ತುಂಬಾ ಇಷ್ಟ 😊”",
      mia: "ನಮಸ್ಕಾರ! ನಾನು ಮಿಯಾ, ನಿಮ್ಮ ಜೊತೆಗೆ ಬೆಳೆಯುವ AI ಸಹಾಯಕಿ. (Stage: Child, mood: happy)",
      p: 0.72, a: 0.30, d: 0.32,
    },
    hi: {
      user: "“नमस्ते मिया! आज बहुत अच्छा दिन है 🎉”",
      mia: "नमस्ते! मैं मिया हूँ, आपकी सीखने और बढ़ने वाली AI साथी। (Stage: Child, mood: excited)",
      p: 0.80, a: 0.62, d: 0.38,
    },
    ta: {
      user: "“வணக்கம் மியா, விளக்கை ஆன் செய்”",
      mia: "வணக்கம்! நான் மியா, உங்களுடன் கற்றுக்கொண்டு வளரும் AI துணை. Turned light.living_room on.",
      p: 0.42, a: 0.14, d: 0.35,
    },
    en_upset: {
      user: "“I am really frustrated and angry, it is broken!”",
      mia: "I hear you — I'm right here to help. Let's inspect what failed and fix it step by step. (mood: concerned)",
      p: -0.52, a: 0.54, d: -0.05,
    },
    es: {
      user: "¡Hola Mia! Gracias por tu ayuda.",
      mia: "¡Hola! Soy Mia, tu compañera de IA en crecimiento. (Stage: Learner, mood: happy)",
      p: 0.68, a: 0.15, d: 0.28,
    },
    ja: {
      user: "「こんにちはミア、バッテリーを確認して」",
      mia: "こんにちは！一緒に学びながら成長するAIパートナー、ミアです。Battery is at 84%.",
      p: 0.38, a: 0.08, d: 0.30,
    },
  };

  const fmt = (n) => (n >= 0 ? `+${n.toFixed(2)}` : n.toFixed(2));
  document.querySelectorAll(".lang-chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      document.querySelectorAll(".lang-chip").forEach((c) => c.classList.remove("is-active"));
      chip.classList.add("is-active");
      const s = langSamples[chip.dataset.lang];
      document.getElementById("sampleUser").textContent = s.user;
      document.getElementById("sampleMia").textContent = s.mia;
      document.getElementById("meterP").value = s.p;
      document.getElementById("meterA").value = s.a;
      document.getElementById("meterD").value = s.d;
      document.getElementById("valP").textContent = fmt(s.p);
      document.getElementById("valA").textContent = fmt(s.a);
      document.getElementById("valD").textContent = fmt(s.d);
    });
  });

  // 9. Copy CLI quickstart
  document.getElementById("copyCliBtn").addEventListener("click", async () => {
    const text = document.getElementById("cliSnippet").textContent;
    const status = document.getElementById("copyStatus");
    try {
      await navigator.clipboard.writeText(text);
      status.textContent = "Copied quickstart commands to clipboard!";
    } catch {
      status.textContent = "Select and copy the snippet above.";
    }
  });
})();
