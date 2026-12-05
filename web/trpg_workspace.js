(() => {
  const $ = (id) => document.getElementById(id);
  const state = { conversationId: null, data: null, tab: "characters", request: null, error: null, editor: null };

  function node(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined && text !== null) el.textContent = String(text);
    return el;
  }

  function fmtDate(value) {
    if (!value) return "";
    const date = new Date(value);
    return Number.isNaN(date.getTime()) ? String(value) : date.toLocaleString();
  }

  function authHeaders() {
    const key = localStorage.getItem("trpg-agent-local-key") || "";
    if (!key) throw new Error("请先在工作台设置中填写本地 API Key。");
    return { Authorization: "Bearer " + key };
  }

  async function fetchWorkspace(conversationId, signal) {
    const response = await fetch("/api/gm/workspace/" + encodeURIComponent(conversationId), {
      headers: authHeaders(),
      cache: "no-store",
      signal
    });
    if (!response.ok) {
      let detail = "HTTP " + response.status;
      try {
        const body = await response.json();
        detail = body.detail || body.error?.message || detail;
      } catch (_) {}
      throw new Error(detail);
    }
    return response.json();
  }

  function open(conversationId) {
    if (!conversationId) {
      showError("请先创建或打开一个会话。");
      return;
    }
    setSession(conversationId);
    if (!$("workspaceDialog").open) $("workspaceDialog").showModal();
    if (!state.request) refresh();
  }

  function setSession(conversationId) {
    const nextId = conversationId || null;
    if (nextId === state.conversationId) return;
    state.request?.abort();
    state.request = null;
    state.conversationId = nextId;
    state.data = null;
    state.error = null;
    state.editor = null;
    $("workspaceNoteDialog").close();
    if ($("workspaceDialog").open && nextId) refresh();
    else render();
  }

  async function refresh() {
    const conversationId = state.conversationId;
    if (!conversationId) return null;
    state.request?.abort();
    const request = new AbortController();
    state.request = request;
    state.error = null;
    render();
    try {
      const data = await fetchWorkspace(conversationId, request.signal);
      if (state.request !== request) return null;
      state.data = data;
      return data;
    } catch (error) {
      if (state.request === request) {
        state.data = null;
        state.error = error.message || "请重试。";
      }
      return null;
    } finally {
      if (state.request === request) {
        state.request = null;
        render();
      }
    }
  }

  function showError(message) {
    const output = $("error");
    if (output) output.textContent = message;
  }

  function renderHeader() {
    const data = state.data;
    const session = data.session || {};
    const binding = session.binding || {};
    const mode = session.mode === "campaign" ? "正式战役"
      : session.mode === "daggerheart_test" ? "系统测试桌" : "Sandbox";
    const campaign = binding.campaign_title || binding.campaign_id || "未绑定战役";
    const status = binding.status === "active" ? "进行中"
      : binding.status === "preparation" ? "准备阶段"
      : binding.status || "未开始";
    $("workspaceTitle").textContent = data.conversation?.title || "TRPG 工作区";
    $("workspaceSubtitle").textContent = [mode, campaign, status].filter(Boolean).join(" · ");
    $("workspaceRevision").textContent = "Session Revision " + (session.state_revision ?? 0)
      + (data.system?.state_revision !== null && data.system?.state_revision !== undefined
        ? " · System Revision " + data.system.state_revision : "");
    $("workspaceStatus").textContent = (data.characters?.length || 0) + " 名人物 · "
      + (data.npcs?.length || 0) + " 名公开 NPC · " + (data.events?.length || 0) + " 条近期记录";
  }

  function renderTabs() {
    document.querySelectorAll("[data-workspace-tab]").forEach((button) => {
      const active = button.dataset.workspaceTab === state.tab;
      button.classList.toggle("active", active);
      button.setAttribute("aria-selected", active ? "true" : "false");
    });
  }

  function render() {
    renderTabs();
    $("workspaceRefresh").disabled = !state.conversationId || Boolean(state.request);
    const content = $("workspaceContent");
    content.replaceChildren();
    if (!state.data) {
      $("workspaceTitle").textContent = "TRPG 工作区";
      $("workspaceSubtitle").textContent = "";
      $("workspaceRevision").textContent = "";
      if (state.error) {
        $("workspaceStatus").textContent = "状态读取失败";
        empty(content, state.error, "请选择「刷新」重试。");
      } else if (state.conversationId) {
        $("workspaceStatus").textContent = state.request ? "正在读取当前会话的公开状态…" : "等待读取";
      } else {
        $("workspaceStatus").textContent = "未选择会话";
        empty(content, "请先创建或打开一个会话。");
      }
      return;
    }
    renderHeader();
    if (state.request) $("workspaceStatus").textContent = "正在刷新当前会话…";
    if (state.tab === "characters") renderCharacters(content);
    else if (state.tab === "npcs") renderNpcs(content);
    else if (state.tab === "world") renderWorld(content);
    else if (state.tab === "map") renderMap(content);
    else if (state.tab === "rolls") renderRolls(content);
    else renderEvents(content);
  }

  function empty(container, title, detail) {
    const box = node("div", "workspace-empty");
    box.append(node("strong", "", title));
    if (detail) box.append(node("p", "", detail));
    container.append(box);
  }

  function resource(container, label, current, maximum, suffix = "") {
    if (current === null || current === undefined || maximum === null || maximum === undefined) return;
    const currentNum = Number(current), maxNum = Number(maximum);
    if (!Number.isFinite(currentNum) || !Number.isFinite(maxNum) || maxNum <= 0) return;
    const value = Math.max(0, Math.min(maxNum, currentNum));
    const line = node("div", "workspace-resource");
    const head = node("div", "workspace-resource-head");
    head.append(node("span", "", label), node("strong", "", value + "/" + maxNum + suffix));
    const track = node("div", "workspace-resource-track");
    const fill = node("div", "workspace-resource-fill");
    fill.style.width = Math.round(value / maxNum * 100) + "%";
    track.append(fill);
    line.append(head, track);
    container.append(line);
  }

  function chip(container, label, value) {
    if (value === null || value === undefined || value === "") return;
    const item = node("span", "workspace-chip");
    item.append(node("span", "workspace-chip-label", label), node("strong", "", value));
    container.append(item);
  }

  function renderCharacterCard(character) {
    const card = node("article", "workspace-card");
    const head = node("div", "workspace-card-head");
    const identity = node("div");
    identity.append(node("h3", "", character.name || character.id));
    identity.append(node("div", "workspace-muted", character.role === "player" ? "玩家角色" : "同行伙伴"));
    head.append(identity, node("span", "workspace-source", character.source === "campaign_runtime" ? "Campaign 状态" : "System 状态"));
    card.append(head);

    const bars = node("div", "workspace-resource-list");
    const hpMax = character.hp_max;
    const hpMarked = character.hp_marked;
    if (hpMax !== null && hpMax !== undefined && hpMarked !== null && hpMarked !== undefined) {
      resource(bars, "生命", Math.max(0, Number(hpMax) - Number(hpMarked)), hpMax);
    }
    resource(bars, "希望", character.hope, character.hope_max);
    resource(bars, "压力", character.stress, character.stress_max);
    if (character.armor_slots !== null && character.armor_slots !== undefined) {
      const marked = Number(character.armor_slots_marked || 0);
      resource(bars, "护甲格", Math.max(0, Number(character.armor_slots) - marked), character.armor_slots);
    }
    if (bars.childElementCount) card.append(bars);

    const stats = node("div", "workspace-chips");
    chip(stats, "闪避", character.evasion);
    chip(stats, "重度阈值", character.major_threshold);
    chip(stats, "严重阈值", character.severe_threshold);
    chip(stats, "濒死状态", character.death_status);
    if (character.vulnerable !== null && character.vulnerable !== undefined) {
      chip(stats, "易伤", character.vulnerable ? "是" : "否");
    }
    if (stats.childElementCount) card.append(stats);
    return card;
  }

  function renderCharacters(container) {
    const characters = state.data.characters || [];
    if (!characters.length) {
      empty(container, "当前还没有可展示的人物资源",
        "绑定正式 Campaign 并完成开始初始化后，或绑定系统 Runtime 后，人物资源会出现在这里。这里不会猜测人物属性。");
      return;
    }
    const player = characters.filter((item) => item.role === "player");
    const companions = characters.filter((item) => item.role !== "player");
    const grid = node("div", "workspace-grid");
    if (player.length) {
      grid.append(node("div", "workspace-section-title", "玩家角色"));
      player.forEach((item) => grid.append(renderCharacterCard(item)));
    }
    if (companions.length) {
      grid.append(node("div", "workspace-section-title", "同行伙伴"));
      companions.forEach((item) => grid.append(renderCharacterCard(item)));
    }
    container.append(grid);
  }

  function renderNpcs(container) {
    const npcs = state.data.npcs || [];
    const notes = state.data.player_notes?.npcs || [];
    const publicSection = node("section");
    publicSection.append(node("div", "workspace-section-title", "GM 确认的公开人物"));
    if (!npcs.length) {
      publicSection.append(node("div", "workspace-muted", "当前没有结构化的公开 NPC 投影。这里只展示明确公开的人物事实，不读取 GM_ONLY 人物卡。"));
    } else {
      const grid = node("div", "workspace-grid");
      npcs.forEach((npc) => {
        const card = node("article", "workspace-card");
        const title = npc.title ? npc.name + " · " + npc.title : npc.name;
        card.append(node("h3", "", title || "未命名人物"));
        const meta = [npc.role, npc.status, npc.location].filter(Boolean).join(" · ");
        if (meta) card.append(node("div", "workspace-muted", meta));
        if (npc.description) card.append(node("p", "workspace-card-copy", npc.description));
        if (npc.relationship) card.append(node("div", "workspace-note", "关系：" + npc.relationship));
        if (npc.last_seen) card.append(node("div", "workspace-muted", "最近出现：" + npc.last_seen));
        if (npc.notes) card.append(node("p", "workspace-note", npc.notes));
        grid.append(card);
      });
      publicSection.append(grid);
    }
    container.append(publicSection);

    const notesSection = node("section");
    const head = node("div", "workspace-note-head");
    head.append(node("div", "workspace-section-title", "我的 NPC 记录 · 非战役 CANON"));
    const add = node("button", "workspace-add-note", "＋ 记录 NPC");
    add.type = "button"; add.addEventListener("click", () => openNoteEditor("npc"));
    head.append(add); notesSection.append(head);
    if (!notes.length) {
      notesSection.append(node("div", "workspace-muted", "这里可以记录已经遇见的人物、关系和观察。记录只属于玩家备忘，不会被当作 GM 核验过的事实。"));
    } else {
      const list = node("div", "workspace-note-list");
      notes.forEach((note) => {
        const card = node("article", "workspace-note-card");
        const title = node("div", "workspace-note-head");
        title.append(node("strong", "", note.name || "未命名人物"), node("span", "workspace-note-tag", "个人记录"));
        card.append(title);
        const meta = [note.role, note.status, note.location].filter(Boolean).join(" · ");
        if (meta) card.append(node("div", "workspace-muted", meta));
        if (note.description) card.append(node("p", "workspace-card-copy", note.description));
        if (note.relationship) card.append(node("div", "workspace-note", "关系：" + note.relationship));
        if (note.notes) card.append(node("p", "workspace-note", note.notes));
        const actions = node("div", "workspace-note-actions");
        const edit = node("button", "ghost", "编辑");
        edit.type = "button"; edit.addEventListener("click", () => openNoteEditor("npc", note));
        const remove = node("button", "ghost", "删除");
        remove.type = "button"; remove.addEventListener("click", () => deleteNote("npc", note));
        actions.append(edit, remove); card.append(actions); list.append(card);
      });
      notesSection.append(list);
    }
    container.append(notesSection);
  }

  function renderValue(container, label, value) {
    if (value === null || value === undefined || value === "") return;
    const row = node("div", "workspace-world-row");
    row.append(node("strong", "", label));
    const content = node("div", "workspace-world-value");
    if (Array.isArray(value)) {
      if (!value.length) content.textContent = "—";
      else {
        const list = node("ul");
        value.slice(0, 40).forEach((entry) => list.append(node("li", "", typeof entry === "string" ? entry : safeSummary(entry))));
        content.append(list);
      }
    } else if (typeof value === "object") {
      const keys = Object.keys(value).slice(0, 30);
      if (!keys.length) content.textContent = "—";
      else keys.forEach((key) => {
        const item = node("div", "workspace-world-subrow");
        item.append(node("span", "workspace-muted", key), node("span", "", safeSummary(value[key])));
        content.append(item);
      });
    } else content.textContent = String(value);
    row.append(content);
    container.append(row);
  }

  function safeSummary(value) {
    if (value === null || value === undefined) return "—";
    if (typeof value === "string" || typeof value === "number" || typeof value === "boolean") return String(value);
    if (Array.isArray(value)) return value.slice(0, 8).map(safeSummary).join("、");
    if (typeof value === "object") {
      return Object.entries(value).slice(0, 8).map(([key, item]) => key + "：" + safeSummary(item)).join("；");
    }
    return String(value);
  }

  function renderWorld(container) {
    const session = state.data.session || {};
    const binding = session.binding || {};
    const world = state.data.world || {};
    const box = node("section", "workspace-card");
    box.append(node("h3", "", "当前场景"));
    const location = world.location || world.scene || session.scene_anchor || "尚未建立公开场景锚点";
    box.append(node("div", "workspace-world-location", location));
    if (binding.campaign_title) box.append(node("div", "workspace-muted", binding.campaign_title + " · " + (binding.status || "准备阶段")));
    container.append(box);

    const gmResources = state.data.system?.gm || {};
    if (Object.keys(gmResources).length) {
      const gmCard = node("section", "workspace-card");
      gmCard.append(node("h3", "", "GM 资源"));
      const chips = node("div", "workspace-chips");
      chip(chips, "恐惧", gmResources.fear);
      chip(chips, "希望", gmResources.hope);
      chip(chips, "混乱", gmResources.chaos);
      gmCard.append(chips);
      container.append(gmCard);
    }

    const fields = [
      ["时间", world.time || world.date],
      ["天气", world.weather],
      ["区域", world.region],
      ["已知事实", world.known_facts],
      ["场景条件", world.conditions],
      ["时钟", world.clocks],
      ["目标", world.objectives || state.data.quests],
      ["地点", world.locations],
      ["势力", world.factions],
      ["威胁", world.threats],
      ["公开备注", world.public_notes],
    ];
    const facts = node("section", "workspace-card");
    facts.append(node("h3", "", "世界状态"));
    let count = 0;
    fields.forEach(([label, value]) => {
      if (value !== null && value !== undefined && value !== "") {
        renderValue(facts, label, value);
        count++;
      }
    });
    if (!count) facts.append(node("div", "workspace-muted", "尚无结构化公开世界状态。"));
    container.append(facts);
    const visibility = state.data.visibility || {};
    container.append(node("div", "workspace-footnote",
      "公开状态来源：Session 的 player_visible 投影。GM_ONLY、隐藏敌对计划和主持专用状态不属于此面板。"));

    const notesSection = node("section");
    const head = node("div", "workspace-note-head");
    head.append(node("div", "workspace-section-title", "我的世界笔记 · 非战役 CANON"));
    const add = node("button", "workspace-add-note", "＋ 添加世界笔记");
    add.type = "button"; add.addEventListener("click", () => openNoteEditor("world"));
    head.append(add); notesSection.append(head);
    const notes = state.data.player_notes?.world || [];
    if (!notes.length) {
      notesSection.append(node("div", "workspace-muted", "可把地点、线索、势力和任务整理在这里。个人笔记不会自动成为世界真相或注入 GM 上下文。"));
    } else {
      const list = node("div", "workspace-note-list");
      notes.forEach((note) => {
        const card = node("article", "workspace-note-card");
        const title = node("div", "workspace-note-head");
        title.append(node("strong", "", note.title || "未命名记录"),
          node("span", "workspace-note-tag", note.category || "世界笔记"));
        card.append(title);
        if (note.body) card.append(node("p", "workspace-card-copy", note.body));
        if (note.tags?.length) card.append(node("div", "workspace-muted", note.tags.join(" · ")));
        const actions = node("div", "workspace-note-actions");
        const edit = node("button", "ghost", "编辑");
        edit.type = "button"; edit.addEventListener("click", () => openNoteEditor("world", note));
        const remove = node("button", "ghost", "删除");
        remove.type = "button"; remove.addEventListener("click", () => deleteNote("world", note));
        actions.append(edit, remove); card.append(actions); list.append(card);
      });
      notesSection.append(list);
    }
    container.append(notesSection);
  }


  function renderMap(container) {
    const map = state.data.map;
    if (!map) {
      empty(container, "当前没有可展示的地图",
        "地图只读取明确公开的 player_visible.world.map 图层，不会从图片、隐藏地图或 GM_ONLY 资料猜测坐标。可以先在世界笔记中记录地点；接入地图资料后会在这里显示。");
      return;
    }
    const card = node("section", "workspace-card");
    card.append(node("h3", "", map.title || "当前地图"));
    if (map.description) card.append(node("p", "workspace-muted", map.description));
    const markers = Array.isArray(map.markers) ? map.markers : [];
    if (markers.length) {
      const surface = node("div", "workspace-map-surface");
      surface.setAttribute("role", "group");
      surface.setAttribute("aria-label", map.title || "当前地图");
      const selectedDetails = node("div", "workspace-note-card");
      selectedDetails.id = "workspaceMapSelection";
      selectedDetails.setAttribute("aria-live", "polite");
      selectedDetails.append(node("div", "workspace-muted", "选择地图标记查看公开说明。"));
      markers.forEach((marker, index) => {
        const button = node("button", "workspace-map-marker", marker.label || marker.name || String(index + 1));
        button.type = "button";
        button.style.left = marker.x + "%";
        button.style.top = marker.y + "%";
        button.title = [marker.name, marker.category, marker.status].filter(Boolean).join(" · ");
        button.addEventListener("click", () => {
          selectedDetails.replaceChildren();
          selectedDetails.append(node("strong", "", marker.name || marker.label || "地图标记"));
          const meta = [marker.category, marker.status].filter(Boolean).join(" · ");
          if (meta) selectedDetails.append(node("div", "workspace-muted", meta));
          if (marker.notes) selectedDetails.append(node("p", "workspace-card-copy", marker.notes));
        });
        surface.append(button);
      });
      card.append(surface, selectedDetails);
    } else {
      card.append(node("div", "workspace-empty", "地图图层已建立，但当前没有带坐标的公开标记。"));
    }
    container.append(card);

    if (markers.length) {
      const list = node("section", "workspace-card");
      list.append(node("h3", "", "地图标记"));
      markers.forEach((marker) => {
        const line = node("div", "workspace-world-subrow");
        const label = marker.name || marker.label || "未命名地点";
        line.append(node("strong", "", label),
          node("span", "workspace-muted", [marker.category, marker.status].filter(Boolean).join(" · ") || (marker.x + ", " + marker.y)));
        list.append(line);
      });
      container.append(list);
    }
    container.append(node("div", "workspace-footnote",
      "地图坐标来自明确公开的地图投影；玩家个人地点笔记不会自动变成地图上的正式标记。"));
  }

  function renderRolls(container) {
    const rolls = Array.isArray(state.data.rolls) ? state.data.rolls : [];
    if (!rolls.length) {
      empty(container, "当前没有结构化检定结果",
        "系统 Runtime 返回的玩家可见结果会显示在这里。普通叙事里的骰子描述不会被自动解析成权威检定记录。");
      return;
    }
    const list = node("div", "workspace-timeline");
    rolls.forEach((roll) => {
      const item = node("article", "workspace-event");
      const head = node("div", "workspace-event-head");
      head.append(node("strong", "", roll.operation || "系统检定"),
        node("time", "", fmtDate(roll.created_at)));
      item.append(head);
      const card = roll.card && typeof roll.card === "object" ? roll.card : {};
      const summary = card.summary || card.narrative || card.description || card.result_text;
      if (typeof summary === "string" && summary) item.append(node("p", "", summary));
      const fields = node("div", "workspace-chips");
      const labels = {
        result: "结果", outcome: "结局", total: "总值", difficulty: "难度",
        success: "成功", hope: "希望", fear: "恐惧", damage: "伤害",
        stress: "压力", target: "目标", action: "行动"
      };
      Object.entries(labels).forEach(([key, label]) => {
        const value = card[key];
        if (value !== null && value !== undefined && typeof value !== "object") chip(fields, label, value);
      });
      if (fields.childElementCount) item.append(fields);
      const excluded = new Set(["summary", "narrative", "description", "result_text",
        "result", "outcome", "total", "difficulty", "success", "hope", "fear",
        "damage", "stress", "target", "action"]);
      const extra = Object.entries(card).filter(([key]) => !excluded.has(key)).slice(0, 16);
      if (extra.length) {
        const details = node("div", "workspace-event-card");
        details.textContent = extra.map(([key, value]) => key + "：" + safeSummary(value)).join("\n");
        item.append(details);
      }
      list.append(item);
    });
    container.append(list);
  }

  function eventTitle(event) {
    return ({
      player_input: "玩家行动",
      assistant_narration: "GM 叙事",
      campaign_bound: "绑定战役",
      system_applied: "状态更新",
      system_operation: "系统操作",
      proposal_rejected: "提案已拒绝",
      player_note_saved: "玩家笔记已保存",
      player_note_deleted: "玩家笔记已删除",
    })[event.type] || event.type;
  }

  function renderEvents(container) {
    const events = state.data.events || [];
    if (!events.length) {
      empty(container, "还没有可展示的公开事件", "主持内部核验、工具观察和 GM_ONLY Runtime 事件会被自动过滤。");
      return;
    }
    const list = node("div", "workspace-timeline");
    events.forEach((event) => {
      const item = node("article", "workspace-event");
      const top = node("div", "workspace-event-head");
      top.append(node("strong", "", eventTitle(event)), node("time", "", fmtDate(event.created_at)));
      item.append(top);
      const payload = event.payload || {};
      if (payload.content) item.append(node("p", "", payload.content));
      else if (payload.campaign_title) item.append(node("p", "", payload.campaign_title));
      else if (payload.field_names?.length) item.append(node("p", "", "更新字段：" + payload.field_names.join("、")));
      else if (payload.operation) item.append(node("p", "", "操作：" + payload.operation));
      else if (payload.title) item.append(node("p", "", payload.title + (payload.note_type ? " · " + payload.note_type : "")));
      const card = payload.player_card;
      if (card && typeof card === "object") {
        item.append(node("pre", "workspace-event-card", safeSummary(card)));
      }
      list.append(item);
    });
    container.append(list);
  }


  function setFormValue(id, value) {
    const field = $(id);
    if (field) field.value = value === null || value === undefined ? "" : String(value);
  }

  function openNoteEditor(type, note = null) {
    state.editor = {
      conversationId: state.conversationId,
      revision: state.data.session.workspace_revision,
      type,
      noteId: note?.id || null,
      busy: false,
      conflict: false
    };
    $("workspaceNoteLatest").hidden = true;
    $("workspaceNoteLatest").open = false;
    $("workspaceNoteLatestCopy").textContent = "";
    $("workspaceNoteSave").textContent = "保存记录";
    renderNoteActions();
    const isNpc = type === "npc";
    $("workspaceNpcFields").hidden = !isNpc;
    $("workspaceWorldFields").hidden = isNpc;
    $("workspaceNoteTitle").textContent = (note ? "编辑" : "新增") + (isNpc ? " NPC 个人记录" : "世界个人笔记");
    $("workspaceNoteStatus").textContent = "个人记录与 Campaign CANON 分离，不会自动发送给 GM。";
    if (isNpc) {
      setFormValue("workspaceNpcName", note?.name);
      setFormValue("workspaceNpcRole", note?.role);
      setFormValue("workspaceNpcStatus", note?.status);
      setFormValue("workspaceNpcLocation", note?.location);
      setFormValue("workspaceNpcRelationship", note?.relationship);
      setFormValue("workspaceNpcDescription", note?.description);
      setFormValue("workspaceNpcNotes", note?.notes);
    } else {
      setFormValue("workspaceWorldTitle", note?.title);
      setFormValue("workspaceWorldCategory", note?.category);
      setFormValue("workspaceWorldBody", note?.body);
      setFormValue("workspaceWorldTags", Array.isArray(note?.tags) ? note.tags.join(", ") : "");
    }
    $("workspaceNoteDialog").showModal();
  }

  async function saveNote() {
    const editor = state.editor;
    if (!editor || editor.busy || editor.conflict) return;
    const { type, conversationId, noteId, revision } = editor;
    const fields = type === "npc" ? {
      name: $("workspaceNpcName").value.trim(),
      role: $("workspaceNpcRole").value.trim(),
      status: $("workspaceNpcStatus").value.trim(),
      location: $("workspaceNpcLocation").value.trim(),
      relationship: $("workspaceNpcRelationship").value.trim(),
      description: $("workspaceNpcDescription").value.trim(),
      notes: $("workspaceNpcNotes").value.trim()
    } : {
      title: $("workspaceWorldTitle").value.trim(),
      category: $("workspaceWorldCategory").value.trim(),
      body: $("workspaceWorldBody").value.trim(),
      tags: $("workspaceWorldTags").value.split(",").map(tag => tag.trim()).filter(Boolean)
    };
    if ((type === "npc" && !fields.name) || (type === "world" && (!fields.title || !fields.body))) {
      $("workspaceNoteStatus").textContent = type === "npc" ? "请填写人物名称。" : "请填写标题和内容。";
      return;
    }
    editor.busy = true;
    renderNoteActions();
    $("workspaceNoteStatus").textContent = "正在保存…";
    try {
      await mutateNote(conversationId, revision, type, "save", fields, noteId);
      if (state.editor === editor) $("workspaceNoteDialog").close();
      if (state.conversationId === conversationId) await refresh();
    } catch (error) {
      if (state.editor !== editor) return;
      editor.conflict = error.conflict;
      if (editor.conflict) $("workspaceNoteLatest").hidden = true;
      $("workspaceNoteStatus").textContent = editor.conflict
        ? "这桌的笔记已有更新。读取最新版本后可核对内容，你的输入会保留。"
        : error.message;
    } finally {
      editor.busy = false;
      if (state.editor === editor) renderNoteActions();
    }
  }

  function renderNoteActions() {
    const { busy, conflict } = state.editor;
    $("workspaceNoteSave").disabled = busy || conflict;
    $("workspaceNoteReload").hidden = !conflict;
    $("workspaceNoteReload").disabled = busy;
  }

  async function reloadNote() {
    const editor = state.editor;
    if (!editor || !editor.conflict || editor.busy) return;
    editor.busy = true;
    renderNoteActions();
    $("workspaceNoteStatus").textContent = "正在读取最新版本…";
    const data = await refresh();
    if (state.editor !== editor) return;
    editor.busy = false;
    if (!data) {
      $("workspaceNoteStatus").textContent = "读取失败，草稿已保留。请重试。";
      renderNoteActions();
      return;
    }
    editor.revision = data.session.workspace_revision;
    editor.conflict = false;
    $("workspaceNoteStatus").textContent = "已读取最新版本。请核对草稿后保存。";
    if (editor.noteId) {
      const key = editor.type === "npc" ? "npcs" : "world";
      const latest = data.player_notes?.[key]?.find(note => note.id === editor.noteId);
      if (latest) {
        const fields = editor.type === "npc" ? {
          name: "人物名称", role: "身份 / 角色", status: "当前状态", location: "所在地点",
          relationship: "与队伍的关系", description: "已知情况", notes: "个人备注"
        } : { title: "记录标题", category: "分类", body: "记录内容", tags: "标签" };
        $("workspaceNoteLatestCopy").textContent = Object.entries(fields)
          .filter(([key]) => latest[key]?.length)
          .map(([key, label]) => label + "：" + (Array.isArray(latest[key]) ? latest[key].join("、") : latest[key]))
          .join("\n\n");
        $("workspaceNoteLatest").hidden = false;
        $("workspaceNoteLatest").open = true;
        $("workspaceNoteLatest").scrollIntoView({ block: "nearest" });
      } else {
        editor.noteId = null;
        $("workspaceNoteLatest").hidden = true;
        $("workspaceNoteSave").textContent = "另存为新笔记";
        $("workspaceNoteStatus").textContent = "原笔记已删除。你可以把当前草稿另存为新笔记。";
      }
    }
    renderNoteActions();
  }

  async function deleteNote(type, note) {
    if (!note?.id || !window.confirm("删除这条个人记录？不会修改 Campaign 文件或正式世界状态。")) return;
    const conversationId = state.conversationId;
    const revision = state.data.session.workspace_revision;
    try {
      await mutateNote(conversationId, revision, type, "delete", {}, note.id);
      if (state.conversationId === conversationId) await refresh();
    } catch (error) {
      if (state.conversationId !== conversationId) return;
      if (error.conflict) {
        const data = await refresh();
        if (state.conversationId !== conversationId) return;
        window.alert(data ? "笔记已有更新。请核对最新内容后再删除。" : "笔记已有更新，但读取失败。请刷新后重试。");
      } else {
        window.alert("删除失败：" + error.message);
      }
    }
  }

  async function mutateNote(conversationId, revision, type, action, fields, noteId) {
    const response = await fetch("/api/gm/workspace/" + encodeURIComponent(conversationId) + "/notes", {
      method: "POST",
      headers: { ...authHeaders(), "Content-Type": "application/json" },
      body: JSON.stringify({
        note_type: type, action, fields, note_id: noteId,
        expected_revision: revision
      })
    });
    if (!response.ok) {
      let detail = "HTTP " + response.status;
      try { detail = (await response.json()).detail || detail; } catch (_) {}
      const error = new Error(detail);
      error.conflict = response.status === 409 && error.message.startsWith("stale workspace revision")
        || response.status === 404 && detail === "workspace note not found";
      throw error;
    }
    return response.json();
  }

  function init() {
    $("workspaceRefresh")?.addEventListener("click", refresh);
    $("workspaceClose")?.addEventListener("click", () => $("workspaceDialog").close());
    $("workspaceNoteClose")?.addEventListener("click", () => $("workspaceNoteDialog").close());
    $("workspaceNoteCancel")?.addEventListener("click", () => $("workspaceNoteDialog").close());
    $("workspaceNoteSave")?.addEventListener("click", saveNote);
    $("workspaceNoteReload")?.addEventListener("click", reloadNote);
    $("workspaceNoteDialog")?.addEventListener("close", (event) => {
      if (!event.currentTarget.open) state.editor = null;
    });
    $("workspaceDialog")?.addEventListener("click", (event) => {
      if (event.target === $("workspaceDialog")) $("workspaceDialog").close();
    });
    document.querySelectorAll("[data-workspace-tab]").forEach((button) => {
      button.addEventListener("click", () => {
        state.tab = button.dataset.workspaceTab;
        render();
      });
    });
    window.TRPGWorkspace = { open, refresh, setSession };
  }

  init();
})();
