(() => {
  const PILLARS = {
    stages: {
      index: "01 / 05 — Stages 0→4",
      code: "SQLITE WAL · LOCAL",
      title: "Prenatal Blueprint to Autonomous Partner",
      sub: "Every promotion is computed from real persisted episodes, facts, sleep cycles, and verified skills — never fake XP.",
      desc: "Mia initializes a 9-month prenatal scaffold (drives, memory cortex, affective core, safety constitution) before starting at Stage 1 Newborn. Promotions to Child, Learner, and Partner unlock strictly from real SQLite milestones.",
      mod: "mia.cognition.stages",
      store: "SQLite WAL (Local)",
      guar: "Zero Fake Metrics",
      img: "assets/reel-stages.jpg",
      alt: "Ascending ceramic, frosted glass, obsidian seed, and copper ring sculpture on travertine",
    },
    memory: {
      index: "02 / 05 — Memory & Sleep",
      code: "STRONG MEMORY ON / OFF",
      title: "CoALA 4-Tier Memory & Consolidation",
      sub: "Working buffer, decaying episodes, bi-temporal knowledge graph, and crystallized procedural skills — toggleable anytime.",
      desc: "During offline sleep cycles, Mia replays recent episodes, prunes stale noise via Ebbinghaus decay, updates bi-temporal facts without destroying history, and crystallizes repeated wins into versioned skills.",
      mod: "mia.memory.consolidation",
      store: "4 CoALA Tiers",
      guar: "User ON/OFF Control",
      img: "assets/reel-memory.jpg",
      alt: "Four floating architectural strata of frosted alabaster glass, limestone, satin brass, and copper",
    },
    emotion: {
      index: "03 / 05 — Affect & Chat",
      code: "25+ LANGUAGES · PAD",
      title: "Natural Short Chat & Mindset Graph",
      sub: "Human-like concise replies with zero unsolicited suggestions, social-media cue tracking, and local interest ranking.",
      desc: "Mia reads tone across 25+ languages including Indic scripts, detects casual reactions and slang, and maintains a transparent Instagram-style interest affinity graph — inspectable and resettable locally.",
      mod: "mia.cognition.emotion",
      store: "Local Interest Graph",
      guar: "Zero Filler Prompts",
      img: "assets/reel-emotion.jpg",
      alt: "Silk cream ribbons, champagne crystal, and molten burnished copper droplets on warm linen",
    },
    devices: {
      index: "04 / 05 — Universal Devices",
      code: "ANDROID · IOT · MCP",
      title: "One Brain Across Screens & Sensors",
      sub: "Kotlin + Jetpack Compose companion APK, direct ADB, Workstation allowlist, Matter/Home Assistant, and MCP server.",
      desc: "Connect real hardware via authenticated WebSockets or USB/wireless ADB (shell=False hardened), or test every flow immediately on built-in virtual simulators.",
      mod: "mia.devices & protocols",
      store: "MCP JSON-RPC 2.0",
      guar: "Allowlisted Drivers",
      img: "assets/reel-devices.jpg",
      alt: "Matte obsidian phone, brushed titanium laptop, and ceramic orb linked by copper arcs on travertine",
    },
    safety: {
      index: "05 / 05 — Safety & Limits",
      code: "4-TIER GATE · KILL SWITCH",
      title: "Strict Governance & Honest Boundaries",
      sub: "High-risk actions always stop for explicit approval; infra-gated requests and system limits are disclosed clearly.",
      desc: "Mia enforces READ_ONLY, LOW_IMPACT, SENSITIVE, and CRITICAL gates in code before any device driver runs, alongside 9 explicit infrastructure requirements and 8 transparent system limitations.",
      mod: "mia.safety.policy",
      store: "Immutable Audit Log",
      guar: "Global Kill Switch",
      img: "assets/reel-safety.jpg",
      alt: "Sunlit miniature diorama of translucent acrylic modules and warm brass gears on stone plinth",
    },
  };

  const MEM_DATA = {
    working: {
      h: "Working Memory",
      d: "Fixed-capacity FIFO + salience attention buffer holding the active turn context, live Android telemetry, and recalled traces ready for decision scoring.",
      f: "capacity = 12 slots · ranked by salience ∈ [0, 1]",
    },
    episodic: {
      h: "Episodic Memory + Ebbinghaus Decay",
      d: "Timestamped experiences tagged with PAD emotional salience. Low-importance memories decay naturally over time unless reinforced during sleep replay.",
      f: "strength(t) = S₀ · exp(-Δt / half_life)",
    },
    semantic: {
      h: "Bi-Temporal Knowledge Graph",
      d: "Stores subject–predicate–object facts with valid/invalid timestamps. Updating your city preserves history instead of silently erasing it.",
      f: "(s, p, o, valid_from, invalidated_at) · Strong Memory ON/OFF",
    },
    procedural: {
      h: "Procedural Skills & Auto-Select",
      d: "Combines 14 built-in auto-selected domain modes (01–08 & 35–40) with custom skills taught via Vygotsky ZPD scaffolding or crystallized in sleep.",
      f: "14 built-in categories + versioned taught skills",
    },
  };

  const AFFECT_DATA = {
    kn: { u: "“ನಮಸ್ಕಾರ ಮಿಯಾ 😊”", m: "“ನಮಸ್ಕಾರ! ಹೇಳಿ.”", p: 0.72, a: 0.30, d: 0.32 },
    hi: { u: "“नमस्ते मिया, कैसी हो?”", m: "“नमस्ते! बोलो।”", p: 0.55, a: 0.18, d: 0.25 },
    ta: { u: "“வணக்கம் மியா!”", m: "“வணக்கம்! சொல்லுங்க.”", p: 0.62, a: 0.28, d: 0.30 },
    en_casual: { u: "“lol that was wild 😂”", m: "“Haha fair 😂”", p: 0.75, a: 0.60, d: 0.30 },
    en_upset: { u: "“ugh stressed and stuck 😭”", m: "“Oof, I got you — happy to help.”", p: -0.58, a: 0.45, d: -0.35 },
    es: { u: "¡Hola! Enciende la luz.", m: "Hecho — luz encendida.", p: 0.48, a: 0.20, d: 0.35 },
    ja: { u: "こんにちは！元気？", m: "やあ！どうしたの？", p: 0.60, a: 0.25, d: 0.28 },
  };

  const keys = Object.keys(PILLARS);
  let activeKey = "stages";
  let motionPaused = matchMedia("(prefers-reduced-motion: reduce)").matches;

  const motionBtn = document.getElementById("motionBtn");
  function syncMotion() {
    document.body.classList.toggle("motion-paused", motionPaused);
    motionBtn.textContent = motionPaused ? "Play" : "Pause";
  }
  motionBtn.addEventListener("click", () => {
    motionPaused = !motionPaused;
    syncMotion();
  });
  syncMotion();

  // Interactive Reel Switcher
  const stageImg = document.getElementById("stageImg");
  const stageIndex = document.getElementById("stageIndex");
  const stageCode = document.getElementById("stageCode");
  const stageTitle = document.getElementById("stageTitle");
  const stageSub = document.getElementById("stageSub");
  const tlLabel = document.getElementById("tlLabel");
  const tlFill = document.getElementById("tlFill");
  const reelTabs = Array.from(document.querySelectorAll("[data-key].reel-tab"));

  function selectPillar(key) {
    const p = PILLARS[key];
    if (!p) return;
    activeKey = key;
    const idx = keys.indexOf(key);
    reelTabs.forEach((btn) => {
      const on = btn.dataset.key === key;
      btn.classList.toggle("active", on);
      btn.setAttribute("aria-selected", String(on));
    });
    stageImg.style.opacity = "0";
    setTimeout(() => {
      stageImg.src = p.img;
      stageImg.alt = p.alt;
      stageImg.style.opacity = "1";
    }, motionPaused ? 0 : 140);
    stageIndex.textContent = p.index;
    stageCode.textContent = p.code;
    stageTitle.textContent = p.title;
    stageSub.textContent = p.sub;
    tlLabel.textContent = `0${idx + 1} / 05`;
    tlFill.style.transform = `translateX(${idx * 100}%)`;
  }
  reelTabs.forEach((btn) => btn.addEventListener("click", () => selectPillar(btn.dataset.key)));

  let hoverReel = false;
  const stageFrame = document.getElementById("stageFrame");
  stageFrame.addEventListener("mouseenter", () => { hoverReel = true; });
  stageFrame.addEventListener("mouseleave", () => { hoverReel = false; });
  setInterval(() => {
    if (motionPaused || hoverReel) return;
    selectPillar(keys[(keys.indexOf(activeKey) + 1) % keys.length]);
  }, 6500);

  // Case study breakdown dialog
  const caseDialog = document.getElementById("caseDialog");
  function openBreakdown(key) {
    const p = PILLARS[key] || PILLARS[activeKey];
    document.getElementById("caseImg").src = p.img;
    document.getElementById("caseImg").alt = p.alt;
    document.getElementById("caseEyebrow").textContent = p.index;
    document.getElementById("caseTitle").textContent = p.title;
    document.getElementById("caseDesc").textContent = p.desc;
    document.getElementById("caseMod").textContent = p.mod;
    document.getElementById("caseStore").textContent = p.store;
    document.getElementById("caseGuar").textContent = p.guar;
    caseDialog.showModal();
  }
  stageFrame.addEventListener("click", () => openBreakdown(activeKey));
  stageFrame.addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openBreakdown(activeKey); }
  });
  document.querySelectorAll(".disc-row").forEach((row) => {
    row.addEventListener("click", () => openBreakdown(row.dataset.key));
    row.addEventListener("keydown", (e) => {
      if (e.key === "Enter" || e.key === " ") { e.preventDefault(); openBreakdown(row.dataset.key); }
    });
  });

  // Safari fallback for <dialog closedby="any">
  if (!("closedBy" in HTMLDialogElement.prototype)) {
    caseDialog.addEventListener("click", (event) => {
      if (event.target !== caseDialog) return;
      const r = caseDialog.getBoundingClientRect();
      const inside = r.top <= event.clientY && event.clientY <= r.top + r.height && r.left <= event.clientX && event.clientX <= r.left + r.width;
      if (!inside) caseDialog.close();
    });
  }

  // Memory tier tabs
  const memTabs = Array.from(document.querySelectorAll("[data-mem]"));
  memTabs.forEach((btn) => {
    btn.addEventListener("click", () => {
      const m = MEM_DATA[btn.dataset.mem];
      if (!m) return;
      memTabs.forEach((b) => {
        const on = b === btn;
        b.classList.toggle("active", on);
        b.setAttribute("aria-selected", String(on));
      });
      document.getElementById("memHeading").textContent = m.h;
      document.getElementById("memDesc").textContent = m.d;
      document.getElementById("memFormula").textContent = m.f;
    });
  });

  // Sleep cycle simulator
  let cycle = 0;
  document.getElementById("runSleepSimBtn").addEventListener("click", () => {
    cycle += 1;
    const reviewed = 6 + cycle * 4;
    const pruned = Math.max(1, Math.floor(cycle * 1.5));
    const skills = cycle >= 2 ? 1 : 0;
    const log = document.getElementById("sleepLog");
    const line = document.createElement("p");
    line.textContent = `Cycle #${cycle} · reviewed ${reviewed} · pruned ${pruned} · crystallized ${skills} skill(s)`;
    if (cycle === 1) log.replaceChildren();
    log.prepend(line);
  });

  // Multilingual & PAD affect preview
  const langTabs = Array.from(document.querySelectorAll("[data-lang]"));
  const fmt = (n) => (n >= 0 ? `+${n.toFixed(2)}` : n.toFixed(2));
  langTabs.forEach((btn) => {
    btn.addEventListener("click", () => {
      const d = AFFECT_DATA[btn.dataset.lang];
      if (!d) return;
      langTabs.forEach((b) => b.classList.toggle("active", b === btn));
      document.getElementById("sampleUser").textContent = d.u;
      document.getElementById("sampleMia").textContent = d.m;
      document.getElementById("meterP").value = d.p;
      document.getElementById("meterA").value = d.a;
      document.getElementById("meterD").value = d.d;
      document.getElementById("valP").textContent = fmt(d.p);
      document.getElementById("valA").textContent = fmt(d.a);
      document.getElementById("valD").textContent = fmt(d.d);
    });
  });

  // Copy CLI snippet
  document.getElementById("copyCliBtn").addEventListener("click", async () => {
    const code = document.getElementById("cliSnippet").textContent.trim();
    const status = document.getElementById("copyStatus");
    try {
      await navigator.clipboard.writeText(code);
      status.textContent = "Copied to clipboard.";
    } catch {
      status.textContent = "Select and copy the snippet above.";
    }
  });

  // IntersectionObserver fallback for scroll-driven reveals
  if (!CSS.supports("(animation-timeline: view()) and (animation-range: entry)") &&
      matchMedia("(prefers-reduced-motion: no-preference)").matches) {
    const obs = new IntersectionObserver((entries) => {
      for (const entry of entries) {
        if (entry.isIntersecting) {
          entry.target.style.transition = "opacity 0.6s ease-out, transform 0.6s ease-out";
          entry.target.style.opacity = "1";
          entry.target.style.transform = "translateY(0)";
          obs.unobserve(entry.target);
        }
      }
    }, { threshold: 0.1 });
    document.querySelectorAll(".reveal").forEach((el) => {
      el.style.opacity = "0";
      el.style.transform = "translateY(22px)";
      obs.observe(el);
    });
  }

  // Hero 3D sculptural ribbon canvas (obsidian + alabaster + molten copper)
  const canvas = document.getElementById("heroCanvas");
  const ctx = canvas.getContext("2d");
  let w = 0, h = 0, t = 0, px = 0, py = 0;

  function resize() {
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    w = canvas.clientWidth;
    h = canvas.clientHeight;
    canvas.width = Math.max(1, Math.floor(w * dpr));
    canvas.height = Math.max(1, Math.floor(h * dpr));
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
  }
  window.addEventListener("resize", resize);
  window.addEventListener("pointermove", (e) => {
    px = (e.clientX / window.innerWidth - 0.5) * 0.65;
    py = (e.clientY / window.innerHeight - 0.5) * 0.45;
  }, { passive: true });
  resize();

  function render() {
    ctx.clearRect(0, 0, w, h);
    const cx = w * 0.62;
    const cy = h * 0.42;
    const scale = Math.min(w, h) * 0.255;
    const rx = 0.54 + py + Math.sin(t * 0.35) * 0.12;
    const ry = t * 0.22 + px;
    const cosX = Math.cos(rx), sinX = Math.sin(rx);
    const cosY = Math.cos(ry), sinY = Math.sin(ry);

    const layers = 18;
    for (let l = 0; l < layers; l++) {
      const phase = (l / layers) * Math.PI * 2;
      const isCopper = l % 5 === 0;
      ctx.beginPath();
      for (let i = 0; i <= 160; i++) {
        const u = (i / 160) * Math.PI * 2;
        const r = 1.0 + 0.38 * Math.cos(3 * u + phase * 0.5);
        const x = r * Math.cos(2 * u);
        const y = r * Math.sin(2 * u);
        const z = 0.52 * Math.sin(3 * u + phase * 0.5);

        const x1 = x * cosY - z * sinY;
        const z1 = x * sinY + z * cosY;
        const y2 = y * cosX - z1 * sinX;
        const z2 = y * sinX + z1 * cosX;
        const persp = 3.2 / (3.2 - z2 * 0.65);
        const sx = cx + x1 * scale * persp;
        const sy = cy + y2 * scale * persp;
        if (i === 0) ctx.moveTo(sx, sy);
        else ctx.lineTo(sx, sy);
      }
      ctx.strokeStyle = isCopper
        ? `rgba(184, 74, 32, ${0.26 + 0.42 * (l / layers)})`
        : `rgba(20, 19, 17, ${0.07 + 0.16 * (l / layers)})`;
      ctx.lineWidth = isCopper ? 1.85 : 0.9;
      ctx.stroke();
    }
  }

  function tick() {
    if (!motionPaused) t += 0.012;
    render();
    requestAnimationFrame(tick);
  }
  render();
  requestAnimationFrame(tick);
})();
