(() => {
  const STORAGE_KEY = "mia_guest_core_memory_v1";
  const HALF_LIFE_HOURS = 168;

  const SKILL_MATCHERS = [
    { id: "web_search", label: "Web Search", keywords: ["search", "google", "look up", "latest", "news"], reply: "Tell me what you want to check and I'll narrow it down for you." },
    { id: "social_media", label: "Social Media", keywords: ["instagram", "ig", "reels", "tiktok", "youtube", "shorts", "caption", "hook", "viral"], reply: "Try opening the first two seconds with a punchy contrast, then show it live and end with one short line." },
    { id: "reverse_engineering", label: "Reverse Engineering", keywords: ["reverse engineer", "decompile", "apk", "binary", "protocol", "packet"], reply: "Send over the flow, endpoint, or APK detail you're digging into and we'll trace it together." },
    { id: "coding_systems", label: "Coding & Systems", keywords: ["code", "debug", "refactor", "bug", "python", "kotlin", "javascript", "api", "script", "git", "app", "android app", "robotics"], reply: "Drop the bug or idea you're building — let's sort it out." },
    { id: "device_control", label: "Device & IoT", keywords: ["android", "phone", "light", "lamp", "battery", "volume", "door", "iot", "smart home", "device"], reply: "I've got phone & home controls ready (preview numbers here until you link your phone)." },
    { id: "security_safety", label: "Security & Safety", keywords: ["security", "ruleset", "protect", "audit", "firewall", "token", "encrypt", "safe"], reply: "Got your back — anything risky always waits for your okay first." },
    { id: "writing_design", label: "Writing & Design", keywords: ["design", "ui", "ux", "layout", "copy", "rewrite", "docs", "wiki", "poster", "logo", "canva"], reply: "Paste what you're drafting and I'll help tighten it up." },
    { id: "analytics_strategy", label: "Analytics & Strategy", keywords: ["analytics", "metrics", "growth", "strategy", "kpi", "retention", "algorithm"], reply: "Tell me the number you're trying to move and who you're reaching." },
    { id: "financial_analysis", label: "Financial Analysis", keywords: ["finance", "financial", "budget", "revenue", "expense", "profit", "roi", "margin"], reply: "Happy to walk through the numbers — I'll never touch real money without your say-so." },
  ];

  const SCRIPT_RANGES = [
    ["kn", 0x0c80, 0x0cff], ["hi", 0x0900, 0x097f], ["ta", 0x0b80, 0x0bff],
    ["te", 0x0c00, 0x0c7f], ["ml", 0x0d00, 0x0d7f], ["bn", 0x0980, 0x09ff],
    ["es", 0, -1], ["ja", 0x3040, 0x30ff], ["zh", 0x4e00, 0x9fff],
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
  };

  const $ = (id) => document.getElementById(id);
  const lcFeed = $("lcFeed");
  if (!lcFeed) return;

  function defaultState() {
    return {
      episodes: [],
      facts: {},
      interests: {},
      trendCounts: { coding_systems: 18, device_control: 14, social_media: 12, web_search: 9, writing_design: 7 },
      customSkills: [],
      enabledSkills: {},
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

  function loadState() {
    try {
      const raw = localStorage.getItem(STORAGE_KEY);
      if (!raw) return defaultState();
      return { ...defaultState(), ...JSON.parse(raw) };
    } catch {
      return defaultState();
    }
  }
  function saveState() {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(state));
    } catch { /* ignore quota issues */ }
  }
  let state = loadState();

  function pick(list) {
    return list[Math.floor(Math.random() * list.length)];
  }
  function matchesKeyword(haystack, kw) {
    const escaped = kw.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
    return new RegExp(`\\b${escaped}\\b`, "i").test(haystack);
  }
  function detectLang(text) {
    for (const ch of text) {
      const cp = ch.codePointAt(0);
      for (const [lang, lo, hi] of SCRIPT_RANGES) {
        if (lo >= 0 && cp >= lo && cp <= hi) return lang;
      }
    }
    const low = text.toLowerCase();
    if (/\b(hola|gracias|por favor)\b/.test(low)) return "es";
    if (/\b(bonjour|merci|salut)\b/.test(low)) return "fr";
    return "en";
  }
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
    return SKILL_MATCHERS
      .map((s) => ({ id: s.id, label: s.label, score: +decayScore(state.interests[s.id], now).toFixed(2) }))
      .sort((a, b) => b.score - a.score);
  }
  function upsertFact(pred, value) {
    const clean = value.trim().replace(/[.,;!?]+$/, "");
    if (!clean) return false;
    const prev = state.facts[pred];
    if (prev && prev.value.toLowerCase() === clean.toLowerCase()) return false;
    const history = prev ? [...(prev.history || []), prev.value].slice(-5) : [];
    state.facts[pred] = { value: clean, history };
    return true;
  }
  function extractFacts(text) {
    const added = [];
    const nameM = text.match(/(?:my name is|call me|i am)\s+([A-Za-z][A-Za-z'-]*(?:\s+(?!and\b|from\b|in\b|living\b)[A-Za-z'-]+)?)/i);
    if (nameM && !/^(really|so|very|tired|happy|sad|angry|frustrated|confused)$/i.test(nameM[1].trim())) {
      if (upsertFact("name", nameM[1])) added.push(["name", nameM[1].trim()]);
    }
    const cityM = text.match(/(?:i live in|i moved to|i am from)\s+([A-Za-z][A-Za-z'-]*(?:\s+(?!and\b|but\b)[A-Za-z'-]+)?)/i);
    if (cityM && upsertFact("city", cityM[1])) added.push(["city", cityM[1].trim()]);
    const dislikeM = text.match(/(?:i (?:don'?t|do not) like|i hate)\s+([^.,;!?]{2,36})/i);
    if (dislikeM) {
      const val = dislikeM[1].trim();
      const prev = state.facts.dislikes?.value ? `${state.facts.dislikes.value}, ${val}` : val;
      upsertFact("dislikes", prev);
      added.push(["dislikes", val]);
      SKILL_MATCHERS.forEach((s) => {
        if (s.keywords.some((k) => matchesKeyword(val, k))) boostInterest(s.id, -0.85);
      });
    }
    const likeM = text.match(/(?:i love|i like|interested in)\s+([^.,;!?]{2,40})/i);
    if (likeM) {
      const val = likeM[1].trim();
      const prev = state.facts.likes?.value ? state.facts.likes.value.split(", ") : [];
      if (!prev.map((x) => x.toLowerCase()).includes(val.toLowerCase())) {
        prev.push(val);
        upsertFact("likes", prev.slice(-8).join(", "));
        added.push(["likes", val]);
      }
      SKILL_MATCHERS.forEach((s) => {
        if (s.keywords.some((k) => matchesKeyword(val, k))) boostInterest(s.id, 1.0);
      });
    }
    return added;
  }

  function buildReply(text) {
    const low = text.toLowerCase();
    const lang = detectLang(text);
    const added = extractFacts(text);
    const matched = SKILL_MATCHERS.filter((s) => s.keywords.some((k) => matchesKeyword(text, k)));
    matched.forEach((s) => boostInterest(s.id, 0.45));
    state.totalSignals += 1;

    const userName = state.facts.name?.value;
    const city = state.facts.city?.value;
    const hiName = userName ? `, ${userName}` : "";

    let reply = "";
    let skillTag = matched.map((s) => s.label).join(", ") || "Chat";

    if (/\bunlock\b.*\bdoor\b/.test(low)) {
      reply = `Hold on${hiName} — unlocking the door is a big deal. Open Full Chat to review and confirm that one safely.`;
      skillTag = "Safety Check";
    } else if (/\b(pay|transfer money|send money|buy)\b/.test(low)) {
      reply = `I never touch money without checking with you first. Open Full Chat for the confirmation card.`;
      skillTag = "Safety Check";
    } else if (low.includes("battery")) {
      boostInterest("device_control", 0.35);
      reply = "Looks like you're at 84% right now — plenty left. (Preview number until you link your phone.)";
      skillTag = "Device & IoT";
    } else if (low.includes("light") || low.includes("lamp")) {
      boostInterest("device_control", 0.35);
      reply = low.includes("off") ? "Living room light's off now." : "Turned the living room light on for you.";
      skillTag = "Device & IoT";
    } else if (low.includes("what do you remember") || low.includes("about me")) {
      const bits = [];
      if (state.facts.name) bits.push(`your name is ${state.facts.name.value}`);
      if (state.facts.city) bits.push(`you're in ${state.facts.city.value}`);
      if (state.facts.likes) bits.push(`you're into ${state.facts.likes.value}`);
      reply = bits.length ? `I remember ${bits.join(", ")}.` : "Nothing saved yet — tell me your name, city, or what you love.";
      skillTag = "Core Memory";
    } else if (/\b(are you an? ai|are you real|are you a robot|are you human|bot)\b/.test(low)) {
      reply = pick([
        `Haha, I'm just Mia${hiName} — keeping things easy and real, not like a stiff script. What's up today?`,
        `No robotic speeches from me${hiName}. Just Mia — tell me what's on your mind.`,
      ]);
    } else if (/\b(how are you|how's it going|whats up|what's up|sup)\b/.test(low)) {
      reply = pick([
        `Pretty good${hiName}, just hanging out. How's your day going?`,
        city ? `All good here! How are things over in ${city}?` : `Doing great — what are you working on today?`,
      ]);
    } else if (/\b(thank you|thanks|tysm|thx)\b/.test(low)) {
      reply = pick([`Anytime${hiName}!`, `Always got you${hiName}.`]);
    } else if (low.includes("photo") || low.includes("video") || low.includes("upload")) {
      reply = "I can't peek at photos, videos, or files just yet — that part's updating soon. Text and voice calls work unlimited right now.";
    } else {
      const parts = [];
      const newName = added.find(([k]) => k === "name")?.[1];
      const newCity = added.find(([k]) => k === "city")?.[1];
      const newLike = added.find(([k]) => k === "likes")?.[1];
      const newDislike = added.find(([k]) => k === "dislikes")?.[1];
      if (newName && newCity && newLike) {
        parts.push(`Nice to meet you, ${newName}! ${newCity}'s awesome — and ${newLike}? Love that.`);
      } else {
        if (newName) parts.push(`Nice to meet you, ${newName}!`);
        if (newCity) parts.push(`${newCity}'s a great spot.`);
        if (newLike) parts.push(`Cool that you're into ${newLike}.`);
        if (newDislike) parts.push(`Fair enough, I'll skip ${newDislike}.`);
      }
      if (!parts.length && !matched.length && /\b(hi|hello|hey|ನಮಸ್ಕಾರ|नमस्ते|வணக்கம்|నమస్కారం|hola|bonjour|こんにちは)\b/i.test(text)) {
        parts.push(`${GREETINGS[lang] || GREETINGS.en} What's on your mind?`);
      }
      if (matched.length && !(newName && newCity && newLike)) {
        parts.push(matched[0].reply);
      }
      reply = parts.join(" ").trim() || pick([
        `Yeah, I get that${hiName}. Tell me a bit more?`,
        `Ooh interesting${hiName} — what's next with it?`,
        `I'm with you${hiName}. Keep going.`,
      ]);
    }

    state.episodes.push({ user: text, mia: reply, skill: matched[0]?.id || null, ts: Date.now() });
    if (state.episodes.length > 200) state.episodes = state.episodes.slice(-200);
    saveState();
    return { reply, lang, skillTag, skillId: matched[0]?.id || null };
  }

  function renderMemoryMini() {
    const factsHost = $("lcFacts");
    const intHost = $("lcInterests");
    const entries = Object.entries(state.facts);
    $("lcFactCount").textContent = `${entries.length} saved`;
    factsHost.replaceChildren();
    if (!entries.length) {
      const sp = document.createElement("span");
      sp.className = "lc-empty";
      sp.textContent = "Say your name, city, or what you love — Mia remembers it locally.";
      factsHost.appendChild(sp);
    } else {
      entries.forEach(([k, v]) => {
        const chip = document.createElement("span");
        chip.className = "lc-fact-chip";
        chip.textContent = `${k}: ${v.value}`;
        factsHost.appendChild(chip);
      });
    }

    const ranked = rankedInterests().slice(0, 4);
    const maxS = Math.max(1, ranked[0]?.score || 1);
    intHost.replaceChildren();
    ranked.forEach((item) => {
      const row = document.createElement("div");
      row.className = "lc-int-row";
      const lbl = document.createElement("span");
      lbl.textContent = item.label;
      const track = document.createElement("div");
      track.className = "lc-int-track";
      const fill = document.createElement("div");
      fill.className = "lc-int-fill";
      fill.style.width = `${Math.round((item.score / maxS) * 100)}%`;
      track.appendChild(fill);
      const val = document.createElement("span");
      val.className = "mono";
      val.textContent = item.score.toFixed(1);
      row.append(lbl, track, val);
      intHost.appendChild(row);
    });
  }

  function appendBubble(role, text, metaObj) {
    const row = document.createElement("div");
    row.className = `lc-msg ${role}`;
    const bub = document.createElement("div");
    bub.className = "lc-bubble";
    bub.textContent = text;
    row.appendChild(bub);
    if (role === "mia" && metaObj) {
      const meta = document.createElement("div");
      meta.className = "lc-msg-meta";
      const tag = document.createElement("span");
      tag.textContent = `${metaObj.lang} · ${metaObj.skillTag}`;
      const up = document.createElement("button");
      up.type = "button";
      up.className = "lc-fb";
      up.textContent = "👍";
      up.title = "More like this";
      up.addEventListener("click", () => {
        if (metaObj.skillId) boostInterest(metaObj.skillId, 1.0);
        up.classList.add("active");
        saveState();
        renderMemoryMini();
      });
      meta.append(tag, up);
      row.appendChild(meta);
    }
    lcFeed.appendChild(row);
    lcFeed.scrollTop = lcFeed.scrollHeight;
  }

  function sendChatTurn(raw, { fromCall = false } = {}) {
    const text = raw.trim();
    if (!text) return;
    appendBubble("user", text);
    const out = buildReply(text);
    appendBubble("mia", out.reply, out);
    renderMemoryMini();
    if (fromCall) {
      $("vcCaption").textContent = out.reply;
      $("vcStatus").textContent = "Speaking…";
      speak(out.reply, out.lang, () => {
        if (callActive && !callMuted) startListening();
      });
    }
  }

  // Composer form & starters
  $("lcForm").addEventListener("submit", (e) => {
    e.preventDefault();
    const inp = $("lcInput");
    const v = inp.value.trim();
    if (!v) return;
    inp.value = "";
    sendChatTurn(v);
  });
  document.querySelectorAll(".lc-starter").forEach((b) => {
    b.addEventListener("click", () => sendChatTurn(b.dataset.msg));
  });

  // + Popover Menu (declarative commandfor + fallback)
  const lcPlusBtn = $("lcPlusBtn");
  const lcPlusMenu = $("lcPlusMenu");
  if (!("commandForElement" in HTMLButtonElement.prototype)) {
    lcPlusBtn.addEventListener("click", () => {
      const open = lcPlusMenu.matches?.(":popover-open");
      if (open) lcPlusMenu.hidePopover?.(); else lcPlusMenu.showPopover?.();
    });
  }
  lcPlusMenu.addEventListener("toggle", (e) => {
    const open = e.newState === "open";
    lcPlusBtn.setAttribute("aria-expanded", String(open));
    if (open && !CSS.supports("position-area: block-start")) {
      const r = lcPlusBtn.getBoundingClientRect();
      lcPlusMenu.style.left = `${Math.max(12, r.left)}px`;
      lcPlusMenu.style.top = `${Math.max(12, r.top - lcPlusMenu.offsetHeight - 8)}px`;
    }
  });
  const soonCopy = {
    photo: ["Photo Analysis — Updating Soon", "Direct image upload and vision Q&A are coming in Mia's multimodal backend release (requires login & vision endpoint)."],
    video: ["Video Analysis — Updating Soon", "Frame-by-frame video understanding and audio transcription are still updating soon."],
    file: ["Upload File & Ask — Updating Soon", "Like guest ChatGPT, chat and voice calls are unlimited with no login — uploading files unlocks once cloud storage is enabled."],
  };
  lcPlusMenu.querySelectorAll("[data-soon]").forEach((btn) => {
    btn.addEventListener("click", () => {
      lcPlusMenu.hidePopover?.();
      const [t, d] = soonCopy[btn.dataset.soon];
      $("landingSoonTitle").textContent = t;
      $("landingSoonDesc").textContent = d;
      $("landingSoonDialog").showModal();
    });
  });
  lcPlusMenu.querySelectorAll("[data-lc-action]").forEach((btn) => {
    btn.addEventListener("click", () => {
      lcPlusMenu.hidePopover?.();
      if (btn.dataset.lcAction === "call") {
        $("voice-call").scrollIntoView({ behavior: "smooth" });
        startCall();
      }
      if (btn.dataset.lcAction === "sleep") {
        state.sleepCycles += 1;
        saveState();
        appendBubble("mia", `Just took a quick rest and sorted through our ${state.episodes.length} chat(s).`, { lang: "en", skillTag: "Sleep Cycle", skillId: null });
      }
    });
  });

  // ---- Voice STT / TTS & Inline Calling Section ----
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  let micRec = null;
  let callRec = null;
  let callActive = false;
  let callMuted = false;
  let callSeconds = 0;
  let callTimer = null;

  function langTag(code) {
    const map = { kn: "kn-IN", hi: "hi-IN", ta: "ta-IN", te: "te-IN", ml: "ml-IN", bn: "bn-IN", es: "es-ES", fr: "fr-FR", ja: "ja-JP" };
    return map[code] || $("vcLangSelect").value;
  }
  function speak(text, langCode, onDone) {
    if (!("speechSynthesis" in window)) { onDone?.(); return; }
    window.speechSynthesis.cancel();
    const u = new SpeechSynthesisUtterance(text);
    u.lang = langTag(langCode);
    u.onend = () => onDone?.();
    u.onerror = () => onDone?.();
    window.speechSynthesis.speak(u);
  }

  $("lcMicBtn").addEventListener("click", () => {
    if (!SpeechRec) {
      appendBubble("mia", "Voice input isn't supported in this browser — try Chrome or Edge, or type below.", { lang: "en", skillTag: "Voice", skillId: null });
      return;
    }
    if (micRec) { micRec.stop(); micRec = null; $("lcMicBtn").classList.remove("listening"); return; }
    const rec = new SpeechRec();
    rec.lang = $("vcLangSelect").value;
    rec.interimResults = false;
    micRec = rec;
    $("lcMicBtn").classList.add("listening");
    rec.onresult = (e) => {
      const spoken = e.results?.[0]?.[0]?.transcript || "";
      if (spoken) sendChatTurn(spoken);
    };
    rec.onerror = () => { micRec = null; $("lcMicBtn").classList.remove("listening"); };
    rec.onend = () => { micRec = null; $("lcMicBtn").classList.remove("listening"); };
    rec.start();
  });

  function setCallVisual(active, statusText) {
    $("vcOrb").classList.toggle("active", active);
    $("vcWaves").classList.toggle("active", active);
    $("vcStatus").textContent = statusText;
    $("vcStartBtn").hidden = callActive;
    $("vcMuteBtn").hidden = !callActive;
    $("vcTalkBtn").hidden = !callActive;
    $("vcEndBtn").hidden = !callActive;
  }

  function startListening() {
    if (!callActive || callMuted) return;
    if (!SpeechRec) {
      setCallVisual(false, "Mic unsupported here — use Chrome/Edge or chat above");
      $("vcCaption").textContent = "Your browser doesn't expose Web SpeechRecognition yet. Try Chrome or Edge for live hands-free voice, or keep chatting in the box above.";
      return;
    }
    try { callRec?.stop(); } catch { /* ignore */ }
    const rec = new SpeechRec();
    rec.lang = $("vcLangSelect").value;
    rec.interimResults = false;
    callRec = rec;
    setCallVisual(true, "Listening…");
    rec.onresult = (e) => {
      const spoken = e.results?.[0]?.[0]?.transcript || "";
      if (spoken) {
        $("vcCaption").textContent = `You: "${spoken}"`;
        $("vcStatus").textContent = "Thinking…";
        sendChatTurn(spoken, { fromCall: true });
      }
    };
    rec.onerror = () => setCallVisual(false, "Tap 'Talk Now' to speak");
    rec.onend = () => {
      if (callActive && $("vcStatus").textContent === "Listening…") {
        $("vcOrb").classList.remove("active");
        $("vcWaves").classList.remove("active");
      }
    };
    rec.start();
  }

  function startCall() {
    if (callActive) return;
    callActive = true;
    callMuted = false;
    callSeconds = 0;
    $("vcTimer").textContent = "00:00";
    $("vcMuteBtn").textContent = "Mute Mic";
    $("vcCaption").textContent = "Hey! I'm listening — say anything in English, ಕನ್ನಡ, हिन्दी, தமிழ், or Español.";
    clearInterval(callTimer);
    callTimer = setInterval(() => {
      callSeconds += 1;
      const mm = String(Math.floor(callSeconds / 60)).padStart(2, "0");
      const ss = String(callSeconds % 60).padStart(2, "0");
      $("vcTimer").textContent = `${mm}:${ss}`;
    }, 1000);
    setCallVisual(true, "Connecting…");
    startListening();
  }

  function endCall() {
    callActive = false;
    callMuted = false;
    clearInterval(callTimer);
    try { callRec?.stop(); } catch { /* ignore */ }
    window.speechSynthesis?.cancel();
    setCallVisual(false, "Ready to call");
    $("vcCaption").textContent = "Call ended. Hit Start Voice Call anytime to talk again.";
  }

  $("vcStartBtn").addEventListener("click", startCall);
  $("vcEndBtn").addEventListener("click", endCall);
  $("vcTalkBtn").addEventListener("click", startListening);
  $("vcMuteBtn").addEventListener("click", () => {
    callMuted = !callMuted;
    $("vcMuteBtn").textContent = callMuted ? "Unmute Mic" : "Mute Mic";
    if (callMuted) {
      try { callRec?.stop(); } catch { /* ignore */ }
      setCallVisual(false, "Muted");
    } else {
      startListening();
    }
  });
  $("lcJumpCallBtn").addEventListener("click", () => {
    $("voice-call").scrollIntoView({ behavior: "smooth" });
    startCall();
  });

  renderMemoryMini();
})();
