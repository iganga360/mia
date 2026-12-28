(() => {
  const stageNames = ["Prenatal", "Newborn", "Child", "Learner", "Partner"];
  let currentTab = "skill_cats";
  let killed = false;
  let strongMem = true;
  let autoSelect = true;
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
    const [status, devData, memData, cfmData, auditData, prefsData, interestData, capsData, goalsData] = await Promise.all([
      api("/api/status"),
      api("/api/devices"),
      api("/api/memory"),
      api("/api/confirmations"),
      api("/api/audit?limit=30"),
      api("/api/preferences"),
      api("/api/interests"),
      api("/api/capabilities"),
      api("/api/goals"),
    ]);
    renderStatus(status);
    renderDevices(devData.devices || []);
    renderMemoryTab(memData, cfmData.pending || [], auditData.events || [], prefsData.skills || [], interestData, capsData, goalsData.goals || []);
  }

  function renderStatus(s) {
    const g = s.growth;
    const m = s.mood;
    killed = Boolean(s.safety.kill_switch_active);
    strongMem = s.strong_memory !== false;
    autoSelect = s.auto_select !== false;

    $("stageBadge").textContent = `Stage ${g.stage} · ${g.stage_name}`;
    $("moodBadge").textContent = `Mood: ${m.mood_label}`;
    $("providerBadge").textContent = `Brain: ${s.llm_provider}`;
    $("xpText").textContent = `${g.experience_points} XP`;
    $("safetyState").textContent = killed ? "KILL SWITCH ACTIVE" : "Safety Armed";
    $("killBtn").textContent = killed ? "Resume Mia" : "Kill Switch";
    const autoBtn = $("autoSelectBtn");
    autoBtn.textContent = autoSelect ? "Auto-Select: ON" : "Auto-Select: OFF";
    autoBtn.setAttribute("aria-pressed", String(autoSelect));
    autoBtn.classList.toggle("mem-on", autoSelect);
    autoBtn.classList.toggle("mem-off", !autoSelect);
    const memBtn = $("strongMemBtn");
    memBtn.textContent = strongMem ? "Strong Memory: ON" : "Strong Memory: OFF";
    memBtn.setAttribute("aria-pressed", String(strongMem));
    memBtn.classList.toggle("mem-on", strongMem);
    memBtn.classList.toggle("mem-off", !strongMem);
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

  function renderMemoryTab(mem, pending, events, skillCats = [], interestData = {}, capsData = {}, goals = []) {
    const body = $("memoryBody");
    body.replaceChildren();

    if (currentTab === "skill_cats") {
      skillCats.forEach((sc) => {
        const el = document.createElement("div");
        el.className = "entry toggle-row";
        const info = document.createElement("div");
        const title = document.createElement("strong");
        title.textContent = sc.code ? `${sc.code} · ${sc.label}` : sc.label;
        const desc = document.createElement("div");
        desc.className = "desc";
        desc.textContent = sc.description;
        info.append(title, desc);
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = `pill-toggle${sc.enabled ? " on" : ""}`;
        btn.textContent = sc.enabled ? "ON" : "OFF";
        btn.addEventListener("click", async () => {
          await api(`/api/preferences/skills/${sc.id}`, {
            method: "POST",
            body: JSON.stringify({ enabled: !sc.enabled }),
          });
          await refreshAll();
        });
        el.append(info, btn);
        body.appendChild(el);
      });
      return;
    }

    if (currentTab === "goals") {
      const form = document.createElement("form");
      form.className = "chat-form";
      const inp = document.createElement("input");
      inp.placeholder = "New goal (steps separated by ;)";
      inp.required = true;
      const submit = document.createElement("button");
      submit.type = "submit";
      submit.className = "btn primary";
      submit.textContent = "Add";
      form.append(inp, submit);
      form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const parts = inp.value.split(";").map((s) => s.trim()).filter(Boolean);
        if (!parts.length) return;
        await api("/api/goals", {
          method: "POST",
          body: JSON.stringify({ title: parts[0], steps: parts.length > 1 ? parts.slice(1) : [parts[0]] }),
        });
        inp.value = "";
        await refreshAll();
      });
      body.appendChild(form);

      if (!goals.length) {
        const empty = document.createElement("div");
        empty.className = "entry desc";
        empty.textContent = "No goals yet. Add a goal above to track step by step.";
        body.appendChild(empty);
        return;
      }
      goals.slice().reverse().forEach((g) => {
        const card = document.createElement("div");
        card.className = "entry";
        const head = document.createElement("strong");
        const skillTag = (g.auto_skills || []).length ? ` [${g.auto_skills.join(", ")}]` : "";
        head.textContent = `${g.title} (${g.status})${skillTag}`;
        card.appendChild(head);
        (g.steps || []).forEach((st, idx) => {
          const row = document.createElement("div");
          row.className = "toggle-row";
          row.style.marginTop = "0.3rem";
          const lbl = document.createElement("span");
          lbl.className = "desc";
          lbl.textContent = `${idx + 1}. ${st.title}`;
          const btn = document.createElement("button");
          btn.type = "button";
          btn.className = `pill-toggle${st.status === "done" ? " on" : ""}`;
          btn.textContent = st.status;
          btn.addEventListener("click", async () => {
            const next = st.status === "done" ? "pending" : "done";
            await api(`/api/goals/${g.id}/steps/${idx}`, {
              method: "POST",
              body: JSON.stringify({ status: next }),
            });
            await refreshAll();
          });
          row.append(lbl, btn);
          card.appendChild(row);
        });
        body.appendChild(card);
      });
      return;
    }

    if (currentTab === "limits") {
      const h1 = document.createElement("div");
      h1.className = "entry";
      h1.innerHTML = "<strong>Infrastructure &amp; Authority Required</strong>";
      body.appendChild(h1);
      (capsData.infra_gated || []).forEach((g) => {
        const el = document.createElement("div");
        el.className = "entry";
        const t = document.createElement("strong");
        t.textContent = g.label;
        const d = document.createElement("div");
        d.className = "desc";
        d.textContent = g.requirement;
        el.append(t, d);
        body.appendChild(el);
      });
      const h2 = document.createElement("div");
      h2.className = "entry";
      h2.innerHTML = "<strong>System Limitations</strong>";
      body.appendChild(h2);
      (capsData.limitations || []).forEach((lim) => {
        const el = document.createElement("div");
        el.className = "entry";
        const t = document.createElement("strong");
        t.textContent = lim.claim;
        const d = document.createElement("div");
        d.className = "desc";
        d.textContent = lim.reality;
        el.append(t, d);
        body.appendChild(el);
      });
      return;
    }

    if (currentTab === "mindset") {
      const summary = document.createElement("div");
      summary.className = "entry mindset-summary";
      const txt = document.createElement("span");
      const wants = (interestData.top_wants || []).join(", ") || "learning from your chats";
      txt.textContent = `Style: ${interestData.style_preference || "short & clean"} · Energy: ${interestData.dominant_energy || "chill"} · Top: ${wants}`;
      const resetBtn = document.createElement("button");
      resetBtn.type = "button";
      resetBtn.className = "pill-toggle";
      resetBtn.textContent = "Reset";
      resetBtn.addEventListener("click", async () => {
        await api("/api/interests/reset", { method: "POST" });
        await refreshAll();
      });
      summary.append(txt, resetBtn);
      body.appendChild(summary);

      (interestData.ranked_interests || []).forEach((item) => {
        const row = document.createElement("div");
        row.className = "entry interest-row";
        const name = document.createElement("span");
        name.textContent = item.label;
        const meter = document.createElement("meter");
        meter.min = 0;
        meter.max = 1;
        meter.value = item.score;
        const pct = document.createElement("span");
        pct.textContent = `${Math.round(item.score * 100)}%`;
        row.append(name, meter, pct);
        body.appendChild(row);
      });
      return;
    }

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

  $("autoSelectBtn").addEventListener("click", async () => {
    const res = await api("/api/preferences/auto-select", {
      method: "POST",
      body: JSON.stringify({ enabled: !autoSelect }),
    });
    autoSelect = Boolean(res.auto_select);
    addMessage("mia", autoSelect ? "Auto-select on." : "Auto-select off.", "Skills");
    await refreshAll();
  });

  $("strongMemBtn").addEventListener("click", async () => {
    const res = await api("/api/preferences/strong-memory", {
      method: "POST",
      body: JSON.stringify({ enabled: !strongMem }),
    });
    strongMem = Boolean(res.strong_memory);
    addMessage("mia", strongMem ? "Strong memory on." : "Strong memory off.", "Memory");
    await refreshAll();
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
    const stageShort = String(r.stage_after || "").split("(")[0].trim();
    addMessage(
      "mia",
      `Slept & sorted — ${r.episodes_reviewed} reviewed, ${r.skills_crystallized.length} new skill(s). Now ${stageShort}.`,
      r.promoted ? "★ Promoted" : "Sleep",
    );
    await refreshAll();
  });

  $("killBtn").addEventListener("click", async () => {
    await api(killed ? "/api/safety/resume" : "/api/safety/kill", { method: "POST" });
    addMessage("mia", killed ? "Resumed." : "Paused everything.");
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
      addMessage("mia", `Saved skill '${$("skillName").value.trim()}'.`, "Skill");
      await refreshAll();
    } catch (err) {
      addMessage("mia", `Couldn't save skill: ${err.message}`);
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
      addMessage("mia", res.result?.message || res.message || `Done (${choice}).`, `Ticket ${id}`);
      await refreshAll();
    }
  });

  addMessage("mia", "Hey. I'm Mia.", "Ready");
  refreshAll();
})();
