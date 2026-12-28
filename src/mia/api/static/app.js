(() => {
  const stageNames = ["Prenatal", "Newborn", "Child", "Learner", "Partner"];
  const params = new URLSearchParams(window.location.search);
  const urlToken = params.get("token");
  if (urlToken) {
    sessionStorage.setItem("mia_bridge_token", urlToken);
  }
  const bridgeToken = sessionStorage.getItem("mia_bridge_token") || "";

  let currentTab = "facts";
  let killed = false;
  let activeConfirmId = null;
  let ttsEnabled = false;
  let deferredInstallPrompt = null;
  let ws = null;
  let reconnectAttempt = 0;

  const $ = (id) => document.getElementById(id);

  function showBanner(text, isError = false) {
    const banner = $("statusBanner");
    $("statusBannerText").textContent = text;
    banner.classList.toggle("error", isError);
    banner.hidden = false;
  }

  function hideBanner() {
    $("statusBanner").hidden = true;
  }

  function speakText(text) {
    if (!ttsEnabled || !("speechSynthesis" in window)) return;
    try {
      window.speechSynthesis.cancel();
      const utt = new SpeechSynthesisUtterance(text);
      utt.rate = 1.0;
      window.speechSynthesis.speak(utt);
    } catch {
      // Ignore synthesis errors on restricted devices.
    }
  }

  function addMessage(role, text, meta = "", episodeId = null) {
    const feed = $("chatFeed");
    const box = document.createElement("div");
    box.className = `msg ${role}`;
    const body = document.createElement("div");
    body.textContent = text;
    box.appendChild(body);

    if (meta || (role === "mia" && episodeId)) {
      const footer = document.createElement("div");
      footer.className = "msg-footer";
      const m = document.createElement("span");
      m.className = "meta";
      m.textContent = meta;
      footer.appendChild(m);

      if (role === "mia" && episodeId) {
        const group = document.createElement("span");
        group.className = "fb-group";
        [
          ["+", 1.0, "Helpful response"],
          ["-", -1.0, "Needs improvement"],
        ].forEach(([label, score, aria]) => {
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = "fb-btn";
          btn.textContent = label;
          btn.setAttribute("aria-label", aria);
          btn.addEventListener("click", async () => {
            try {
              await api(`/api/episodes/${encodeURIComponent(episodeId)}/feedback`, {
                method: "POST",
                body: JSON.stringify({ score }),
              });
              group.querySelectorAll(".fb-btn").forEach((b) => b.classList.remove("active"));
              btn.classList.add("active");
              showBanner(score > 0 ? "Feedback saved — reinforced episode memory." : "Feedback saved — Mia will reflect on this.");
            } catch (err) {
              showBanner(`Could not save feedback: ${err.message}`, true);
            }
          });
          group.appendChild(btn);
        });
        footer.appendChild(group);
      }
      box.appendChild(footer);
    }

    feed.appendChild(box);
    feed.scrollTop = feed.scrollHeight;
  }

  async function api(path, opts = {}) {
    const headers = { "Content-Type": "application/json", ...(opts.headers || {}) };
    if (bridgeToken) {
      headers.Authorization = `Bearer ${bridgeToken}`;
    }
    const res = await fetch(path, { ...opts, headers });
    let data = null;
    try {
      data = await res.json();
    } catch {
      data = null;
    }
    if (!res.ok) {
      const detail = data?.detail || data?.message || `HTTP ${res.status}`;
      throw new Error(detail);
    }
    return data;
  }

  async function refreshAll() {
    try {
      const [status, devData, memData, cfmData, auditData] = await Promise.all([
        api("/api/status"),
        api("/api/devices"),
        api("/api/memory"),
        api("/api/confirmations"),
        api("/api/audit?limit=30"),
      ]);
      renderStatus(status);
      renderDevices(devData.devices || []);
      renderMemoryTab(memData, cfmData.pending || [], auditData.events || []);
    } catch (err) {
      showBanner(`Unable to reach Mia server: ${err.message}`, true);
    }
  }

  function renderStatus(s) {
    const g = s.growth;
    const m = s.mood;
    killed = Boolean(s.safety.kill_switch_active);

    if (s.version) {
      $("versionTag").textContent = `v${s.version}`;
    }
    $("stageBadge").textContent = `Stage ${g.stage} · ${g.stage_name}`;
    $("moodBadge").textContent = `Mood: ${m.mood_label}`;
    $("providerBadge").textContent = `Brain: ${s.llm_provider}`;
    $("xpText").textContent = `${g.experience_points} XP`;
    $("safetyState").textContent = killed ? "KILL SWITCH ACTIVE" : "Safety Armed";
    $("killBtn").textContent = killed ? "Resume Mia" : "Kill Switch";
    $("miaOrb").classList.toggle("killed", killed);

    const timeline = $("stageTimeline");
    timeline.replaceChildren();
    stageNames.forEach((name, idx) => {
      const node = document.createElement("div");
      node.className = "stage-node" + (idx === g.stage ? " active" : idx < g.stage ? " done" : "");
      node.textContent = `S${idx} ${name}`;
      timeline.appendChild(node);
    });

    const pct = Math.round(g.progress_to_next * 100);
    $("stageProgress").value = pct;
    $("progressPct").textContent = `${pct}%`;
    $("nextStageText").textContent = g.next_stage_name
      ? `Next: ${g.next_stage_name}`
      : "Peak Autonomous Partner Reached";

    const metrics = $("metricsGrid");
    metrics.replaceChildren();
    [
      ["Episodes", g.episodes_total],
      ["Facts", g.semantic_facts_active],
      ["Skills", `${g.skills_verified}/${g.skills_total}`],
      ["Sleeps", g.sleep_cycles],
    ].forEach(([label, val]) => {
      const box = document.createElement("div");
      box.className = "metric-box";
      const strong = document.createElement("strong");
      strong.textContent = String(val);
      const span = document.createElement("span");
      span.textContent = String(label);
      box.append(strong, span);
      metrics.appendChild(box);
    });

    const pad = $("padBars");
    pad.replaceChildren();
    [
      ["Pleasure", m.pleasure],
      ["Arousal", m.arousal],
      ["Dominance", m.dominance],
    ].forEach(([label, val]) => {
      const row = document.createElement("div");
      row.className = "pad-row";
      const name = document.createElement("span");
      name.textContent = label;
      const meter = document.createElement("meter");
      meter.min = -1;
      meter.max = 1;
      meter.value = val;
      const num = document.createElement("span");
      num.textContent = Number(val).toFixed(2);
      row.append(name, meter, num);
      pad.appendChild(row);
    });

    const cur = $("curriculumList");
    cur.replaceChildren();
    (g.curriculum || []).forEach((item) => {
      const li = document.createElement("li");
      li.textContent = item;
      cur.appendChild(li);
    });
  }

  async function runDeviceAction(deviceId, action, actionParams = {}) {
    try {
      const res = await api("/api/devices/action", {
        method: "POST",
        body: JSON.stringify({ device_id: deviceId, action, params: actionParams }),
      });
      if (res.requires_confirmation && res.confirmation) {
        openConfirmDialog(res.confirmation.id, res.confirmation.reason);
      } else {
        addMessage("mia", res.message || `${deviceId}.${action}: ${res.ok ? "ok" : "failed"}`, `Device · ${deviceId}`);
      }
      await refreshAll();
    } catch (err) {
      showBanner(`Device command failed: ${err.message}`, true);
    }
  }

  function renderDevices(devices) {
    const host = $("deviceList");
    host.replaceChildren();
    $("deviceCountHint").textContent = `${devices.length} online · Android · iOS · Desktop · IoT · MCP`;

    const skillSelect = $("skillDevice");
    const existingIds = new Set(Array.from(skillSelect.options).map((o) => o.value));
    devices.forEach((d) => {
      if (!existingIds.has(d.id)) {
        const opt = document.createElement("option");
        opt.value = d.id;
        opt.textContent = `${d.name} (${d.id})`;
        skillSelect.appendChild(opt);
      }
    });

    devices.forEach((d) => {
      const card = document.createElement("div");
      card.className = "device-card";
      const h4 = document.createElement("h4");
      const title = document.createElement("span");
      title.textContent = d.name;
      const status = document.createElement("span");
      status.style.color = d.online ? "var(--emerald)" : "var(--danger)";
      status.textContent = d.online ? "ONLINE" : "OFFLINE";
      h4.append(title, status);
      const meta = document.createElement("p");
      meta.textContent = `${d.id} · ${d.kind} · ${d.driver} · ${d.capabilities.length} cap(s)`;
      card.append(h4, meta);

      const capNames = new Set(d.capabilities.map((c) => c.name));
      const actionsRow = document.createElement("div");
      actionsRow.className = "device-actions";
      const quick = [];
      if (capNames.has("battery")) quick.push(["Battery", "battery", {}]);
      if (capNames.has("status")) quick.push(["Status", "status", {}]);
      if (capNames.has("set_light")) quick.push(["Light On", "set_light", { entity_id: "light.living_room", state: "on" }]);
      if (capNames.has("lock_door")) quick.push(["Lock Door", "lock_door", { entity_id: "lock.front_door" }]);
      if (capNames.has("unlock_door")) quick.push(["Unlock Door", "unlock_door", { entity_id: "lock.front_door" }]);

      quick.forEach(([label, act, actParams]) => {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = act === "unlock_door" ? "btn danger" : "btn secondary";
        btn.textContent = label;
        btn.addEventListener("click", () => runDeviceAction(d.id, act, actParams));
        actionsRow.appendChild(btn);
      });
      if (quick.length) {
        card.appendChild(actionsRow);
      }
      host.appendChild(card);
    });
  }

  function renderMemoryTab(mem, pending, events) {
    const body = $("memoryBody");
    body.replaceChildren();

    if (currentTab === "facts") {
      const items = mem.facts_active || [];
      if (!items.length) {
        const empty = document.createElement("div");
        empty.className = "entry";
        empty.textContent = "No semantic facts stored yet. Share your name, city, or language preference!";
        body.appendChild(empty);
        return;
      }
      items.forEach((f) => {
        const el = document.createElement("div");
        el.className = "entry";
        el.textContent = `${f.subject} · ${f.predicate.replaceAll("_", " ")} → ${f.object} (conf ${Math.round(f.confidence * 100)}%)`;
        body.appendChild(el);
      });
    } else if (currentTab === "skills") {
      const items = mem.skills || [];
      if (!items.length) {
        const empty = document.createElement("div");
        empty.className = "entry";
        empty.textContent = "No skills yet. Click 'Teach Skill' or repeat successful actions and run Sleep Consolidate.";
        body.appendChild(empty);
        return;
      }
      items.forEach((s) => {
        const el = document.createElement("div");
        el.className = "entry";
        el.textContent = `${s.name} (v${s.version}, ${s.origin}, ${s.verified ? "verified" : "draft"}) — triggers: ${s.trigger_phrases.join(", ")}`;
        body.appendChild(el);
      });
    } else if (currentTab === "confirm") {
      if (!pending.length) {
        const empty = document.createElement("div");
        empty.className = "entry";
        empty.textContent = "No pending safety confirmations.";
        body.appendChild(empty);
        return;
      }
      pending.forEach((c) => {
        const el = document.createElement("div");
        el.className = "entry";
        el.textContent = `${c.id}: ${c.reason} `;
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "btn danger";
        btn.textContent = "Review";
        btn.addEventListener("click", () => openConfirmDialog(c.id, c.reason));
        el.appendChild(btn);
        body.appendChild(el);
      });
    } else {
      events.forEach((ev) => {
        const el = document.createElement("div");
        el.className = "entry";
        el.textContent = `[${ev.category}] ${ev.event}`;
        body.appendChild(el);
      });
    }
  }

  function openConfirmDialog(id, reason) {
    activeConfirmId = id;
    $("confirmReason").textContent = reason;
    if (!$("confirmDialog").open) {
      $("confirmDialog").showModal();
    }
  }

  async function sendMessage(text) {
    addMessage("user", text);
    try {
      const resp = await api("/api/chat", {
        method: "POST",
        body: JSON.stringify({ message: text }),
      });
      const t = resp.thought;
      const meta = `lang=${resp.language} · intent=${t.intent} · mode=${t.mode} · mood=${t.mia_affect.mood_label}` +
        (resp.promoted_to ? ` · ★ PROMOTED: ${resp.promoted_to}` : "");
      addMessage("mia", resp.reply, meta, resp.episode_id);
      speakText(resp.reply);
      if (resp.pending_confirmations && resp.pending_confirmations.length) {
        const first = resp.pending_confirmations[0];
        openConfirmDialog(first.id, first.reason);
      }
      await refreshAll();
    } catch (err) {
      showBanner(`Chat failed: ${err.message}`, true);
    }
  }

  function connectWebSocket() {
    const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
    const query = bridgeToken ? `?token=${encodeURIComponent(bridgeToken)}` : "";
    const url = `${proto}//${window.location.host}/ws${query}`;
    const badge = $("wsBadge");
    try {
      ws = new WebSocket(url);
    } catch {
      badge.textContent = "Sync: REST";
      badge.classList.remove("live");
      return;
    }

    ws.addEventListener("open", () => {
      reconnectAttempt = 0;
      badge.textContent = "Sync: Live";
      badge.classList.add("live");
    });

    ws.addEventListener("message", (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.status) {
          renderStatus(msg.status);
        }
        if (msg.type === "confirmation_required" && msg.confirmation) {
          openConfirmDialog(msg.confirmation.id, msg.confirmation.reason);
        }
        if (msg.type === "safety" || msg.type === "sleep_report" || msg.type === "status_update") {
          refreshAll();
        }
      } catch {
        // Ignore malformed messages.
      }
    });

    ws.addEventListener("close", () => {
      badge.textContent = "Sync: offline";
      badge.classList.remove("live");
      const delay = Math.min(15000, 1000 * (2 ** Math.min(reconnectAttempt, 4)));
      reconnectAttempt += 1;
      window.setTimeout(connectWebSocket, delay);
    });
  }

  // Standard cross-browser PWA install prompt (graceful enhancement).
  window.addEventListener("beforeinstallprompt", (e) => {
    e.preventDefault();
    deferredInstallPrompt = e;
    $("installBtn").hidden = false;
  });

  $("installBtn").addEventListener("click", async () => {
    if (!deferredInstallPrompt) return;
    deferredInstallPrompt.prompt();
    await deferredInstallPrompt.userChoice;
    deferredInstallPrompt = null;
    $("installBtn").hidden = true;
  });

  if ("serviceWorker" in navigator) {
    navigator.serviceWorker.register("/sw.js").catch(() => undefined);
  }

  // Optional Web Speech API voice input & spoken reply toggle.
  $("ttsToggleBtn").addEventListener("click", () => {
    ttsEnabled = !ttsEnabled;
    $("ttsToggleBtn").setAttribute("aria-pressed", String(ttsEnabled));
    $("ttsToggleBtn").textContent = ttsEnabled ? "Speak: On" : "Speak: Off";
  });

  const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
  if (SpeechRecognition) {
    const micBtn = $("micBtn");
    micBtn.hidden = false;
    micBtn.addEventListener("click", () => {
      const rec = new SpeechRecognition();
      rec.interimResults = false;
      rec.maxAlternatives = 1;
      micBtn.textContent = "Listening...";
      rec.onresult = (ev) => {
        const transcript = ev.results[0]?.[0]?.transcript || "";
        if (transcript) {
          $("chatInput").value = transcript;
          sendMessage(transcript);
        }
      };
      rec.onend = () => { micBtn.textContent = "Mic"; };
      rec.onerror = () => { micBtn.textContent = "Mic"; };
      rec.start();
    });
  }

  // Wire core UI controls.
  $("statusBannerClose").addEventListener("click", hideBanner);

  $("chatForm").addEventListener("submit", async (e) => {
    e.preventDefault();
    const input = $("chatInput");
    const text = input.value.trim();
    if (!text) return;
    input.value = "";
    await sendMessage(text);
  });

  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => sendMessage(chip.dataset.msg));
  });

  document.querySelectorAll(".tab").forEach((tab) => {
    tab.addEventListener("click", async () => {
      document.querySelectorAll(".tab").forEach((t) => {
        t.classList.remove("active");
        t.setAttribute("aria-selected", "false");
      });
      tab.classList.add("active");
      tab.setAttribute("aria-selected", "true");
      currentTab = tab.dataset.tab;
      await refreshAll();
    });
  });

  $("sleepBtn").addEventListener("click", async () => {
    try {
      const r = await api("/api/sleep", { method: "POST" });
      addMessage(
        "mia",
        `Sleep consolidation cycle #${r.cycle_number} finished. Reviewed ${r.episodes_reviewed}, pruned ${r.episodes_pruned}, crystallized ${r.skills_crystallized.length} skill(s). Stage: ${r.stage_after}.`,
        r.promoted ? "★ Stage Promotion!" : "Consolidation",
      );
      await refreshAll();
    } catch (err) {
      showBanner(`Sleep cycle failed: ${err.message}`, true);
    }
  });

  $("killBtn").addEventListener("click", async () => {
    try {
      await api(killed ? "/api/safety/resume" : "/api/safety/kill", { method: "POST" });
      addMessage("mia", killed ? "Operations resumed by owner." : "EMERGENCY KILL SWITCH ACTIVATED — device actuations paused.");
      await refreshAll();
    } catch (err) {
      showBanner(`Safety toggle failed: ${err.message}`, true);
    }
  });

  $("exportBtn").addEventListener("click", async () => {
    try {
      const bundle = await api("/api/export");
      const blob = new Blob([JSON.stringify(bundle, null, 2)], { type: "application/json" });
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `mia-memory-backup-v${bundle.version || "1.2.0"}.json`;
      a.click();
      URL.revokeObjectURL(url);
      showBanner("Exported portable Mia memory backup JSON.");
    } catch (err) {
      showBanner(`Export failed: ${err.message}`, true);
    }
  });

  const pairDialog = $("pairDialog");
  $("pairBtn").addEventListener("click", async () => {
    try {
      const info = await api("/api/pair");
      const container = $("pairDetails");
      container.replaceChildren();
      [
        ["Web / iOS / Android PWA", info.http_url],
        ["Companion WebSocket Bridge", info.ws_url],
        ["Remote MCP HTTP Endpoint", info.mcp_http_url],
      ].forEach(([label, value]) => {
        const row = document.createElement("div");
        row.className = "pair-row";
        const left = document.createElement("div");
        const strong = document.createElement("strong");
        strong.textContent = label;
        const code = document.createElement("code");
        code.textContent = value;
        left.append(strong, code);
        const copyBtn = document.createElement("button");
        copyBtn.type = "button";
        copyBtn.className = "btn secondary";
        copyBtn.textContent = "Copy";
        copyBtn.addEventListener("click", async () => {
          try {
            await navigator.clipboard.writeText(value);
            copyBtn.textContent = "Copied";
            window.setTimeout(() => { copyBtn.textContent = "Copy"; }, 1200);
          } catch {
            showBanner(`Copy manually: ${value}`);
          }
        });
        row.append(left, copyBtn);
        container.appendChild(row);
      });
      pairDialog.showModal();
    } catch (err) {
      showBanner(`Could not load pairing info: ${err.message}`, true);
    }
  });

  const teachDialog = $("teachDialog");
  $("teachOpenBtn").addEventListener("click", () => teachDialog.showModal());
  teachDialog.addEventListener("close", async () => {
    const choice = teachDialog.returnValue;
    teachDialog.returnValue = "";
    if (choice !== "save") return;
    try {
      const skillParams = JSON.parse($("skillParams").value || "{}");
      await api("/api/skills/teach", {
        method: "POST",
        body: JSON.stringify({
          name: $("skillName").value.trim(),
          trigger_phrases: [$("skillTrigger").value.trim()],
          steps: [{ device_id: $("skillDevice").value, action: $("skillAction").value.trim(), params: skillParams }],
        }),
      });
      addMessage("mia", `Learned new skill '${$("skillName").value.trim()}'! Try saying '${$("skillTrigger").value.trim()}'.`, "ZPD Teaching");
      await refreshAll();
    } catch (err) {
      addMessage("mia", `Could not save skill: ${err.message}`);
    }
  });

  const confirmDialog = $("confirmDialog");
  confirmDialog.addEventListener("close", async () => {
    const choice = confirmDialog.returnValue;
    confirmDialog.returnValue = "";
    if (!activeConfirmId) return;
    const id = activeConfirmId;
    activeConfirmId = null;
    if (choice === "approve" || choice === "deny") {
      try {
        const res = await api(`/api/confirmations/${id}/${choice}`, { method: "POST" });
        addMessage("mia", res.result?.message || res.message || `Confirmation ${choice}d.`, `Ticket ${id}`);
        await refreshAll();
      } catch (err) {
        showBanner(`Confirmation action failed: ${err.message}`, true);
      }
    }
  });

  addMessage("mia", "Hello! I'm Mia — born at Stage 1 with 9-month prenatal scaffolding. Use me on Android, iOS, desktop, tablet, smart home, or via MCP.", "Ready");
  refreshAll();
  connectWebSocket();
})();
