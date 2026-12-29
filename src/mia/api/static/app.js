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
    $("welcome").hidden = true;
    const label = document.createElement("strong");
    label.textContent = role === "user" ? "You" : "Mia";
    const body = document.createElement("div");
    body.dir = "auto";
    body.textContent = text;
    box.append(label, body);
    if (!sending) $("clearChat").disabled = false;
    if (meta) {
      const m = document.createElement("details");
      m.className = "meta";
      const summary = document.createElement("summary");
      summary.textContent = "Details";
      m.append(summary, meta);
      box.appendChild(m);
    }
    feed.appendChild(box);
    feed.scrollTop = feed.scrollHeight;
    return box;
  }

  function addFeedback(box, episodeId) {
    const row = document.createElement("div");
    row.className = "quick-prompts";
    row.style.justifyContent = "start";
    row.style.marginTop = ".5rem";
    const result = document.createElement("span");
    result.className = "hint";
    result.setAttribute("role", "status");
    for (const [label, score] of [["Helpful", 1], ["Not helpful", -1]]) {
      const button = document.createElement("button");
      button.type = "button";
      button.className = "chip";
      button.textContent = label;
      button.addEventListener("click", async () => {
        const buttons = row.querySelectorAll("button");
        buttons.forEach(b => b.disabled = true);
        try {
          await api("/api/episodes/" + encodeURIComponent(episodeId) + "/feedback", {
            method: "POST", body: JSON.stringify({score}),
          });
          buttons.forEach(b => b.setAttribute("aria-pressed", String(b === button)));
          result.textContent = score > 0 ? "Prioritized for similar requests." : "Excluded from episode recall.";
        } catch {
          result.textContent = "Feedback wasn’t saved. Try again.";
        } finally {
          buttons.forEach(b => b.disabled = false);
        }
      });
      row.append(button);
    }
    row.append(result);
    box.append(row);
  }

  async function api(path, opts = {}) {
    const res = await fetch(path, {
      headers: { "Content-Type": "application/json" },
      ...opts,
    });
    if (!res.ok) throw new Error("HTTP " + res.status);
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
    $("providerBadge").textContent = `Brain: ${s.llm_provider} · ${s.storage || "local"}`;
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

  let sending = false;
  const input = $("chatInput");
  const status = $("chatStatus");
  const resizeInput = () => {
    input.style.height = "auto";
    input.style.height = input.scrollHeight + 2 + "px";
  };
  input.addEventListener("input", resizeInput);
  input.addEventListener("keydown", (event) => {
    if (event.key === "Enter" && !event.shiftKey && !event.isComposing && event.keyCode !== 229) {
      event.preventDefault();
      $("chatForm").requestSubmit();
    }
  });

  $("viewToggle").addEventListener("click", () => {
    const chat = document.body.classList.toggle("chat-mode");
    $("viewToggle").textContent = chat ? "Dashboard" : "Chat";
    $("chatFeed").scrollTop = $("chatFeed").scrollHeight;
  });
  $("clearChat").addEventListener("click", () => {
    $("chatFeed").replaceChildren();
    $("welcome").hidden = false;
    $("clearChat").disabled = true;
    status.textContent = "View cleared. Mia’s saved memories are unchanged.";
    input.focus();
  });

  $("chatForm").addEventListener("submit", async (event) => {
    event.preventDefault();
    const text = input.value.trim();
    if (!text || sending) return;
    sending = true;
    $("sendBtn").disabled = $("clearChat").disabled = true;
    input.value = "";
    resizeInput();
    input.focus();
    status.textContent = "Mia is thinking…";
    addMessage("user", text);
    try {
      const resp = await api("/api/chat", {
        method: "POST",
        body: JSON.stringify({ message: text }),
      });
      if (typeof resp.reply !== "string") throw new Error("Missing reply");
      const t = resp.thought;
      const meta = t ? [resp.language, t.intent, t.mode, t.mia_affect?.mood_label,
        resp.promoted_to && "Promoted to " + resp.promoted_to].filter(Boolean).join(" · ") : "";
      const box = addMessage("mia", resp.reply, meta);
      if (resp.episode_id) addFeedback(box, resp.episode_id);
      $("chatFeed").scrollTop = $("chatFeed").scrollHeight;
      status.textContent = "";
      const first = resp.pending_confirmations?.[0];
      if (first && !activeConfirmId) openConfirmDialog(first.id, first.reason);
    } catch (error) {
      status.textContent = error.message === "HTTP 401" ? "Mia requires bridge authentication."
        : "No reply received. Check device actions before sending again.";
      if (!input.value) input.value = text;
      resizeInput();
    } finally {
      sending = false;
      $("sendBtn").disabled = $("clearChat").disabled = false;
    }
    refreshAll().catch(() => {
      if (!sending && !status.textContent) status.textContent = "Dashboard refresh failed.";
    });
  });

  document.querySelectorAll(".chip").forEach((chip) => {
    chip.addEventListener("click", () => {
      input.value = chip.dataset.msg;
      resizeInput();
      input.focus();
    });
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

  refreshAll().catch(() => {
    if (!sending) status.textContent = "Unable to load the dashboard. Check your connection.";
  });
})();
