(() => {
  const stageNames = ["Prenatal", "Newborn", "Child", "Learner", "Partner"];
  let currentTab = "facts";
  let killed = false;
  let activeConfirmId = null;

  const $ = (id) => document.getElementById(id);

  function addMessage(role, text, meta = "") {
    const feed = $("chatFeed");
    const box = document.createElement("div");
    box.className = `msg ${role}`;
    box.textContent = text;
    if (meta) {
      const m = document.createElement("span");
      m.className = "meta";
      m.textContent = meta;
      box.appendChild(m);
    }
    feed.appendChild(box);
    feed.scrollTop = feed.scrollHeight;
  }

  async function api(path, opts = {}) {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...opts,
    });
    if (!res.ok) {
      const text = await res.text();
      throw new Error(`${res.status}: ${text.slice(0, 120)}`);
    }
    return res.json();
  }

  async function refreshAll() {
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
  }

  function renderStatus(s) {
    const g = s.growth;
    const m = s.mood;
    killed = Boolean(s.safety.kill_switch_active);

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

  function renderDevices(devices) {
    const host = $("deviceList");
    host.replaceChildren();
    devices.forEach((d) => {
      const card = document.createElement("div");
      card.className = "device-card";
      const h4 = document.createElement("h4");
      const title = document.createElement("span");
      title.textContent = d.name;
      const status = document.createElement("span");
      status.style.color = "var(--emerald)";
      status.textContent = d.online ? "ONLINE" : "OFFLINE";
      h4.append(title, status);
      const meta = document.createElement("p");
      meta.textContent = `${d.id} · ${d.kind} · ${d.capabilities.length} capability(ies)`;
      card.append(h4, meta);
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
    $("confirmDialog").showModal();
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
      addMessage("mia", resp.reply, meta);
      if (resp.pending_confirmations && resp.pending_confirmations.length) {
        const first = resp.pending_confirmations[0];
        openConfirmDialog(first.id, first.reason);
      }
      await refreshAll();
    } catch (err) {
      addMessage("mia", `Couldn't send that (${err.message}). Try again?`, "Error");
    }
  }

  // Wire UI handlers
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
      document.querySelectorAll(".tab").forEach((t) => t.classList.remove("active"));
      tab.classList.add("active");
      currentTab = tab.dataset.tab;
      await refreshAll();
    });
  });

  $("sleepBtn").addEventListener("click", async () => {
    const r = await api("/api/sleep", { method: "POST" });
    addMessage(
      "mia",
      `Sleep consolidation cycle #${r.cycle_number} finished. Reviewed ${r.episodes_reviewed}, pruned ${r.episodes_pruned}, crystallized ${r.skills_crystallized.length} skill(s). Stage: ${r.stage_after}.`,
      r.promoted ? "★ Stage Promotion!" : "Consolidation",
    );
    await refreshAll();
  });

  $("killBtn").addEventListener("click", async () => {
    await api(killed ? "/api/safety/resume" : "/api/safety/kill", { method: "POST" });
    addMessage("mia", killed ? "Operations resumed by owner." : "EMERGENCY KILL SWITCH ACTIVATED — device actuations paused.");
    await refreshAll();
  });

  const teachDialog = $("teachDialog");
  $("teachOpenBtn").addEventListener("click", () => teachDialog.showModal());
  teachDialog.addEventListener("close", async () => {
    const choice = teachDialog.returnValue;
    teachDialog.returnValue = "";
    if (choice !== "save") return;
    try {
      const params = JSON.parse($("skillParams").value || "{}");
      await api("/api/skills/teach", {
        method: "POST",
        body: JSON.stringify({
          name: $("skillName").value.trim(),
          trigger_phrases: [$("skillTrigger").value.trim()],
          steps: [{ device_id: $("skillDevice").value, action: $("skillAction").value.trim(), params }],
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
      const res = await api(`/api/confirmations/${id}/${choice}`, { method: "POST" });
      addMessage("mia", res.result?.message || res.message || `Confirmation ${choice}d.`, `Ticket ${id}`);
      await refreshAll();
    }
  });

  addMessage("mia", "Hey! I'm Mia. Chat, teach me stuff, or ask me to handle a device.", "Ready");
  refreshAll();
})();
