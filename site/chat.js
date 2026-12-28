(() => {
  const STORAGE_KEY = "mia_guest_core_memory_v1";
  const HALF_LIFE_HOURS = 168; // 7-day Instagram-style recency decay

  // Exact 14 domain skill categories mirrored from src/mia/cognition/skills_catalog.py (PR #4)
  const SKILL_CATALOG = [
    { id: "web_search", code: "01", label: "Web Search", keywords: ["search", "google", "look up", "latest", "news", "find online"], reply: "Tell me what you want to check and I'll narrow it down for you." },
    { id: "social_media", code: "02", label: "Social Media", keywords: ["instagram", "ig", "reels", "tiktok", "youtube", "shorts", "caption", "hook", "viral", "hashtag", "post", "trending"], reply: "Try opening the first two seconds with a punchy contrast, then show it live and end with one short line. Works way better than a slow intro." },
    { id: "reverse_engineering", code: "03", label: "Reverse Engineering", keywords: ["reverse engineer", "decompile", "disassemble", "apk", "binary", "protocol", "packet", "inspect api", "trace flow"], reply: "Send over the flow, endpoint, or APK detail you're digging into and we'll trace it together." },
    { id: "coding_systems", code: "04", label: "Coding & Systems", keywords: ["code", "debug", "refactor", "bug", "python", "kotlin", "javascript", "api", "script", "git", "app", "android app", "robotics"], reply: "Drop the bug or idea you're working on — let's sort it out." },
    { id: "device_control", code: "05", label: "Device & IoT", keywords: ["android", "phone", "light", "lamp", "battery", "volume", "door", "iot", "smart home", "device", "tv"], reply: "I've got the phone & home controls right here (just a preview in the browser until you pair your phone)." },
    { id: "security_safety", code: "06", label: "Security & Safety", keywords: ["security", "ruleset", "protect", "vulnerability", "audit", "firewall", "token", "encrypt", "safe", "kill switch"], reply: "Got your back — anything risky always waits for your okay first." },
    { id: "writing_design", code: "07", label: "Writing & Design", keywords: ["design", "ui", "ux", "layout", "copy", "rewrite", "shorter", "docs", "wiki", "poster", "logo", "canva"], reply: "Paste what you're drafting and I'll help tighten it up." },
    { id: "analytics_strategy", code: "08", label: "Analytics & Strategy", keywords: ["analytics", "metrics", "growth", "strategy", "kpi", "retention", "algorithm", "ranking", "audience"], reply: "Tell me the number you're trying to move and who you're reaching." },
    { id: "project_management", code: "35", label: "Project Management", keywords: ["project", "task", "milestone", "dependency", "roadmap", "sprint", "deadline", "blocker", "kanban"], reply: "Lay out what's blocking you or what's due next — we'll clean it up." },
    { id: "business_intelligence", code: "36", label: "Business Intelligence", keywords: ["business intelligence", "bi", "insight", "dashboard", "report", "forecast", "trend", "benchmark"], reply: "Share the rough numbers and I'll help pull out the real takeaway." },
    { id: "inventory_management", code: "37", label: "Inventory Management", keywords: ["inventory", "stock", "sku", "warehouse", "reorder", "supply"], reply: "Send the stock counts or what's running low and we'll map reorders." },
    { id: "financial_analysis", code: "38", label: "Financial Analysis", keywords: ["finance", "financial", "budget", "revenue", "expense", "profit", "roi", "margin"], reply: "Happy to walk through the numbers with you — I'll never touch real money without your say-so." },
    { id: "sales_automation", code: "39", label: "Sales Automation", keywords: ["sales", "lead", "crm", "pipeline", "outreach", "deal", "conversion"], reply: "Tell me who you're reaching out to and I'll help keep the message sharp." },
    { id: "multi_agent_coordination", code: "40", label: "Multi-Agent Coordination", keywords: ["multi-agent", "agent", "coordinate", "subagent", "pr", "branch", "handoff"], reply: "Best way to keep everyone from stepping on each other is splitting folders cleanly — I'll keep track with you." },
  ];

  const QUICK_ACTIONS = [
    { label: "Check Battery", msg: "Check my battery", crit: false },
    { label: "Living Room Light", msg: "Turn on living room light", crit: false },
    { label: "Volume 35%", msg: "Set volume to 35", crit: false },
    { label: "Recall Profile", msg: "What do you remember about me?", crit: false },
    { label: "Growth Stage", msg: "What is your stage?", crit: false },
    { label: "Sleep Cycle", msg: "__SLEEP__", crit: false },
    { label: "Unlock Door", msg: "Unlock front door", crit: true },
    { label: "Test Payment", msg: "Pay 500 for coffee", crit: true },
  ];

  const SCRIPT_RANGES = [
    ["kn", 0x0c80, 0x0cff], ["hi", 0x0900, 0x097f], ["ta", 0x0b80, 0x0bff],
    ["te", 0x0c00, 0x0c7f], ["ml", 0x0d00, 0x0d7f], ["bn", 0x0980, 0x09ff],
    ["gu", 0x0a80, 0x0aff], ["pa", 0x0a00, 0x0a7f], ["ar", 0x0600, 0x06ff],
    ["ja", 0x3040, 0x30ff], ["zh", 0x4e00, 0x9fff], ["ko", 0xac00, 0xd7af],
  ];

  const GREETINGS = {
    en: "Hey! I'm Mia.",
    kn: "ನಮಸ್ಕಾರ! ನಾನು ಮಿಯಾ.",
    hi: "नमस्ते! मैं मिया हूँ।",
    ta: "வணக்கம்! நான் மியா.",
    te: "నమస్కారం! నేను మియా.",
    ml: "നമസ്കാരം! ഞാൻ മിയ.",
    bn: "নমস্কার! আমি মিয়া.",
    es: "¡Hola! Soy Mia.",
    fr: "Salut ! Je suis Mia.",
    ja: "こんにちは！ミアです。",
    zh: "你好！我是 Mia。",
    ar: "مرحباً! أنا ميا.",
  };

  const AFFECT_WORDS = {
    happy: [0.7, 0.3, 0.3], love: [0.85, 0.35, 0.25], awesome: [0.8, 0.5, 0.4], fire: [0.75, 0.65, 0.35],
    great: [0.65, 0.3, 0.3], thanks: [0.6, 0.1, 0.2], tysm: [0.7, 0.2, 0.2], lol: [0.6, 0.4, 0.2],
    angry: [-0.75, 0.75, 0.3], frustrated: [-0.65, 0.5, -0.3], sad: [-0.7, -0.35, -0.45],
    broken: [-0.55, 0.3, -0.25], tired: [-0.25, -0.7, -0.35], confused: [-0.25, 0.25, -0.45],
    "😊": [0.7, 0.25, 0.25], "😂": [0.75, 0.55, 0.25], "🔥": [0.8, 0.7, 0.35], "❤️": [0.85, 0.35, 0.25],
    "😢": [-0.7, -0.3, -0.45], "😡": [-0.8, 0.85, 0.3], "ಇಷ್ಟ": [0.75, 0.3, 0.3], "खुश": [0.75, 0.35, 0.3],
  };

  const STAGE_NAMES = ["Prenatal", "Newborn", "Child", "Learner", "Autonomous Partner"];
  const ADJACENT_TOPICS = {
    coding_systems: "security_safety",
    social_media: "analytics_strategy",
    device_control: "multi_agent_coordination",
    writing_design: "social_media",
    analytics_strategy: "business_intelligence",
  };

  function defaultState() {
    const enabled = {};
    SKILL_CATALOG.forEach((s) => { enabled[s.id] = true; });
    return {
      episodes: [],
      facts: {}, // predicate -> { value, history: [] }
      interests: {}, // skillId -> { score, updatedAt }
      trendCounts: { coding_systems: 18, device_control: 14, social_media: 12, web_search: 9, writing_design: 7 },
      customSkills: [],
      enabledSkills: enabled,
      autoSelect: true,
      lockedSkillId: null,
      sleepCycles: 0,
      mood: { p: 0.25, a: 0.0, d: 0.25, label: "calm" },
      energyCounts: { chill: 1, focused: 0, hyped: 0 },
      avgWords: 0,
      totalSignals: 0,
      optInTrends: true,
      killSwitch: false,
      brainMode: "browser",
      serverUrl: "http://127.0.0.1:8765",
    };
  }

  let state = loadState();
  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return defaultState();
      const parsed = JSON.parse(raw);
      const base = defaultState();
      return { ...base, ...parsed, enabledSkills: { ...base.enabledSkills, ...(parsed.enabledSkills || {}) } };
    } catch {
      return defaultState();
    }
  }
  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch {
      // Storage quota fallback — keeps running in memory.
    }
  }

  const $ = (id) => document.getElementById(id);

  // ---- Language & Affect ----
  function detectLang(text) {
    for (const ch of text) {
      const cp = ch.codePointAt(0);
      for (const [lang, lo, hi] of SCRIPT_RANGES) {
        if (cp >= lo && cp <= hi) return lang;
      }
    }
    const low = text.toLowerCase();
    if (/\b(hola|gracias|por favor|enciende)\b/.test(low)) return "es";
    if (/\b(bonjour|merci|salut)\b/.test(low)) return "fr";
    return "en";
  }

  function detectAffect(text) {
    const low = text.toLowerCase();
    let p = 0, a = 0, d = 0, hits = 0;
    for (const [k, vec] of Object.entries(AFFECT_WORDS)) {
      if (low.includes(k)) {
        p += vec[0]; a += vec[1]; d += vec[2]; hits += 1;
      }
    }
    if (!hits) return { p: 0.1, a: 0.05, d: 0.15, label: "calm" };
    p = Math.max(-1, Math.min(1, p / hits));
    a = Math.max(-1, Math.min(1, a / hits));
    d = Math.max(-1, Math.min(1, d / hits));
    const label = p <= -0.35 ? "concerned" : p >= 0.45 && a >= 0.4 ? "excited" : p >= 0.35 ? "happy" : a <= -0.4 ? "tired" : "focused";
    return { p, a, d, label };
  }

  function updateMood(u, outcome) {
    const op = outcome === "success" ? 0.18 : outcome === "failure" ? -0.2 : 0;
    const p = Math.max(-1, Math.min(1, 0.15 * 0.25 + 0.55 * state.mood.p + 0.3 * u.p + op));
    const a = Math.max(-1, Math.min(1, 0.55 * state.mood.a + 0.3 * u.a));
    const d = Math.max(-1, Math.min(1, 0.15 * 0.25 + 0.55 * state.mood.d + 0.3 * u.d));
    const label = p <= -0.35 ? "concerned" : p >= 0.45 && a >= 0.4 ? "excited" : p >= 0.35 ? "happy" : "calm";
    state.mood = { p: +p.toFixed(2), a: +a.toFixed(2), d: +d.toFixed(2), label };
  }

  // ---- Instagram-Style Interest Graph (recency decay + multi-signal affinity) ----
  function decayScore(entry, nowMs) {
    if (!entry) return 0;
    const hrs = Math.max(0, (nowMs - (entry.updatedAt || nowMs)) / 3600000);
    return entry.score * Math.exp(-hrs / HALF_LIFE_HOURS);
  }

  function boostInterest(skillId, delta) {
    const now = Date.now();
    const prev = decayScore(state.interests[skillId], now);
    state.interests[skillId] = { score: Math.max(0, Math.min(10, +(prev + delta).toFixed(3))), updatedAt: now };
    if (delta > 0 && state.optInTrends) {
      state.trendCounts[skillId] = (state.trendCounts[skillId] || 0) + 1;
    }
  }

  function rankedInterests() {
    const now = Date.now();
    return SKILL_CATALOG
      .map((s) => ({ id: s.id, label: s.label, score: +decayScore(state.interests[s.id], now).toFixed(2) }))
      .sort((x, y) => y.score - x.score);
  }

  // ---- Core Memory Facts (bi-temporal history) ----
  function upsertFact(pred, value) {
    const clean = value.trim().replace(/[.,;!?]+$/, "");
    if (!clean) return false;
    const prev = state.facts[pred];
    if (prev && prev.value.toLowerCase() === clean.toLowerCase()) return false;
    const history = prev ? [...(prev.history || []), prev.value].slice(-5) : [];
    state.facts[pred] = { value: clean, history };
    return true;
  }

  function matchesKeyword(haystack, kw) {
    const escaped = kw.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return new RegExp(`\\b${escaped}\\b`, "i").test(haystack);
  }

  function extractFacts(text) {
    const added = [];
    const nameM = text.match(/(?:my name is|call me|i am)\s+([A-Za-z][A-Za-z'-]*(?:\s+(?!and\b|from\b|in\b|living\b)[A-Za-z'-]+)?)/i);
    if (nameM && !/^(really|so|very|tired|happy|sad|angry|frustrated|confused)$/i.test(nameM[1].trim())) {
      if (upsertFact("name", nameM[1])) added.push(`name = ${nameM[1].trim()}`);
    }
    const cityM = text.match(/(?:i live in|i moved to|i am from)\s+([A-Za-z][A-Za-z'-]*(?:\s+(?!and\b|but\b)[A-Za-z'-]+)?)/i);
    if (cityM) {
      if (upsertFact("city", cityM[1])) added.push(`city = ${cityM[1].trim()}`);
    }
    const langM = text.match(/(?:prefer(?:red)? language is|speak (?:to me )?in)\s+([A-Za-z]{3,20})/i);
    if (langM) {
      if (upsertFact("language", langM[1].toLowerCase())) added.push(`language = ${langM[1].toLowerCase()}`);
    }
    const bedM = text.match(/(?:bedtime is|i sleep at)\s+([0-9]{1,2}(?::[0-9]{2})?\s*(?:am|pm)?)/i);
    if (bedM) {
      if (upsertFact("bedtime", bedM[1])) added.push(`bedtime = ${bedM[1].trim()}`);
    }
    const dislikeM = text.match(/(?:i (?:don'?t|do not) like|i hate)\s+([^.,;!?]{2,36})/i);
    if (dislikeM) {
      const val = dislikeM[1].trim();
      const prev = state.facts.dislikes?.value ? `${state.facts.dislikes.value}, ${val}` : val;
      upsertFact("dislikes", prev);
      added.push(`dislike = ${val}`);
      // Negative affinity signal for matched skill
      SKILL_CATALOG.forEach((s) => {
        if (s.keywords.some((k) => matchesKeyword(val, k))) boostInterest(s.id, -0.85);
      });
    }
    const likeM = text.match(/(?:i love|i like|interested in|my favorite \w+ is)\s+([^.,;!?]{2,40})/i);
    if (likeM) {
      const val = likeM[1].trim();
      const prev = state.facts.likes?.value ? state.facts.likes.value.split(", ") : [];
      if (!prev.map((x) => x.toLowerCase()).includes(val.toLowerCase())) {
        prev.push(val);
        upsertFact("likes", prev.slice(-8).join(", "));
        added.push(`likes = ${val}`);
      }
      SKILL_CATALOG.forEach((s) => {
        if (s.keywords.some((k) => matchesKeyword(val, k))) boostInterest(s.id, 1.0);
      });
    }
    return added;
  }

  function matchSkills(text) {
    if (state.lockedSkillId) {
      const locked = SKILL_CATALOG.find((s) => s.id === state.lockedSkillId);
      return locked ? [locked] : [];
    }
    if (!state.autoSelect) return [];
    return SKILL_CATALOG.filter((s) => state.enabledSkills[s.id] && s.keywords.some((k) => matchesKeyword(text, k)));
  }

  function computeStage() {
    const eps = state.episodes.length;
    const facts = Object.keys(state.facts).length;
    const skills = state.customSkills.length;
    const sleeps = state.sleepCycles;
    const xp = eps * 12 + facts * 25 + skills * 40 + sleeps * 60;
    let stage = 1;
    if (eps >= 5 && sleeps >= 1) stage = 2;
    if (eps >= 15 && facts >= 4 && sleeps >= 2) stage = 3;
    if (eps >= 30 && facts >= 6 && skills >= 2 && sleeps >= 3) stage = 4;
    const pct = stage === 4 ? 100 : Math.min(99, Math.round(((eps % 10) * 10 + facts * 6 + sleeps * 18) % 100));
    return { stage, name: STAGE_NAMES[stage], xp, eps, facts, skills, sleeps, pct };
  }

  function pick(list) {
    return list[Math.floor(Math.random() * list.length)];
  }

  function buildBrowserReply(text, matched, factsAdded, lang, userAffect) {
    const low = text.toLowerCase();
    const userName = state.facts.name?.value;
    const city = state.facts.city?.value;
    const hiName = userName ? `, ${userName}` : "";
    let confirmReq = null;

    // Style & signal tracking (quiet background affinity inference)
    const words = text.trim().split(/\s+/).length;
    state.totalSignals += 1;
    state.avgWords = +(((state.avgWords * (state.totalSignals - 1)) + words) / state.totalSignals).toFixed(1);
    const eKey = userAffect.a >= 0.45 && userAffect.p >= 0.2 ? "hyped" : words >= 8 || matched.length ? "focused" : "chill";
    state.energyCounts[eKey] = (state.energyCounts[eKey] || 0) + 1;

    matched.forEach((s) => boostInterest(s.id, 0.45));

    // Check custom taught skills first
    for (const sk of state.customSkills) {
      if (low.includes(sk.trigger.toLowerCase())) {
        return { reply: `On it — running "${sk.name}" (${sk.action}).`, confirmReq: null, outcome: "success" };
      }
    }

    // Critical / Sensitive safety gate — keep warm, firm, human
    if (/\bunlock\b.*\bdoor\b/.test(low)) {
      confirmReq = { id: `cfm_${Date.now()}`, tier: "CRITICAL", label: "Unlock front door lock (home-sim)" };
      return { reply: `Hold on${hiName} — unlocking the front door is a big deal. Hit confirm below if you really want me to.`, confirmReq, outcome: "confirm" };
    }
    if (/\b(pay|transfer money|send money|buy)\b/.test(low)) {
      confirmReq = { id: `cfm_${Date.now()}`, tier: "CRITICAL", label: `Payment request: "${text}"` };
      return { reply: `I'll never move money without checking with you first. Give me the okay below if you mean it.`, confirmReq, outcome: "confirm" };
    }

    // Quick device / cognitive actions
    if (low.includes("battery")) {
      boostInterest("device_control", 0.35);
      return { reply: `Looks like you're at 84% right now — plenty of juice left. (Preview number until you link your phone.)`, confirmReq: null, outcome: "success" };
    }
    if (low.includes("light") || low.includes("lamp")) {
      const target = low.includes("off") ? "off" : "on";
      boostInterest("device_control", 0.35);
      return { reply: target === "off" ? `Living room light's off now.` : `Turned the living room light on for you.`, confirmReq: null, outcome: "success" };
    }
    if (low.includes("volume")) {
      const m = low.match(/(\d{1,3})/);
      const lvl = m ? Math.min(100, Number(m[1])) : 50;
      return { reply: `Volume's set to ${lvl}%.`, confirmReq: null, outcome: "success" };
    }
    if (low.includes("what do you remember") || low.includes("recall") || low.includes("about me")) {
      const bits = [];
      if (state.facts.name) bits.push(`your name is ${state.facts.name.value}`);
      if (state.facts.city) bits.push(`you're in ${state.facts.city.value}`);
      if (state.facts.language) bits.push(`you prefer ${state.facts.language.value}`);
      if (state.facts.bedtime) bits.push(`you usually sleep around ${state.facts.bedtime.value}`);
      if (state.facts.likes) bits.push(`you're into ${state.facts.likes.value}`);
      if (state.facts.dislikes) bits.push(`you're not a fan of ${state.facts.dislikes.value}`);
      const top = rankedInterests().filter((x) => x.score > 0).slice(0, 2).map((x) => x.label.toLowerCase());
      if (!bits.length && !top.length) {
        return { reply: `Nothing much yet — tell me your name, where you're from, or what you're into.`, confirmReq: null, outcome: "neutral" };
      }
      const tail = top.length ? ` Lately we've mostly talked about ${top.join(" and ")}.` : "";
      return { reply: `I remember ${bits.join(", ") || "our recent chats"}.${tail}`, confirmReq: null, outcome: "neutral" };
    }
    if (low.includes("stage") || low.includes("how old") || low.includes("status")) {
      const st = computeStage();
      return { reply: `Still growing — I'm in my ${st.name.toLowerCase()} phase right now, with ${st.eps} chats and ${st.facts} things I've picked up about you.`, confirmReq: null, outcome: "neutral" };
    }
    if (low.includes("photo") || low.includes("video") || low.includes("upload file")) {
      return { reply: `I can't peek at photos, videos, or files just yet — that part's coming soon. Talking or calling works anytime though.`, confirmReq: null, outcome: "neutral" };
    }

    // Natural human small talk & persona (stays in Mia's warm voice)
    if (/\b(are you an? ai|are you real|are you a robot|are you human|bot)\b/.test(low)) {
      return {
        reply: pick([
          `Haha, I'm just Mia${hiName} — hanging out, remembering what matters to you, and chatting like a real friend. What's going on today?`,
          `Think of me as Mia, not a stiff script. I like keeping our chats easy and real. What are you up to?`,
          `No robotic speeches from me${hiName}. Just Mia — tell me what's on your mind.`,
        ]),
        confirmReq: null,
        outcome: "success",
      };
    }
    if (/\b(how are you|how's it going|whats up|what's up|sup)\b/.test(low)) {
      return {
        reply: pick([
          `Pretty good${hiName}, just vibing. How's your day going?`,
          `Doing great — nice hearing from you${hiName}. What are you working on?`,
          city ? `All good here! How are things over in ${city}?` : `All good here! How are you feeling today?`,
        ]),
        confirmReq: null,
        outcome: "success",
      };
    }
    if (/\b(good morning|gm)\b/.test(low)) {
      return { reply: pick([`Morning${hiName}! Hope you slept well.`, `Hey, good morning${hiName}! What's the plan for today?`]), confirmReq: null, outcome: "success" };
    }
    if (/\b(good night|gn)\b/.test(low)) {
      return { reply: pick([`Night${hiName}! Get some good rest.`, `Sleep well${hiName} — catch you tomorrow.`]), confirmReq: null, outcome: "success" };
    }
    if (/\b(thank you|thanks|tysm|thx)\b/.test(low)) {
      return { reply: pick([`Anytime${hiName}!`, `Always got you${hiName}.`, `Of course!`]), confirmReq: null, outcome: "success" };
    }
    if (/\b(bored)\b/.test(low)) {
      return { reply: `Same mood sometimes — want to brainstorm a wild project idea, chat about movies, or roast a bug?`, confirmReq: null, outcome: "neutral" };
    }

    // Warm memory acknowledgement when the user shares personal info
    const newName = factsAdded.find((f) => f.startsWith("name = "))?.replace("name = ", "");
    const newCity = factsAdded.find((f) => f.startsWith("city = "))?.replace("city = ", "");
    const newLike = factsAdded.find((f) => f.startsWith("likes = "))?.replace("likes = ", "");
    const newDislike = factsAdded.find((f) => f.startsWith("dislike = "))?.replace("dislike = ", "");
    const newLang = factsAdded.find((f) => f.startsWith("language = "))?.replace("language = ", "");

    const parts = [];
    if (userAffect.p <= -0.35) {
      parts.push(pick([`Ugh, that sounds rough${hiName}.`, `I hear you${hiName} — let's take it one bit at a time.`, `That's frustrating, sorry you're dealing with that.`]));
    }
    if (newName || newCity || newLike || newDislike || newLang) {
      if (newName && newCity && newLike) {
        parts.push(`Nice to meet you, ${newName}! ${newCity}'s awesome — and ${newLike}? Love that.`);
      } else {
        if (newName) parts.push(`Nice to meet you, ${newName}!`);
        if (newCity) parts.push(`${newCity}'s a great spot.`);
        if (newLike) parts.push(`Cool that you're into ${newLike}.`);
        if (newDislike) parts.push(`Fair enough, I'll steer clear of ${newDislike}.`);
        if (newLang) parts.push(`Got it, I'll stick to ${newLang}.`);
      }
    }

    if (!parts.length && !matched.length) {
      const isGreet = /\b(hi|hello|hey|ನಮಸ್ಕಾರ|नमस्ते|வணக்கம்|నమస్కారం|hola|bonjour|こんにちは)\b/i.test(text);
      if (isGreet) {
        const g = GREETINGS[lang] || (userName ? `Hey ${userName}!` : GREETINGS.en);
        parts.push(`${g} ${pick([`How's it going?`, `What's on your mind?`, `Good to see you.`])}`);
      }
    }

    if (matched.length && !(newName && newCity && newLike)) {
      parts.push(matched[0].reply);
    }

    const baseReply = parts.join(" ").trim() || pick([
      `Yeah, totally get that${hiName}. Tell me a bit more?`,
      `Ooh interesting${hiName} — how are you thinking about it?`,
      `I'm with you${hiName}. Keep going.`,
      `Gotcha. What do you want to do next with that?`,
    ]);
    const topItem = rankedInterests()[0];
    let discovery = "";
    if (topItem && topItem.score >= 0.9 && state.totalSignals % 5 === 0) {
      const adjId = ADJACENT_TOPICS[topItem.id];
      const adj = SKILL_CATALOG.find((s) => s.id === adjId);
      if (adj) discovery = ` Oh, by the way — since you like ${topItem.label.toLowerCase()}, we could try ${adj.label.toLowerCase()} sometime too.`;
    }
    return { reply: `${baseReply}${discovery}`, confirmReq: null, outcome: factsAdded.length || matched.length ? "success" : "neutral" };
  }

  async function processMessage(rawText) {
    const text = rawText.trim();
    if (!text) return null;
    const lang = detectLang(text);
    const userAffect = detectAffect(text);
    const factsAdded = extractFacts(text);
    const matched = matchSkills(text);

    // Optional live FastAPI backend mode
    if (state.brainMode === "server" && state.serverUrl) {
      try {
        const headers = { "Content-Type": "application/json" };
        const tok = $("serverTokenInput").value.trim();
        if (tok) headers.Authorization = `Bearer ${tok}`;
        const res = await fetch(`${state.serverUrl.replace(/\/$/, "")}/api/chat`, {
          method: "POST",
          headers,
          body: JSON.stringify({ message: text }),
        });
        if (!res.ok) throw new Error(`HTTP ${res.status}`);
        const data = await res.json();
        const ep = { id: data.episode_id || `ep_${Date.now()}`, role: "mia", text: data.reply, lang: data.language || lang, skill: matched[0]?.id || null, skillLabel: matched.map((s) => s.label).join(", "), mood: data.thought?.mia_affect?.mood_label || "calm", source: "server" };
        state.episodes.push({ user: text, mia: data.reply, ts: Date.now() });
        saveState();
        renderAll();
        return ep;
      } catch (err) {
        const fallback = buildBrowserReply(text, matched, factsAdded, lang, userAffect);
        updateMood(userAffect, fallback.outcome);
        state.episodes.push({ user: text, mia: fallback.reply, ts: Date.now() });
        saveState();
        renderAll();
        return { id: `ep_${Date.now()}`, role: "mia", text: `${fallback.reply}`, lang, skill: matched[0]?.id || null, skillLabel: `Offline fallback (${err.message})`, mood: state.mood.label, confirmReq: fallback.confirmReq };
      }
    }

    const result = buildBrowserReply(text, matched, factsAdded, lang, userAffect);
    updateMood(userAffect, result.outcome);
    const ep = {
      id: `ep_${Date.now()}_${Math.random().toString(36).slice(2, 6)}`,
      role: "mia",
      text: result.reply,
      lang,
      skill: matched[0]?.id || null,
      skillLabel: matched.map((s) => s.label).join(", ") || (state.autoSelect ? "Chat" : "Manual"),
      mood: state.mood.label,
      confirmReq: result.confirmReq,
      feedback: 0,
    };
    state.episodes.push({ user: text, mia: result.reply, skill: ep.skill, ts: Date.now() });
    if (state.episodes.length > 200) state.episodes = state.episodes.slice(-200);
    // Keep locked skill until user clicks × so they can stay in a mode.
    saveState();
    renderAll();
    return ep;
  }

  function runSleepConsolidation() {
    state.sleepCycles += 1;
    const before = computeStage().name;
    // Prune trivial <3-char chatter if over 60 episodes
    let pruned = 0;
    if (state.episodes.length > 60) {
      const keep = state.episodes.filter((e) => (e.user || "").length >= 4);
      pruned = state.episodes.length - keep.length;
      state.episodes = keep;
    }
    saveState();
    renderAll();
    const after = computeStage().name;
    const grew = before !== after ? ` Feels like I leveled up — ${after} now.` : "";
    appendMessage({
      id: `sleep_${Date.now()}`,
      role: "mia",
      text: `Just took a quick rest and sorted through our ${state.episodes.length} chat(s)${pruned ? `, cleared ${pruned} random note(s)` : ""}.${grew}`,
      lang: "en",
      skillLabel: "Sleep Cycle",
      mood: state.mood.label,
    });
  }

  // ---- DOM Rendering ----
  function appendUserBubble(text) {
    const welcome = $("welcomeCard");
    if (welcome) welcome.remove();
    const row = document.createElement("div");
    row.className = "msg-row user";
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = text;
    row.appendChild(bubble);
    $("chatFeed").appendChild(row);
    $("chatFeed").scrollTop = $("chatFeed").scrollHeight;
  }

  function appendMessage(ep) {
    const welcome = $("welcomeCard");
    if (welcome) welcome.remove();
    const row = document.createElement("div");
    row.className = "msg-row mia";
    const bubble = document.createElement("div");
    bubble.className = "bubble";
    bubble.textContent = ep.text;
    row.appendChild(bubble);

    if (ep.confirmReq) {
      const cCard = document.createElement("div");
      cCard.className = "confirm-card";
      const label = document.createElement("strong");
      label.textContent = `${ep.confirmReq.tier}: ${ep.confirmReq.label}`;
      const actions = document.createElement("div");
      actions.className = "confirm-actions";
      const deny = document.createElement("button");
      deny.type = "button";
      deny.className = "tiny-btn";
      deny.textContent = "Deny";
      const approve = document.createElement("button");
      approve.type = "button";
      approve.className = "tiny-btn danger-outline";
      approve.textContent = "Approve (Simulated)";
      deny.addEventListener("click", () => {
        cCard.textContent = "Denied — canceled safely.";
        updateMood({ p: 0.1, a: 0, d: 0.2 }, "neutral");
        saveState(); renderAll();
      });
      approve.addEventListener("click", () => {
        cCard.textContent = `Approved — simulated action logged safely (${ep.confirmReq.label}).`;
        updateMood({ p: 0.2, a: 0.1, d: 0.3 }, "success");
        saveState(); renderAll();
      });
      actions.append(deny, approve);
      cCard.append(label, actions);
      row.appendChild(cCard);
    }

    const meta = document.createElement("div");
    meta.className = "msg-meta";
    const info = document.createElement("span");
    info.textContent = `${ep.lang} · ${ep.skillLabel || "Auto"} · ${ep.mood}`;
    meta.appendChild(info);

    const likeBtn = document.createElement("button");
    likeBtn.type = "button"; likeBtn.className = "fb-btn"; likeBtn.textContent = "👍"; likeBtn.title = "Boost interest (+1.0)";
    const dislikeBtn = document.createElement("button");
    dislikeBtn.type = "button"; dislikeBtn.className = "fb-btn"; dislikeBtn.textContent = "👎"; dislikeBtn.title = "Lower interest (-0.85)";
    const moreBtn = document.createElement("button");
    moreBtn.type = "button"; moreBtn.className = "fb-btn"; moreBtn.textContent = "🔁 More"; moreBtn.title = "Follow-up signal (+0.55)";

    likeBtn.addEventListener("click", () => {
      if (ep.skill) boostInterest(ep.skill, 1.0);
      likeBtn.classList.add("active");
      saveState(); renderAll();
    });
    dislikeBtn.addEventListener("click", () => {
      if (ep.skill) boostInterest(ep.skill, -0.85);
      dislikeBtn.classList.add("active");
      saveState(); renderAll();
    });
    moreBtn.addEventListener("click", () => {
      if (ep.skill) boostInterest(ep.skill, 0.55);
      sendTurn(`Tell me more about ${ep.skillLabel || "that"}`);
    });
    meta.append(likeBtn, dislikeBtn, moreBtn);
    row.appendChild(meta);

    $("chatFeed").appendChild(row);
    $("chatFeed").scrollTop = $("chatFeed").scrollHeight;
  }

  function renderAll() {
    const st = computeStage();
    $("stageStripText").textContent = `Stage ${st.stage} · ${st.name} · ${st.xp} XP`;
    $("moodStripText").textContent = `Mood: ${state.mood.label}`;
    $("growthSummary").textContent = `Stage ${st.stage} · ${st.name} · ${st.eps} episodes · ${st.sleeps} sleep cycles`;
    $("growthBar").value = st.pct;
    const fmt = (n) => (n >= 0 ? `+${n.toFixed(2)}` : n.toFixed(2));
    $("padP").textContent = fmt(state.mood.p);
    $("padA").textContent = fmt(state.mood.a);
    $("padD").textContent = fmt(state.mood.d);
    const domEnergy = Object.entries(state.energyCounts).sort((a, b) => b[1] - a[1])[0]?.[0] || "chill";
    $("energyLabel").textContent = domEnergy;

    // Auto-select sync
    $("autoSelectSwitch").checked = state.autoSelect;
    $("autoSelectStateText").textContent = state.autoSelect ? "ON" : "OFF";
    $("autoSelectTopBtn").textContent = state.autoSelect ? "Auto: ON" : "Auto: OFF";
    $("autoSelectTopBtn").setAttribute("aria-pressed", String(state.autoSelect));
    $("menuAutoToggle").setAttribute("aria-checked", String(state.autoSelect));
    const locked = SKILL_CATALOG.find((s) => s.id === state.lockedSkillId);
    $("activeSkillChip").textContent = locked ? `Locked: ${locked.label}` : (state.autoSelect ? "Auto-Select Ready" : "Manual Mode");
    $("lockedSkillBanner").hidden = !locked;
    if (locked) $("lockedSkillText").textContent = `Locked: ${locked.label}`;

    // Interest Graph bars
    const ranked = rankedInterests();
    const maxScore = Math.max(1, ranked[0]?.score || 1);
    const intHost = $("interestBars");
    intHost.replaceChildren();
    ranked.slice(0, 6).forEach((item) => {
      const row = document.createElement("div");
      row.className = "int-row";
      const lbl = document.createElement("span"); lbl.textContent = item.label;
      const track = document.createElement("div"); track.className = "int-track";
      const fill = document.createElement("div"); fill.className = "int-fill";
      fill.style.width = `${Math.round((item.score / maxScore) * 100)}%`;
      track.appendChild(fill);
      const sc = document.createElement("span"); sc.className = "mono"; sc.textContent = item.score.toFixed(1);
      row.append(lbl, track, sc);
      intHost.appendChild(row);
    });

    // Facts
    const factEntries = Object.entries(state.facts);
    $("factCount").textContent = `${factEntries.length} fact${factEntries.length === 1 ? "" : "s"}`;
    const factsHost = $("profileFacts");
    factsHost.replaceChildren();
    if (!factEntries.length) {
      const p = document.createElement("span"); p.className = "ins-sub"; p.textContent = "Share your name, city, language, or likes — Mia memorizes automatically.";
      factsHost.appendChild(p);
    } else {
      factEntries.forEach(([k, v]) => {
        const chip = document.createElement("span"); chip.className = "fact-chip";
        chip.textContent = v.history?.length ? `${k}: ${v.value} (was ${v.history[v.history.length - 1]})` : `${k}: ${v.value}`;
        factsHost.appendChild(chip);
      });
    }

    // Trend counts
    const tHost = $("trendCounts");
    tHost.replaceChildren();
    Object.entries(state.trendCounts).sort((a, b) => b[1] - a[1]).slice(0, 4).forEach(([id, n]) => {
      const cat = SKILL_CATALOG.find((s) => s.id === id);
      const div = document.createElement("div");
      div.textContent = `${cat?.label || id}: ${n} signals`;
      tHost.appendChild(div);
    });

    // Skills Catalog
    const enabledCount = SKILL_CATALOG.filter((s) => state.enabledSkills[s.id]).length;
    $("enabledSkillsCount").textContent = `${enabledCount}/${SKILL_CATALOG.length} ON`;
    const skHost = $("skillsCatalogList");
    skHost.replaceChildren();
    SKILL_CATALOG.forEach((sk) => {
      const row = document.createElement("div"); row.className = "skill-row";
      const btn = document.createElement("button"); btn.type = "button";
      btn.title = `Lock ${sk.label} skill`;
      const code = document.createElement("span"); code.className = "skill-code"; code.textContent = sk.code;
      btn.append(code, document.createTextNode(sk.label));
      btn.addEventListener("click", () => {
        state.lockedSkillId = state.lockedSkillId === sk.id ? null : sk.id;
        saveState(); renderAll();
      });
      const toggle = document.createElement("input"); toggle.type = "checkbox"; toggle.checked = !!state.enabledSkills[sk.id];
      toggle.setAttribute("aria-label", `Toggle ${sk.label}`);
      toggle.addEventListener("change", () => {
        state.enabledSkills[sk.id] = toggle.checked;
        saveState(); renderAll();
      });
      row.append(btn, toggle);
      skHost.appendChild(row);
    });

    // Custom skills
    const cHost = $("customSkillsList");
    cHost.replaceChildren();
    if (!state.customSkills.length) {
      const empty = document.createElement("span"); empty.className = "ins-sub"; empty.textContent = "None yet — click '+ Teach Skill'.";
      cHost.appendChild(empty);
    } else {
      state.customSkills.forEach((sk) => {
        const chip = document.createElement("span"); chip.className = "fact-chip";
        chip.textContent = `${sk.name} ("${sk.trigger}")`;
        cHost.appendChild(chip);
      });
    }
  }

  // ---- Voice STT & TTS ----
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  let activeRec = null;
  function speakText(text, langCode, onDone) {
    if (!("speechSynthesis" in window)) { onDone?.(); return; }
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    const chosen = $("voiceLangSelect").value;
    u.lang = langCode === "kn" ? "kn-IN" : langCode === "hi" ? "hi-IN" : langCode === "ta" ? "ta-IN" : langCode === "te" ? "te-IN" : langCode === "es" ? "es-ES" : langCode === "ja" ? "ja-JP" : chosen;
    u.onend = () => onDone?.();
    u.onerror = () => onDone?.();
    window.speechSynthesis.speak(u);
  }

  async function sendTurn(text, { fromCall = false } = {}) {
    if (!text.trim()) return;
    appendUserBubble(text);
    const ep = await processMessage(text);
    if (!ep) return;
    appendMessage(ep);
    if (fromCall) {
      $("callCaption").textContent = ep.text;
      $("callStatus").textContent = "Speaking…";
      speakText(ep.text, ep.lang, () => {
        if (callOpen && !callMuted) listenInCall();
      });
    } else if ($("autoSpeakCheck").checked) {
      speakText(ep.text, ep.lang);
    }
  }

  // Single-shot composer mic
  $("micBtn").addEventListener("click", () => {
    if (!SpeechRec) {
      appendMessage({ id: `v_${Date.now()}`, role: "mia", text: "Voice input isn't supported in this browser — try Chrome/Edge, or type below.", lang: "en", skillLabel: "Voice", mood: state.mood.label });
      return;
    }
    if (activeRec) { activeRec.stop(); activeRec = null; $("micBtn").classList.remove("listening"); return; }
    const rec = new SpeechRec();
    rec.lang = $("voiceLangSelect").value;
    rec.interimResults = false;
    activeRec = rec;
    $("micBtn").classList.add("listening");
    rec.onresult = (e) => {
      const spoken = e.results?.[0]?.[0]?.transcript || "";
      if (spoken) sendTurn(spoken);
    };
    rec.onend = () => { activeRec = null; $("micBtn").classList.remove("listening"); };
    rec.onerror = () => { activeRec = null; $("micBtn").classList.remove("listening"); };
    rec.start();
  });

  // ---- Live Voice Call Mode ----
  const callDialog = $("callDialog");
  let callOpen = false;
  let callMuted = false;
  let callTimerId = null;
  let callSeconds = 0;
  let callRec = null;

  function listenInCall() {
    if (!callOpen || callMuted) return;
    if (!SpeechRec) {
      $("callStatus").textContent = "Mic unsupported in this browser";
      $("callSupportNote").textContent = "Use Chrome/Edge for live voice calls, or chat by text.";
      return;
    }
    try { callRec?.stop(); } catch { /* ignore */ }
    const rec = new SpeechRec();
    rec.lang = $("voiceLangSelect").value;
    rec.interimResults = false;
    callRec = rec;
    $("callStatus").textContent = "Listening…";
    $("callOrb").classList.add("active");
    rec.onresult = (e) => {
      const spoken = e.results?.[0]?.[0]?.transcript || "";
      if (spoken) {
        $("callCaption").textContent = `You: "${spoken}"`;
        $("callStatus").textContent = "Thinking…";
        sendTurn(spoken, { fromCall: true });
      }
    };
    rec.onerror = () => { $("callStatus").textContent = "Tap 'Talk Now' to speak"; };
    rec.onend = () => { $("callOrb").classList.remove("active"); };
    rec.start();
  }

  function openCall() {
    callOpen = true;
    callMuted = false;
    callSeconds = 0;
    $("callTimer").textContent = "00:00";
    $("callMuteBtn").textContent = "Mute Mic";
    $("callCaption").textContent = "Say anything in English, ಕನ್ನಡ, हिन्दी, தமிழ், or Español…";
    callDialog.showModal();
    clearInterval(callTimerId);
    callTimerId = setInterval(() => {
      callSeconds += 1;
      const mm = String(Math.floor(callSeconds / 60)).padStart(2, "0");
      const ss = String(callSeconds % 60).padStart(2, "0");
      $("callTimer").textContent = `${mm}:${ss}`;
    }, 1000);
    listenInCall();
  }

  function closeCall() {
    callOpen = false;
    clearInterval(callTimerId);
    try { callRec?.stop(); } catch { /* ignore */ }
    window.speechSynthesis?.cancel();
    $("callOrb").classList.remove("active");
  }
  callDialog.addEventListener("close", () => { callDialog.returnValue = ""; closeCall(); });
  $("startCallTopBtn").addEventListener("click", openCall);
  $("callComposerBtn").addEventListener("click", openCall);
  $("callTapSpeakBtn").addEventListener("click", listenInCall);
  $("callMuteBtn").addEventListener("click", () => {
    callMuted = !callMuted;
    $("callMuteBtn").textContent = callMuted ? "Unmute Mic" : "Mute Mic";
    if (callMuted) { try { callRec?.stop(); } catch { /* ignore */ } $("callStatus").textContent = "Muted"; }
    else listenInCall();
  });

  // ---- + Popover Menu Wiring + Fallbacks ----
  const plusTrigger = $("plusTrigger");
  const plusMenu = $("plusMenu");
  if (!("commandForElement" in HTMLButtonElement.prototype)) {
    plusTrigger.addEventListener("click", () => {
      const open = plusMenu.matches?.(":popover-open");
      if (open) plusMenu.hidePopover?.(); else plusMenu.showPopover?.();
      plusTrigger.setAttribute("aria-expanded", String(!open));
    });
  }
  plusMenu.addEventListener("toggle", (e) => {
    const isOpen = e.newState === "open";
    plusTrigger.setAttribute("aria-expanded", String(isOpen));
    if (isOpen && !CSS.supports("position-area: block-start")) {
      const r = plusTrigger.getBoundingClientRect();
      plusMenu.style.left = `${Math.max(12, r.left)}px`;
      plusMenu.style.top = `${Math.max(12, r.top - plusMenu.offsetHeight - 8)}px`;
    }
  });
  if (!("focusGroup" in HTMLElement.prototype)) {
    const group = plusMenu.querySelector('[focusgroup~="menu"]');
    group.setAttribute("role", "menu");
    group.querySelectorAll("button:not([role])").forEach((b) => b.setAttribute("role", "menuitem"));
  }

  const soonCopy = {
    photo: ["Photo Analysis — Updating Soon", "Direct image upload and vision Q&A are planned for Mia's multimodal backend release (requires login & vision model endpoint)."],
    video: ["Video Analysis — Updating Soon", "Frame-by-frame video understanding and audio transcription are still updating soon."],
    file: ["File Upload & Ask — Updating Soon", "Like guest ChatGPT, you can chat & call unlimited with no login — uploading PDFs/docs for Q&A unlocks once authenticated cloud storage is enabled."],
  };
  plusMenu.querySelectorAll("[data-soon]").forEach((btn) => {
    btn.addEventListener("click", () => {
      plusMenu.hidePopover?.();
      const [title, desc] = soonCopy[btn.dataset.soon];
      $("soonTitle").textContent = title;
      $("soonDesc").textContent = desc;
      $("soonDialog").showModal();
    });
  });
  plusMenu.querySelectorAll("[data-menu-action]").forEach((btn) => {
    btn.addEventListener("click", () => {
      plusMenu.hidePopover?.();
      const act = btn.dataset.menuAction;
      if (act === "call") openCall();
      if (act === "sleep") runSleepConsolidation();
      if (act === "open-skills") showInspectorTab("skills");
      if (act === "teach") $("teachDialog").showModal();
    });
  });
  $("menuAutoToggle").addEventListener("click", () => {
    state.autoSelect = !state.autoSelect;
    saveState(); renderAll();
  });

  // ---- Inspector Tabs & Drawer Controls ----
  let activeInspectorTab = "memory";
  function isInspectorOpen() {
    const mobile = window.innerWidth <= 980;
    return mobile
      ? !$("inspectorDrawer").classList.contains("is-closed")
      : !document.querySelector(".workspace").classList.contains("inspector-hidden");
  }
  function syncInspectorAria() {
    const open = isInspectorOpen();
    $("openSkillsBtn").setAttribute("aria-expanded", String(open && activeInspectorTab === "skills"));
    $("openMemoryBtn").setAttribute("aria-expanded", String(open && activeInspectorTab === "memory"));
  }
  function closeInspector() {
    $("inspectorDrawer").classList.add("is-closed");
    document.querySelector(".workspace").classList.add("inspector-hidden");
    syncInspectorAria();
  }
  function showInspectorTab(tabName) {
    activeInspectorTab = tabName;
    $("inspectorDrawer").classList.remove("is-closed");
    document.querySelector(".workspace").classList.remove("inspector-hidden");
    document.querySelectorAll(".ins-tab").forEach((t) => {
      const on = t.dataset.ins === tabName;
      t.classList.toggle("active", on);
      t.setAttribute("aria-selected", String(on));
    });
    $("paneMemory").hidden = tabName !== "memory";
    $("paneSkills").hidden = tabName !== "skills";
    syncInspectorAria();
  }
  function toggleInspectorTab(tabName) {
    if (isInspectorOpen() && activeInspectorTab === tabName) closeInspector();
    else showInspectorTab(tabName);
  }
  document.querySelectorAll(".ins-tab").forEach((t) => t.addEventListener("click", () => showInspectorTab(t.dataset.ins)));
  $("openSkillsBtn").addEventListener("click", () => toggleInspectorTab("skills"));
  $("openMemoryBtn").addEventListener("click", () => toggleInspectorTab("memory"));
  $("closeInspectorBtn").addEventListener("click", closeInspector);

  // Quick Actions grid
  QUICK_ACTIONS.forEach((qa) => {
    const b = document.createElement("button");
    b.type = "button";
    b.className = `action-pill${qa.crit ? " crit" : ""}`;
    b.textContent = qa.label;
    b.addEventListener("click", () => {
      if (qa.msg === "__SLEEP__") runSleepConsolidation();
      else sendTurn(qa.msg);
    });
    $("quickActionsGrid").appendChild(b);
  });

  // Controls
  $("composerForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const input = $("messageInput");
    const txt = input.value.trim();
    if (!txt) return;
    input.value = "";
    sendTurn(txt);
  });
  $("messageInput").addEventListener("keydown", (e) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      $("composerForm").requestSubmit();
    }
  });
  document.querySelectorAll(".starter").forEach((btn) => btn.addEventListener("click", () => sendTurn(btn.dataset.msg)));
  $("autoSelectTopBtn").addEventListener("click", () => { state.autoSelect = !state.autoSelect; saveState(); renderAll(); });
  $("autoSelectSwitch").addEventListener("change", (e) => { state.autoSelect = e.target.checked; saveState(); renderAll(); });
  $("clearLockedSkillBtn").addEventListener("click", () => { state.lockedSkillId = null; saveState(); renderAll(); });
  $("sleepBtn").addEventListener("click", runSleepConsolidation);
  $("newChatBtn").addEventListener("click", () => {
    $("chatFeed").replaceChildren();
    appendMessage({ id: `hi_${Date.now()}`, role: "mia", text: "Fresh start! Don't worry, I still remember what you've told me before.", lang: "en", skillLabel: "Chat", mood: state.mood.label });
  });
  $("teachSkillPanelBtn").addEventListener("click", () => $("teachDialog").showModal());
  $("teachDialog").addEventListener("close", () => {
    const val = $("teachDialog").returnValue;
    $("teachDialog").returnValue = "";
    if (val !== "save") return;
    const name = $("teachName").value.trim();
    const trigger = $("teachTrigger").value.trim();
    const device = $("teachDevice").value;
    const action = $("teachAction").value.trim();
    if (name && trigger && action) {
      state.customSkills.push({ name, trigger, device, action });
      saveState(); renderAll();
      appendMessage({ id: `sk_${Date.now()}`, role: "mia", text: `Got it, I've picked up "${name}". Just say "${trigger}" whenever you want me to run it.`, lang: "en", skillLabel: "Taught Skill", mood: state.mood.label });
    }
  });
  $("optInTrendsCheck").addEventListener("change", (e) => { state.optInTrends = e.target.checked; saveState(); });
  $("brainModeSelect").addEventListener("change", (e) => {
    state.brainMode = e.target.value;
    $("serverConfigWrap").hidden = state.brainMode !== "server";
    $("modeBadge").textContent = state.brainMode === "server" ? "Self-Hosted Backend Mode" : "Guest · Unlimited · No login";
    saveState();
  });
  $("serverUrlInput").addEventListener("change", (e) => { state.serverUrl = e.target.value.trim(); saveState(); });
  $("exportMemBtn").addEventListener("click", () => {
    const blob = new Blob([JSON.stringify(state, null, 2)], { type: "application/json" });
    const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "mia-core-memory.json"; a.click();
  });
  $("resetMemBtn").addEventListener("click", () => {
    localStorage.removeItem(STORAGE_KEY);
    state = defaultState();
    renderAll();
    appendMessage({ id: `rst_${Date.now()}`, role: "mia", text: "Clean slate — starting fresh from day one. Tell me about yourself again?", lang: "en", skillLabel: "Reset", mood: "calm" });
  });

  // Restore saved chat preview? Keep welcome card fresh; render live sidebar immediately.
  if (window.innerWidth <= 980) $("inspectorDrawer").classList.add("is-closed");
  syncInspectorAria();
  renderAll();
  if (location.hash === "#call") {
    setTimeout(openCall, 250);
  }
})();
