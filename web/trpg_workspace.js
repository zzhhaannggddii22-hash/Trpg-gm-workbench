(() => {
  const $ = (id) => document.getElementById(id);
  const viewTitles = { resources: "资源", sheets: "人物卡", sheetPreview: "人物卡测试桌", notebook: "笔记", workspace: "其他信息" };
  const resourceSheetSystems = new Set(["triangle_agency", "blades_in_the_dark", "mothership", "cairn"]);
  let previewSystem = "daggerheart";
  const state = { conversationId: null, data: null, tab: "npcs", view: "workspace", sheets: null, selectedSheet: 0, sheetGroup: "概览", request: null, error: null, editor: null, npcSearch: "", recapRequest: null };
  let selectedResourceTab = "player";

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

  let renderMarkdown;
  let copyText;
  let formatTextarea;
  let jumpToMessage;
  let notebook;
  const notebookDrafts = new Map();

  function open(conversationId, view = "workspace", helpers = {}) {
    if (!conversationId) {
      showError("请先创建或打开一个会话。");
      return;
    }
    const viewChanged = state.view !== view;
    renderMarkdown = helpers.markdown;
    copyText = helpers.copyWithFeedback;
    formatTextarea = helpers.formatTextarea;
    jumpToMessage = helpers.jumpToMessage;
    state.view = view;
    state.sheets = null;
    setSession(conversationId);
    if (!$("workspaceDialog").open) $("workspaceDialog").showModal();
    if (!state.request || viewChanged) refresh();
  }

  function setSession(conversationId) {
    const nextId = conversationId || null;
    if (nextId === state.conversationId) return;
    state.request?.abort();
    state.request = null;
    state.conversationId = nextId;
    state.data = null;
    notebook = null;
    state.sheets = null;
    state.selectedSheet = 0;
    state.sheetGroup = "概览";
    selectedResourceTab = "player";
    state.error = null;
    state.editor = null;
    state.npcSearch = "";
    state.recapRequest?.abort();
    state.recapRequest = null;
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
      if (["sheets", "sheetPreview"].includes(state.view) ||
          (state.view === "resources" && resourceSheetSystems.has(data.system?.id))) {
        const endpoint = state.view === "sheetPreview" ? "/character-sheet-preview" : "/character-sheets";
        const response = await fetch("/api/gm/workspace/" + encodeURIComponent(conversationId) + endpoint, {
          headers: authHeaders(), signal: request.signal, cache: "no-store"
        });
        const sheets = await response.json();
        if (!response.ok) throw new Error(sheets.detail || "人物卡加载失败。");
        if (state.request !== request) return null;
        state.sheets = sheets;
      }
      if (state.view === "notebook") {
        const loaded = await notebookRequest(conversationId, { signal: request.signal });
        if (state.request !== request) return null;
        notebook = loaded;
      }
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
    $("workspaceTitle").textContent = viewTitles[state.view];
    $("workspaceSubtitle").textContent = [mode, campaign, status].filter(Boolean).join(" · ");
    $("workspaceRevision").textContent = "Session Revision " + (session.state_revision ?? 0)
      + (data.system?.state_revision !== null && data.system?.state_revision !== undefined
        ? " · System Revision " + data.system.state_revision : "");
    $("workspaceStatus").textContent = state.view === "notebook" ? "" : (data.characters?.length || 0) + " 名人物 · "
      + (data.npcs?.length || 0) + " 名公开 NPC";
  }

  function renderTabs() {
    document.querySelectorAll("[data-workspace-tab]").forEach((button) => {
      const active = button.dataset.workspaceTab === state.tab;
      button.classList.toggle("active", active);
      button.setAttribute("aria-selected", String(active));
      button.tabIndex = active ? 0 : -1;
    });
  }

  function render() {
    renderTabs();
    const dialog = $("workspaceDialog");
    dialog.dataset.view = state.view;
    dialog.querySelector(".workspace-tabs").hidden = state.view !== "workspace";
    const quietHeader = state.view === "notebook" || (state.view === "workspace" && ["npcs", "map"].includes(state.tab));
    dialog.querySelector(".workspace-meta").hidden = quietHeader && Boolean(state.data) && !state.request;
    $("workspaceRefresh").disabled = !state.conversationId || Boolean(state.request);
    const content = $("workspaceContent");
    const isWorkspace = state.view === "workspace";
    content.setAttribute("role", isWorkspace ? "tabpanel" : "region");
    content.setAttribute("aria-labelledby", isWorkspace ? "workspaceTab-" + state.tab : "workspaceTitle");
    const resourceTabFocused = content.contains(document.activeElement)
      && document.activeElement.matches(".workspace-resource-tabs [role=tab]");
    content.replaceChildren();
    if (!state.data) {
      $("workspaceTitle").textContent = viewTitles[state.view];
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
    if (state.view === "resources") {
      renderResourceTabs(content);
      if (resourceTabFocused) content.querySelector('[role=tab][aria-selected="true"]')?.focus({preventScroll: true});
    }
    else if (state.view === "sheets" || state.view === "sheetPreview") renderSheets(content);
    else if (state.view === "notebook") {
      if (notebook && !state.request) renderNotebook(content);
    }
    else if (state.tab === "npcs") renderNpcs(content);
    else if (state.tab === "world") renderWorld(content);
    else if (state.tab === "journal") renderJournal(content);
    else if (state.tab === "map") renderMap(content);
    else if (state.tab === "rolls") renderRolls(content);
    else renderRecap(content);
  }

  function empty(container, title, detail) {
    const box = node("div", "workspace-empty");
    box.append(node("strong", "", title));
    if (detail) box.append(node("p", "", detail));
    container.append(box);
  }

  function renderJournal(container) {
    const entries = state.data.journal || [];
    if (!entries.length) {
      empty(container, "暂无任务或线索", "正式战役中，GM 会在有明确进展时登记。");
      return;
    }
    const statusLabels = { open: "进行中", waiting: "等待回应", resolved: "已完成", confirmed: "已确认" };
    for (const [label, match] of [
      ["待处理任务", item => item.kind === "task" && item.status !== "resolved"],
      ["已确认线索", item => item.kind === "clue"],
      ["已完成任务", item => item.kind === "task" && item.status === "resolved"],
    ]) {
      const items = entries.filter(match);
      if (!items.length) continue;
      const group = node("section", "workspace-journal");
      group.append(node("h2", "workspace-section-title", label));
      for (const item of items) {
        const card = node("article", "workspace-card");
        const heading = node("div", "workspace-card-head");
        heading.append(node("h3", "", item.title), node("span", "workspace-source", statusLabels[item.status]));
        card.append(heading, node("p", "workspace-card-copy", item.excerpt));
        if (item.message_id && jumpToMessage) {
          const source = node("button", "ghost", "查看原话");
          source.type = "button";
          source.onclick = () => {
            $("workspaceDialog").close();
            jumpToMessage(item.message_id);
          };
          card.append(source);
        }
        group.append(card);
      }
      container.append(group);
    }
  }

  function resource(container, label, current, maximum) {
    if (current == null) return;
    const currentNum = Number(current), maxNum = Number(maximum);
    if (!Number.isFinite(currentNum)) return;
    const hasMaximum = maximum != null && Number.isFinite(maxNum) && maxNum > 0;
    const line = node("div", "workspace-resource");
    const head = node("div", "workspace-resource-head");
    const counter = node("strong", "", hasMaximum ? currentNum + " / " + maxNum : currentNum);
    head.append(node("span", "", label), counter);
    line.append(head);
    if (hasMaximum) {
      const track = node("meter", "workspace-resource-meter");
      track.min = 0;
      track.max = maxNum;
      track.value = Math.min(maxNum, Math.max(0, currentNum));
      track.dataset.resource = label;
      track.setAttribute("aria-label", label);
      line.append(track);
    }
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
    const resources = character.resources || [];
    if (!resources.some(item => item.label === "压力")) resource(bars, "压力", character.stress, character.stress_max);
    if (character.armor_slots != null && character.armor_slots_marked != null) {
      resource(bars, "护甲格", Math.max(0, Number(character.armor_slots) - Number(character.armor_slots_marked)),
        character.armor_slots);
    }
    for (const {label, current, maximum} of resources) resource(bars, label, current, maximum);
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

  function renderResourceTabs(container) {
    renderGmResources(container);
    const player = {key: "player", name: "玩家资源", characters: [], sheets: []};
    const companions = new Map();
    for (const character of state.data.characters || []) {
      if (character.role === "player") {
        player.characters.push(character);
      } else {
        companions.set("character:" + character.id, {
          key: "character:" + character.id,
          name: character.name || character.id,
          characters: [character],
          sheets: [],
        });
      }
    }
    if (resourceSheetSystems.has(state.sheets?.system_id)) {
      for (const sheet of state.sheets.sheets) {
        if (sheet.role === "pc") {
          player.sheets.push(sheet);
        } else {
          const existing = [...companions.values()].find(companion => companion.name === sheet.name);
          const key = "sheet:" + sheet.name;
          const companion = existing || {key, name: sheet.name, characters: [], sheets: []};
          companion.sheets.push(sheet);
          if (!existing) companions.set(key, companion);
        }
      }
    }

    const entries = [player, ...companions.values()];
    const bar = node("div", "workspace-resource-tabs");
    bar.setAttribute("role", "tablist");
    bar.setAttribute("aria-label", "角色资源");
    const panel = node("div", "workspace-resource-panel");
    panel.id = "workspaceResourcePanel";
    panel.tabIndex = 0;
    panel.setAttribute("role", "tabpanel");

    function select(index, focus = false) {
      const entry = entries[index];
      selectedResourceTab = entry.key;
      const selected = bar.children[index];
      for (const button of bar.children) {
        button.setAttribute("aria-selected", String(button === selected));
        button.tabIndex = button === selected ? 0 : -1;
      }
      panel.setAttribute("aria-labelledby", selected.id);
      panel.replaceChildren();
      const grid = node("div", "workspace-resource-characters");
      for (const character of entry.characters) grid.append(renderCharacterCard(character));
      for (const sheet of entry.sheets) {
        const block = node("section", "workspace-card");
        block.append(node("h3", "", sheet.name + " · 人物卡资料"));
        const hasLiveResources = entry.characters.some(character =>
          character.name === sheet.name && character.resources?.length);
        if (state.sheets.system_id === "triangle_agency" && !hasLiveResources) {
          renderTriangleOverview(block, sheet.groups?.["概览"] || [], renderMarkdown, true);
        } else if (state.sheets.system_id !== "triangle_agency") {
          const sections = (sheet.groups?.["概览"] || []).filter(section =>
            /HP|生命|压力|资源|Stress|伤口|负载|金币|经验|Coin|Load/i.test(section.title));
          const equipment = sheet.groups?.["装备"] || [];
          for (const section of [...(hasLiveResources ? [] : sections), ...equipment]) {
            const copy = sheetCopy(renderMarkdown, section.body);
            if (state.sheets.system_id === "cairn" && equipment.includes(section)) renderCairnInventory(copy);
            block.append(foldSheetContent(section.title || "已登记装备", copy));
          }
        }
        if (block.childElementCount > 1) grid.append(block);
      }
      if (grid.childElementCount) panel.append(grid);
      else empty(panel, entry === player ? "暂无玩家角色资源" : "暂无这位同行伙伴的资源");
      if (entry === player) renderLimitedResources(panel);
      if (focus) selected.focus();
    }

    entries.forEach((entry, index) => {
      const button = node("button", "ghost", entry.name);
      button.type = "button";
      button.id = "workspaceResourceTab-" + index;
      button.setAttribute("role", "tab");
      button.setAttribute("aria-controls", panel.id);
      button.onclick = () => {
        if (selectedResourceTab !== entry.key) select(index);
      };
      button.onkeydown = event => {
        const targets = {
          ArrowLeft: (index + entries.length - 1) % entries.length,
          ArrowRight: (index + 1) % entries.length,
          Home: 0,
          End: entries.length - 1,
        };
        if (!Object.hasOwn(targets, event.key)) return;
        event.preventDefault();
        const target = targets[event.key];
        if (target !== index) select(target, true);
      };
      bar.append(button);
    });
    container.append(bar, panel);
    select(Math.max(0, entries.findIndex(entry => entry.key === selectedResourceTab)));
  }

  const resourceRecovery = {session: "每场开始", long_rest: "长休", manual: "手动补充"};

  function resourceButton(label, run, style = "ghost") {
    const button = node("button", style, label);
    button.type = "button";
    button.onclick = run;
    return button;
  }

  function renderLimitedResources(container) {
    const section = node("section", "workspace-limited-resources");
    const header = node("div", "workspace-card-head");
    const heading = node("h3", "", "限次能力与物品");
    const actions = node("div", "workspace-resource-actions");
    const list = node("div", "workspace-resource-list");
    const status = node("p", "workspace-muted");
    status.setAttribute("role", "status");
    const counters = state.data.limited_resources || [];
    const revision = state.data.session.workspace_revision;
    const conversation = state.conversationId;

    async function change(action, counter, counterId) {
      section.querySelectorAll("button").forEach(button => {
        if (!button.disabled) button.dataset.resourceEnabled = "";
        button.disabled = true;
      });
      status.textContent = "正在保存…";
      try {
        const response = await fetch("/api/gm/workspace/" + encodeURIComponent(conversation) + "/resources", {
          method: "POST",
          headers: {...authHeaders(), "Content-Type": "application/json"},
          body: JSON.stringify({action, expected_revision: revision, counter, counter_id: counterId})
        });
        const result = await response.json();
        if (!response.ok) {
          throw new Error(Array.isArray(result.detail) ? "请检查名称、归属与次数。" : result.detail || "资源保存失败。");
        }
        if (state.conversationId === conversation) await refresh();
      } catch (error) {
        status.textContent = error.message;
      } finally {
        section.querySelectorAll("[data-resource-enabled]").forEach(button => {
          delete button.dataset.resourceEnabled;
          button.disabled = false;
        });
      }
    }

    function edit(counter) {
      section.querySelector("form")?.remove();
      const form = node("form", "workspace-limited-form");
      const fields = {};
      const spec = [
        ["name", "资源名称", "text", counter?.name],
        ["owner", "角色或归属", "text", counter?.owner || state.data.characters?.find(item => item.role === "player")?.name],
        ["kind", "类型", {ability:"能力", item:"物品"}, counter?.kind],
        ["recovery", "恢复条件", resourceRecovery, counter?.recovery],
        ["maximum", "次数上限", "number", counter?.maximum ?? 1],
        ["remaining", "剩余次数", "number", counter?.remaining ?? 1],
        ["detail", "规则备注", "text", counter?.detail],
      ];
      for (const [key, title, type, value] of spec) {
        const label = node("label", "field", title);
        const input = node(typeof type === "object" ? "select" : "input");
        input.setAttribute("aria-label", title);
        if (typeof type === "object") {
          for (const [id, text] of Object.entries(type)) {
            const option = node("option", "", text);
            option.value = id;
            input.append(option);
          }
          if (value) input.value = value;
        } else {
          input.type = type;
          input.value = value ?? "";
          input.required = key !== "detail";
          if (type === "number") {
            input.min = key === "maximum" ? 1 : 0;
            input.max = 999;
          } else {
            input.maxLength = key === "detail" ? 400 : 100;
          }
        }
        fields[key] = input;
        label.append(input);
        form.append(label);
      }
      const footer = node("div", "workspace-resource-actions");
      const save = node("button", "primary", "保存");
      save.type = "submit";
      footer.append(save, resourceButton("取消", () => form.remove()));
      form.append(footer);
      form.onsubmit = event => {
        event.preventDefault();
        fields.remaining.setCustomValidity("");
        if (fields.remaining.valueAsNumber > fields.maximum.valueAsNumber) {
          fields.remaining.setCustomValidity("剩余次数不能超过上限。");
          fields.remaining.reportValidity();
          return;
        }
        const payload = Object.fromEntries(Object.entries(fields).map(([key, input]) =>
          [key, input.type === "number" ? input.valueAsNumber : input.value.trim()]));
        change("save", payload, counter?.id);
      };
      form.oninput = () => fields.remaining.setCustomValidity("");
      header.after(form);
      fields.name.focus();
    }

    actions.append(resourceButton("添加资源", () => edit(), "primary"));
    if (counters.some(item => item.recovery === "long_rest")) {
      const rest = resourceButton("完成长休", () => change("long_rest"));
      rest.disabled = !counters.some(item => item.recovery === "long_rest" && item.remaining < item.maximum);
      actions.append(rest);
    }
    header.append(heading, actions);
    section.append(header, status, list);
    if (!counters.length) list.append(node("p", "workspace-muted", "还没有限次资源。"));
    for (const counter of counters) {
      const card = node("article", "workspace-card");
      resource(card, counter.name, counter.remaining, counter.maximum);
      card.append(node("p", "workspace-muted",
        [counter.owner, counter.kind === "ability" ? "能力" : "物品", resourceRecovery[counter.recovery]].join(" · ")));
      if (counter.detail) card.append(node("p", "workspace-card-copy", counter.detail));
      const controls = node("div", "workspace-resource-actions");
      const use = resourceButton("消耗 1 次", () => change("save", {...counter, remaining:counter.remaining - 1}, counter.id));
      const refill = resourceButton("补满", () => change("save", {...counter, remaining:counter.maximum}, counter.id));
      use.disabled = counter.remaining === 0;
      refill.disabled = counter.remaining === counter.maximum;
      controls.append(use, refill, resourceButton("编辑", () => edit(counter)));
      if (!counter.preset) controls.append(resourceButton("删除", () => {
        if (window.confirm("删除「" + counter.name + "」的次数记录？")) change("delete", null, counter.id);
      }, "ghost danger"));
      card.append(controls);
      list.append(card);
    }
    container.append(section);
  }

  function renderChoiceBar(label, choices, selected, select) {
    const bar = node("div", "sheet-choices");
    bar.setAttribute("role", "group");
    bar.setAttribute("aria-label", label);
    choices.forEach((choice, index) => {
      const button = node("button", "ghost", choice);
      button.type = "button";
      button.setAttribute("aria-pressed", String(index === selected));
      button.addEventListener("click", () => select(index));
      bar.append(button);
    });
    return bar;
  }

  function renderSheets(container) {
    const systems = state.sheets?.systems;
    let sheetData = state.sheets;
    if (state.view === "sheetPreview" && systems?.length) {
      sheetData = systems.find(system => system.system_id === previewSystem) || systems[0];
      const field = node("div", "field sheet-preview-system");
      const label = node("label", "", "规则系统");
      label.htmlFor = "sheetPreviewSystem";
      const select = node("select");
      select.id = label.htmlFor;
      for (const system of systems) select.append(new Option(system.name, system.system_id));
      select.value = sheetData.system_id;
      select.addEventListener("change", () => {
        previewSystem = select.value;
        state.selectedSheet = 0;
        state.sheetGroup = "概览";
        render();
        $("sheetPreviewSystem").focus();
      });
      field.append(label, select, node("span", "workspace-muted", "测试样卡"));
      container.append(field);
    }
    const crew = sheetData?.crew;
    const sheets = crew ? [{name: "团队", crew}, ...(sheetData.sheets || [])] : sheetData?.sheets || [];
    if (!sheets.length) {
      empty(container, "暂无可展示的人物卡", "绑定战役后可读取已登记的 PC 或 NPC 机制。");
      return;
    }
    if (!sheets[state.selectedSheet]) state.selectedSheet = 0;
    const choices = renderChoiceBar("选择人物卡", sheets.map(sheet => sheet.name), state.selectedSheet, index => {
      state.selectedSheet = index;
      state.sheetGroup = "概览";
      render();
      container.querySelectorAll('.sheet-choices button')[index]?.focus();
    });
    if (crew) choices.firstElementChild.classList.add("sheet-crew-choice");
    container.append(choices);
    const sheet = sheets[state.selectedSheet];
    if (sheet.crew) {
      const card = node("article", "workspace-sheet workspace-crew-sheet");
      const identity = node("header", "sheet-header");
      const title = sheet.crew.title.split(/[｜|]/).map(part => part.trim()).find(part => part && part !== "团队卡");
      identity.append(node("h2", "", title || "团队卡"));
      const copy = sheetCopy(renderMarkdown, sheet.crew.markdown);
      copy.querySelector("h1")?.remove();
      card.append(identity, copy);
      container.append(card);
      return;
    }
    const publicInfo = state.view === "sheets" ? state.data.npcs?.find(npc => npc.name === sheet.name) : sheet.public_info;
    renderSheet(container, sheet, sheetData.system_id, renderMarkdown, publicInfo, state.sheetGroup,
      group => { state.sheetGroup = group; return render(); });
  }

  function renderSheet(container, sheet, systemId, markdown, publicInfo, selectedGroup = "概览", onSelect) {
    const card = node("article", "workspace-sheet");
    const header = node("header", "sheet-header");
    const identityBlock = node("div", "sheet-identity");
    const label = sheet.is_l3 ? "L3 NPC" : sheet.role === "npc" ? "NPC" : "玩家角色";
    identityBlock.append(node("div", "workspace-muted", label), node("h2", "", sheet.name));
    const identity = sheet.identity || {};
    const identityTags = node("div", "sheet-rule-tags");
    const isDaggerheart = systemId === "daggerheart";
    const isTriangle = systemId === "triangle_agency";
    const isCairn = systemId === "cairn";
    if (isTriangle) card.classList.add("triangle-sheet");
    if (isCairn) card.classList.add("cairn-sheet");
    const classLevel = node("div", "sheet-class-level");
    for (const field of ["职业", "等级", "子职业", "种族", "社群", "Playbook", "职类", "背景", "ARC", "初始职级", "血统", "起源", "职能"]) {
      if (!identity[field] || (isTriangle && field === "ARC")) continue;
      const value = identity[field];
      if (isDaggerheart && (field === "职业" || field === "等级")) {
        classLevel.append(node(field === "职业" ? "strong" : "span", "", field === "等级" && /^\d+$/.test(value) ? value + " 级" : value));
      } else {
        identityTags.append(node("span", "sheet-rule-tag", value));
      }
    }
    if (identityTags.childElementCount) identityBlock.append(identityTags);
    header.append(identityBlock);
    if (classLevel.childElementCount) header.append(classLevel);
    card.append(header);
    const groups = ["概览", "能力", "领域卡", "装备", "Playwall", "背景"].filter(group =>
      sheet.groups?.[group]?.length || (group === "概览" && (sheet.stats?.length || sheet.crew_benefit)) ||
      (group === "背景" && publicInfo) || (isTriangle && ["装备", "Playwall"].includes(group)));
    if (groups.length === 0) {
      empty(card, "暂无已登记的机制");
      container.append(card);
      return;
    }
    if (!groups.includes(selectedGroup)) selectedGroup = groups[0];
    if (groups.length > 1) {
      const names = isDaggerheart ? { "概览": "属性经历", "能力": "职业能力", "装备": "装备物品" }
        : { "装备": isCairn ? "物品栏" : isTriangle ? "装备" : "装备物品",
            "能力": systemId === "triangle_agency" ? "ARC 能力" : systemId === "mothership" ? "技能" : "能力" };
      card.append(renderChoiceBar("人物卡内容", groups.map(group => names[group] ?? group), groups.indexOf(selectedGroup), index => {
        if (onSelect) onSelect(groups[index]);
        else {
          card.remove();
          renderSheet(container, sheet, systemId, markdown, publicInfo, groups[index]);
        }
        container.querySelectorAll('.workspace-sheet .sheet-choices button')[index]?.focus();
      }));
    }
    const body = node("div", "workspace-sheet-body");
    if (selectedGroup === "背景" && sheet.role === "npc") {
      const fields = [["身份", publicInfo?.title || publicInfo?.role], ["地点", publicInfo?.location],
        ["关系", publicInfo?.relationship], ["简介", publicInfo?.description]].filter(([, value]) => value);
      if (fields.length) {
        const block = node("section", "workspace-sheet-section");
        block.append(node("h3", "", "公开简介"));
        const facts = node("dl", "sheet-stat-grid");
        for (const [label, value] of fields) facts.append(sheetStat(label, value));
        block.append(facts);
        body.append(block);
      } else if (!sheet.groups?.["背景"]?.length) empty(body, "暂无公开背景");
    }
    if (selectedGroup === "概览" && sheet.stats?.length) {
      const tiles = node("dl", "sheet-stat-grid");
      for (const stat of sheet.stats) tiles.append(sheetStat(stat.label, stat.value));
      body.append(tiles);
    }
    if (selectedGroup === "概览" && sheet.crew_benefit) {
      const benefit = sheet.crew_benefit;
      const block = node("section", "workspace-sheet-section");
      block.append(node("h3", "", "团队加值 · " + benefit.ability),
        node("p", "workspace-record-copy", benefit.action + "  " + benefit.base + " → " + benefit.effective));
      body.append(block);
    }

    const sections = sheet.groups?.[selectedGroup] || [];
    if (isTriangle && selectedGroup === "概览") renderTriangleOverview(body, sections, markdown);
    if (isTriangle && selectedGroup === "Playwall") renderSheetPlaywall(body, sheet, markdown);
    if (isTriangle && selectedGroup === "装备") renderTriangleEquipment(body, sheet, markdown);
    if (isTriangle && selectedGroup === "能力") renderTriangleArc(body, sections, markdown);
    const trianglePanel = isTriangle && ["概览", "能力", "装备", "Playwall"].includes(selectedGroup);
    for (const section of trianglePanel ? [] : sections) {
      const block = node("section", "workspace-sheet-section");
      block.dataset.group = selectedGroup;
      if (section.title) block.append(node("h3", "", section.title));
      const copy = node("div", "workspace-sheet-copy");
      copy.innerHTML = markdown(section.body);
      if (selectedGroup === "装备" && isCairn) renderCairnInventory(copy);
      else if (["能力", "领域卡", "装备"].includes(selectedGroup)) formatSheetEntries(copy, selectedGroup);
      const hasBladesActions = systemId === "blades_in_the_dark" && /^行动(?:点|值)?$/.test(section.title)
        && renderBladesActions(copy);
      if (systemId === "blades_in_the_dark" && selectedGroup === "概览") renderSheetProgress(copy);
      if (!hasBladesActions && /属性|战斗数值|建卡数值|行动点|豁免|素质保证/.test(section.title)) {
        for (const table of copy.querySelectorAll("table")) {
          const tiles = node("dl", "sheet-stat-grid");
          const calculations = node("ul");
          const columns = [...table.querySelectorAll("thead th")].map(cell => cell.textContent.trim());
          const resultIndex = columns.indexOf("结果");
          const valueIndex = resultIndex > 0 ? resultIndex : 1;
          for (const row of table.querySelectorAll("tbody tr")) {
            const label = row.cells[0], value = row.cells[valueIndex];
            if (label?.textContent && value?.textContent) {
              const tile = sheetStat(label.textContent, value.textContent, /属性/.test(section.title));
              const explanation = row.cells[valueIndex === 1 ? 2 : 1]?.textContent;
              if (explanation) calculations.append(node("li", "", label.textContent + " · " + explanation));
              tiles.append(tile);
            }
          }
          if (tiles.childElementCount) {
            table.replaceWith(tiles);
            if (calculations.childElementCount) {
              const details = node("details", "sheet-calculations");
              details.append(node("summary", "", "查看计算方式"), calculations);
              tiles.after(details);
            }
          }
        }
      }
      block.append(copy);
      body.append(block);
    }
    card.append(body);
    container.append(card);
  }

  function sheetBlock(title, content) {
    const block = node("section", "workspace-sheet-section");
    if (title) block.append(node("h3", "", title));
    block.append(content);
    return block;
  }

  function sheetCopy(markdown, text) {
    const copy = node("div", "workspace-sheet-copy");
    copy.innerHTML = markdown(text);
    return copy;
  }

  function foldSheetContent(title, content) {
    const fold = node("details", "sheet-disclosure");
    fold.append(node("summary", "", title), content);
    return fold;
  }

  function triangleResourceValues(copy) {
    const values = new Map();
    for (const row of copy.querySelectorAll("tr")) {
      const [label, value] = [...row.querySelectorAll("td")].map(cell => cell.textContent.trim());
      if (label && value) values.set(label, value);
    }
    for (const item of copy.querySelectorAll("li")) {
      const parts = item.textContent.trim().match(/^([^：:]+)[：:]\s*(.+)$/s);
      if (parts) values.set(parts[1], parts[2].replace(/。$/, ""));
    }
    return values;
  }

  function renderTriangleOverview(container, sections, markdown, resourcesOnly = false) {
    const identity = [];
    const resources = new Map();
    let qaBlock;
    for (const section of sections) {
      const copy = sheetCopy(markdown, section.body);
      if (/素质保证|当前机械状态/.test(section.title)) {
        const qa = [...copy.querySelectorAll("table")].find(table => {
          const labels = [...table.querySelectorAll("th")].map(cell => cell.textContent);
          return /^(素质|Quality)$/i.test(labels[0]?.trim()) && labels.some(label => /QA|数值/.test(label));
        });
        if (qa) {
          const labels = [...qa.querySelectorAll("th")].map(cell => cell.textContent);
          const currentIndex = labels.findIndex(label => /当前.*QA|QA.*当前/.test(label));
          const maxIndex = labels.findIndex(label => /上限/.test(label));
          const grid = node("dl", "triangle-qa-grid");
          let total;
          for (const row of qa.querySelectorAll("tbody tr")) {
            const label = row.cells[0]?.textContent.trim();
            const value = row.cells[Math.max(1, currentIndex)]?.textContent.trim();
            if (!label || !value) continue;
            const max = row.cells[maxIndex]?.textContent.trim();
            if (/^(总计|合计)$/.test(label)) {
              total = node("span", "triangle-qa-total", "合计 " + value + (max ? " / " + max : ""));
              continue;
            }
            const parts = label.match(/^(.+?)[（(]([^）)]+)[）)]$/);
            const title = node("dt", "", parts?.[1].trim() || label);
            if (parts) title.title = parts[2];
            const metric = node("dd");
            metric.append(node("strong", "", value));
            if (max) metric.append(node("small", "", "/ " + max));
            const tile = node("div", "triangle-qa-tile");
            tile.dataset.available = String(Number(value) > 0);
            tile.append(title, metric);
            grid.append(tile);
          }
          const display = node("div", "triangle-qa");
          if (total) display.append(total);
          display.append(grid);

          // Keep the original questionnaire and corrections together behind one disclosure.
          const history = node("div", "workspace-sheet-copy");
          const qaWrapper = qa.closest(".message-table") || qa;
          for (const item of [...copy.children]) {
            if (item === qaWrapper) break;
            if (!/^初始 QA$/.test(item.textContent.trim())) history.append(item);
          }
          qaWrapper.remove();
          for (const [key, value] of triangleResourceValues(copy)) resources.set(key, value);
          qaBlock = sheetBlock("素质保证（QA）", display);
          if (!resourcesOnly) {
            if (history.childElementCount) display.append(foldSheetContent("自我评估与校正记录", history));
            if (copy.textContent.trim()) display.append(foldSheetContent("QA 说明与建卡记录", copy));
          }
          continue;
        }
      }
      if (/资源/.test(section.title)) {
        for (const [key, value] of triangleResourceValues(copy)) resources.set(key, value);
      } else {
        identity.push(foldSheetContent(section.title || "身份资料", copy));
      }
    }
    if (qaBlock) container.append(qaBlock);

    const resourceGrid = node("dl", "triangle-resource-grid");
    const tracks = node("div", "triangle-tracks");
    for (const [label, value] of resources) {
      if (/初始补给|Playwall|^职级$/.test(label)) continue;
      if (/(Competency|Reality|Anomaly).*轨迹/i.test(label)) {
        const track = node("div", "triangle-track");
        track.append(node("span", "", label.replace(/轨迹$/, "").trim()), node("strong", "", value));
        const progress = value.match(/^(\d+)\s*\/\s*(\d+)$/);
        if (progress && Number(progress[2]) > 0) {
          const cells = node("div", "triangle-track-cells");
          cells.setAttribute("aria-hidden", "true");
          for (let index = 0; index < Math.min(30, Number(progress[2])); index++) {
            const cell = node("span");
            if (index < Number(progress[1])) cell.classList.add("marked");
            cells.append(cell);
          }
          track.append(cells);
        }
        tracks.append(track);
      } else {
        resourceGrid.append(sheetStat(label, value));
      }
    }
    if (resourceGrid.childElementCount) container.append(sheetBlock("资源快照", resourceGrid));
    if (tracks.childElementCount) container.append(sheetBlock("工作／生活平衡", tracks));
    if (!resourcesOnly) container.append(...identity);
  }

  function renderTriangleArc(container, sections, markdown) {
    const index = node("div", "triangle-arc-index");
    for (const section of sections) {
      const copy = sheetCopy(markdown, section.body);
      const label = section.title.replace(/^ARC[｜|]\s*/, "");
      const category = label.split(/[：:]/, 1)[0];
      const body = node("div", "triangle-arc-body");
      let part = body;
      for (const child of [...copy.children]) {
        if (/^初始补给/.test(child.textContent.trim()) && child.matches("h3,h4")) {
          part = document.createDocumentFragment();
          continue;
        }
        if (child.matches("h3,h4")) {
          if (/入职|部门工作意向/.test(child.textContent)) {
            part = node("div", "workspace-sheet-copy");
            body.append(foldSheetContent(child.textContent, part));
          } else {
            part = node("article", "sheet-entry triangle-arc-entry");
            part.append(node("h4", "", child.textContent));
            body.append(part);
          }
        } else part.append(child);
      }
      const block = sheetBlock(label, body);
      block.classList.add("triangle-arc-section");
      const jump = node("button", "ghost", category);
      jump.type = "button";
      jump.onclick = () => {
        block.tabIndex = -1;
        block.focus({preventScroll: true});
        block.scrollIntoView({block: "start"});
      };
      index.append(jump);
      container.append(block);
    }
    if (index.childElementCount > 1) container.prepend(index);
  }

  function renderTriangleEquipment(container, sheet, markdown) {
    for (const section of sheet.groups?.["装备"] || []) {
      container.append(sheetBlock(section.title, sheetCopy(markdown, section.body)));
    }
    const supplies = new Set();
    for (const section of sheet.groups?.["概览"] || []) {
      const amount = triangleResourceValues(sheetCopy(markdown, section.body)).get("初始补给");
      if (amount) for (const item of amount.split(/[；;]/)) if (item.trim()) supplies.add(item.trim());
    }
    if (supplies.size) {
      const list = node("ul", "triangle-equipment-list");
      for (const item of supplies) list.append(node("li", "", item));
      container.append(sheetBlock("初始补给", list));
    }
    for (const section of sheet.groups?.["能力"] || []) {
      const copy = sheetCopy(markdown, section.body);
      for (const title of copy.querySelectorAll("h3,h4")) {
        if (!title.textContent.startsWith("初始补给")) continue;
        const details = node("div", "workspace-sheet-copy");
        let sibling = title.nextElementSibling;
        while (sibling && !sibling.matches("h3,h4")) {
          const next = sibling.nextElementSibling;
          details.append(sibling);
          sibling = next;
        }
        if (details.childElementCount) container.append(sheetBlock(title.textContent, details));
      }
    }
    if (!container.childElementCount) empty(container, "暂无已登记的装备或补给");
  }

  function renderSheetPlaywall(container, sheet, markdown) {
    if (!sheet.playwall?.length) {
      empty(container, sheet.role === "npc" ? "暂无此角色的已登记解锁项" : "暂无已解锁的 Playwall");
      return;
    }
    for (const entry of sheet.playwall) {
      const facts = node("div", "triangle-playwall-entry");
      if (entry.summary) facts.append(node("p", "workspace-record-copy", entry.summary));
      const source = node("details", "sheet-disclosure");
      const document = node("div", "workspace-sheet-copy");
      source.append(node("summary", "", entry.reference), document);
      source.addEventListener("toggle", async () => {
        if (!source.open || document.dataset.loaded) return;
        document.dataset.loaded = "pending";
        document.textContent = "正在读取规则原文…";
        try {
          const url = "/api/workbench/rules/triangle_agency/playwall/document/" + encodeURIComponent(entry.code)
            + "?scope=" + encodeURIComponent(sheet.campaign_id);
          const response = await fetch(url, {headers: authHeaders(), cache: "no-store"});
          const data = await response.json();
          if (!response.ok) throw Error(data.detail || "规则原文暂不可用");
          document.innerHTML = markdown(data.content);
        } catch (error) {
          delete document.dataset.loaded;
          document.textContent = error.message;
        }
      });
      facts.append(source);
      container.append(sheetBlock(entry.code + " · " + entry.title, facts));
    }
  }

  function sheetTrack(container, label, current, maximum) {
    const track = node("div", "sheet-track");
    const title = node("div", "sheet-track-title");
    title.append(node("span", "", label), node("strong", "", current + " / " + maximum));
    const cells = node("div", "sheet-track-cells");
    cells.setAttribute("aria-hidden", "true");
    for (let index = 0; index < maximum; index++) {
      cells.append(node("span", index < current ? "is-filled" : ""));
    }
    track.append(title, cells);
    container.append(track);
  }

  const bladesAttributes = [
    ["洞察", "Insight", [["狩猎", "Hunt"], ["研究", "Study"], ["审视", "Survey"], ["修补", "Tinker", "修理", "操作"]]],
    ["身手", "Prowess", [["灵巧", "Finesse", "巧手"], ["潜行", "Prowl"], ["斗殴", "Skirmish", "苦斗"], ["破坏", "Wreck"]]],
    ["决心", "Resolve", [["同调", "Attune", "调谐"], ["命令", "Command", "号令"], ["交结", "Consort", "交往"], ["动摇", "Sway", "说服"]]],
  ];

  function renderBladesActions(copy) {
    const table = [...copy.querySelectorAll("table")].find(item =>
      [...item.querySelectorAll("th")].some(cell => /^点数$/.test(cell.textContent.trim())));
    if (!table) return false;
    const headers = [...table.querySelectorAll("th")].map(cell => cell.textContent.trim());
    const actionIndex = headers.indexOf("行动");
    const scoreIndex = headers.indexOf("点数");
    if (actionIndex < 0 || scoreIndex < 0) return false;

    const scores = new Map();
    for (const row of table.tBodies[0]?.rows || []) {
      const names = row.cells[actionIndex]?.textContent.trim().split(/[、，,]/);
      const values = row.cells[scoreIndex]?.textContent.trim().split("/");
      if (!names || !values || names.length !== values.length || values.some(value => !/^[0-4]$/.test(value.trim()))) {
        return false;
      }
      for (const [index, name] of names.entries()) scores.set(name.trim(), Number(values[index]));
    }
    if (!scores.size) return false;

    const grid = node("div", "blades-action-groups");
    const used = new Set();
    for (const [attribute, english, actions] of bladesAttributes) {
      const ratings = actions.map(aliases => {
        const name = aliases.find(alias => scores.has(alias));
        if (name) used.add(name);
        return [name || aliases[0], scores.get(name)];
      });
      const complete = ratings.every(([, value]) => value !== undefined);
      const panel = node("section", "sheet-entry blades-action-group");
      const head = node("header", "sheet-entry-head");
      head.append(node("h4", "", attribute + " " + english));
      if (complete) head.append(node("span", "sheet-rule-tag",
        "抗性 " + ratings.filter(([, value]) => value > 0).length + "d"));
      panel.append(head);
      for (const [name, value] of ratings) {
        if (value !== undefined) sheetTrack(panel, name, value, 4);
      }
      if (panel.childElementCount > 1) grid.append(panel);
    }
    if (used.size !== scores.size) return false;
    const source = table.closest(".message-table") || table;
    if (headers.some(value => !["属性", "行动", "点数"].includes(value))) {
      source.replaceWith(grid, foldSheetContent("行动点来源", source.cloneNode(true)));
    } else source.replaceWith(grid);
    return true;
  }

  function renderSheetProgress(copy) {
    for (const table of copy.querySelectorAll("table")) {
      const headers = [...table.querySelectorAll("th")].map(cell => cell.textContent.trim());
      const labelIndex = headers.indexOf("轨道");
      const currentIndex = headers.findIndex(header => /^(当前|当前 XP)$/.test(header));
      const maxIndex = headers.findIndex(header => /^(上限|满轨阈值)$/.test(header));
      if ([labelIndex, currentIndex, maxIndex].includes(-1)) continue;
      const tracks = node("div", "sheet-progress-grid");
      const rows = [...(table.tBodies[0]?.rows || [])];
      const ratings = rows.map(row => [labelIndex, currentIndex, maxIndex].map(index => row.cells[index]?.textContent.trim()));
      if (!ratings.length || !ratings.every(([label, current, max]) =>
        label && /^\d+$/.test(current) && /^\d+$/.test(max) && Number(max) > 0 && Number(max) <= 24
        && Number(current) <= Number(max))) continue;
      for (const [label, current, max] of ratings) sheetTrack(tracks, label, Number(current), Number(max));
      const source = table.closest(".message-table") || table;
      if (headers.length > 3) source.replaceWith(tracks, foldSheetContent("查看原始记录", source.cloneNode(true)));
      else source.replaceWith(tracks);
    }
  }

  function renderCairnInventory(copy) {
    const capacity = node("div", "workspace-resource-list cairn-capacity");
    for (const line of copy.querySelectorAll("li")) {
      const filled = line.textContent.match(/^(总库存占用|背包内部占用)[：:]\s*(\d+)\s*\/\s*(\d+)/);
      if (!filled) continue;
      const occupied = Number(filled[2]), maximum = Number(filled[3]);
      if (maximum < 1 || maximum > 10 || occupied > maximum) continue;
      sheetTrack(capacity, filled[1], occupied, maximum);
      line.remove();
    }
    for (const list of copy.querySelectorAll("ul")) {
      if (!list.children.length) list.remove();
    }
    for (const table of copy.querySelectorAll("table")) {
      const headers = [...table.querySelectorAll("th")].map(cell => cell.textContent.trim());
      const nameIndex = headers.findIndex(value => /物品|^装备$/.test(value));
      const slotsIndex = headers.findIndex(value => /占格|^格$/.test(value));
      if (nameIndex < 0 || slotsIndex < 0) continue;
      const list = node("ul", "cairn-inventory-list");
      const numberedSlots = headers[slotsIndex] === "格";
      const numbered = new Map();
      const rows = [...table.querySelectorAll("tbody tr")];
      if (numberedSlots) {
        for (const row of rows) {
          const range = row.cells[slotsIndex]?.textContent.trim().match(/^(10|[1-9])(?:\s*[-–—~至]\s*(10|[1-9]))?$/);
          if (!range) continue;
          const first = Number(range[1]), last = Number(range[2] || range[1]);
          if (last < first) continue;
          const name = row.cells[nameIndex]?.textContent.trim();
          if (!name) continue;
          for (let slot = first; slot <= last; slot++) {
            numbered.set(slot, /^(空余|空位|空)$/.test(name) ? "" : name);
          }
        }
        if (!capacity.childElementCount && numbered.size === 10) {
          sheetTrack(capacity, "总库存占用", [...numbered.values()].filter(Boolean).length, 10);
        }
      }
      for (const row of rows) {
        const name = row.cells[nameIndex]?.textContent.trim();
        if (!name) continue;
        const item = node("li", "cairn-inventory-item");
        if (name === "小计" || name === "空余") item.classList.add("inventory-summary");
        const details = [...row.cells].map(cell => cell.textContent.trim())
          .filter((_, index) => index !== nameIndex && index !== slotsIndex).filter(Boolean);
        const description = node("div");
        description.append(node("strong", "", name));
        if (details.length) description.append(node("small", "", details.join(" · ")));
        item.append(description);
        const slots = row.cells[slotsIndex]?.textContent.trim();
        if (slots) item.append(node("span", "sheet-rule-tag", headers[slotsIndex] === "格" ? "格 " + slots
          : /格$/.test(slots) ? slots : slots + " 格"));
        list.append(item);
      }
      if (list.childElementCount) (table.closest(".message-table") || table).replaceWith(list);
    }
    if (capacity.childElementCount) copy.prepend(capacity);
  }

  function formatSheetEntries(copy, group) {
    let part = copy;
    for (const element of [...copy.children]) {
      if (element.matches("h3,h4")) {
        part = node("section", group === "装备" ? "sheet-entry" : "sheet-entry-group");
        const match = element.textContent.match(/^(主武器|副武器|护甲)[：:]\s*(.+)/);
        const label = match?.[2] ?? element.textContent;
        part.append(node("h4", "", label));
        if (match) part.dataset.equipment = match[1];
        element.replaceWith(part);
      } else if (part !== copy) {
        part.append(element);
      }
    }
    const entries = copy.querySelectorAll(".sheet-entry");
    if (group === "装备") {
      for (const entry of entries) {
        const list = entry.querySelector(":scope > ul");
        if (!list) continue;
        if (!entry.dataset.equipment && /携行|物品|道具|补给/.test(entry.querySelector("h4")?.textContent || "")) {
          list.classList.add("sheet-equipment-list");
          for (const item of list.children) {
            const match = item.textContent.trim().match(/^([^：:]{1,26})[：:]\s*(.+)$/s);
            item.classList.add("sheet-equipment-item");
            if (match && !item.querySelector("a,code,em")) {
              item.replaceChildren(node("strong", "", match[1]), node("span", "", match[2]));
            }
          }
          continue;
        }
        const facts = node("dl", "sheet-entry-facts");
        for (const item of [...list.children]) {
          const match = item.textContent.match(/^([^：:]{1,18})[：:]\s*(.+)$/s);
          const finalThreshold = item.textContent.match(/^最终伤害阈值计算[：:].*即(重度\s*\d+\s*\/\s*严重\s*\d+)/);
          if (finalThreshold) facts.append(sheetStat("最终伤害阈值", finalThreshold[1]));
          if (!match || /计算|特性|说明|使用/.test(match[1]) || match[2].length > 52) continue;
          if (item.querySelector("a,code,em")) continue;
          const proficiency = match[1] === "熟练值" && match[2].match(/^(\d+)[；;]\s*当前单次伤害骰为\s*(.+)$/s);
          if (proficiency) {
            facts.append(sheetStat("熟练值", proficiency[1]), sheetStat("当前伤害骰", proficiency[2].replace(/[。.]$/, "")));
          } else {
            const tile = sheetStat(match[1], match[2]);
            if (match[2].length > 22) tile.classList.add("sheet-stat-long");
            facts.append(tile);
          }
          item.remove();
        }
        if (facts.children.length) list.before(facts);
        if (!list.children.length) list.remove();
      }
      return;
    }
    for (const paragraph of copy.querySelectorAll("p")) {
      const title = paragraph.firstElementChild;
      const list = paragraph.nextElementSibling;
      if (!title?.matches("strong") || title.textContent.trim() !== paragraph.textContent.trim() ||
          !list?.matches("ul,ol")) continue;
      const entry = node("article", "sheet-entry sheet-ability");
      const head = node("header", "sheet-entry-head");
      head.append(node("h5", "", title.textContent.trim()));
      const description = node("div", "sheet-ability-copy");
      paragraph.replaceWith(entry);
      description.append(list);
      entry.append(head, description);
    }
    for (const list of [...copy.querySelectorAll(":scope > :is(ul,ol), .sheet-entry-group > :is(ul,ol)")]) {
      const content = document.createDocumentFragment();
      let cards;
      let remaining;
      for (const item of [...list.children]) {
        const strong = item.firstElementChild?.matches("strong") ? item.firstElementChild : null;
        const plain = item.textContent.trim().match(/^([^：:]{0,20}特性)[：:]\s*([^，。；：:]+)[，。；：:]\s*(.+)$/s);
        const title = plain?.[2] || strong?.textContent.trim().replace(/[：:]$/, "");
        const rule = plain?.[3] || (strong && item.textContent.trim().slice(strong.textContent.trim().length)
          .replace(/^[：:\s]+/, ""));
        if (!title || !rule) {
          cards = null;
          if (!remaining) {
            remaining = list.cloneNode(false);
            content.append(remaining);
          }
          remaining.append(item);
          continue;
        }
        remaining = null;
        if (!cards) {
          cards = node("div", "sheet-ability-grid");
          content.append(cards);
        }
        const entry = node("article", "sheet-entry sheet-ability");
        const head = node("header", "sheet-entry-head");
        head.append(node("h5", "", title));
        const category = plain?.[1] || rule.match(/^\S+\s*\d+\s*级(?:法术|能力)/)?.[0];
        if (category) head.append(node("span", "sheet-rule-tag sheet-rule-category", category));
        const tags = node("div", "sheet-rule-tags");
        const badges = rule.matchAll(/(?:花费|标记)\s*\d+\s*(?:点)?(?:希望|压力)(?:点)?|每(?:长|短)休一次|难度\s*\d+|回想费用\s*\d+|施法掷骰|(?:极近|近|远|极远)距离/g);
        for (const badge of new Set(Array.from(badges, match => match[0]))) {
          tags.append(node("span", /花费|标记/.test(badge) ? "sheet-rule-tag sheet-rule-cost" : "sheet-rule-tag", badge));
        }
        const description = node("div", "sheet-ability-copy");
        if (plain) description.textContent = rule;
        else {
          strong.remove();
          if (item.firstChild?.nodeType === Node.TEXT_NODE) {
            item.firstChild.textContent = item.firstChild.textContent.replace(/^[：:\s]+/, "");
          }
          description.append(...item.childNodes);
        }
        entry.append(head);
        if (tags.childElementCount) entry.append(tags);
        entry.append(description);
        cards.append(entry);
      }
      list.replaceWith(content);
    }
  }

  function sheetStat(label, value, isAttribute = false) {
    const tile = node("div", "sheet-stat");
    if (isAttribute && /^[+−-]?[0-9]+$/.test(value.trim())) {
      const number = Number(value.trim().replace("−", "-"));
      if (number) tile.dataset.sign = number > 0 ? "positive" : "negative";
      if (number > 0) value = "+" + number;
    }
    tile.append(node("dt", "", label), node("dd", "", value));
    return tile;
  }

  async function notebookRequest(conversationId, options = {}) {
    const response = await fetch("/api/gm/workspace/" + encodeURIComponent(conversationId) + "/notebook", {
      ...options, headers: { ...authHeaders(), "Content-Type": "application/json" }, cache: "no-store"
    });
    const payload = await response.json();
    if (!response.ok) {
      const error = new Error(payload.detail || "无法读取或保存笔记。");
      error.status = response.status;
      throw error;
    }
    return payload;
  }

  function renderNotebook(container) {
    const id = state.conversationId;
    const server = notebook;
    let draft = notebookDrafts.get(id);
    const editor = node("textarea", "notebook-editor");
    editor.setAttribute("aria-label", "本场笔记");
    editor.placeholder = "记录这场会话的信息…";
    editor.maxLength = 60000;
    editor.value = draft?.text ?? server.text;
    const toolbar = node("div", "notebook-format");
    toolbar.setAttribute("role", "group");
    toolbar.setAttribute("aria-label", "笔记排版");
    const formats = { heading: "标题", bold: "粗体", italic: "斜体", quote: "引用", list: "列表" };
    for (const [key, label] of Object.entries(formats)) {
      const button = node("button", "ghost", label);
      button.type = "button";
      button.addEventListener("mousedown", event => event.preventDefault());
      button.addEventListener("click", () => formatTextarea(editor, key));
      toolbar.append(button);
    }
    const preview = node("div", "workspace-sheet-copy notebook-preview workspace-card");
    const edit = node("button", "ghost", "编辑笔记");
    edit.type = "button";
    let editing = false;
    function showMode(active, focus = true) {
      editing = active;
      preview.hidden = active;
      toolbar.hidden = !active;
      editor.hidden = !active;
      save.hidden = !active;
      edit.textContent = active ? "返回阅读" : draft ? "继续编辑" : "编辑笔记";
      if (!active) {
        preview.replaceChildren();
        if (notebook.text.trim()) preview.innerHTML = renderMarkdown(notebook.text);
        else empty(preview, "还没有笔记");
      }
      if (focus) (active ? editor : edit).focus();
    }
    edit.addEventListener("click", () => showMode(!editing));
    const actions = node("div", "notebook-actions");
    const save = node("button", "primary", "保存笔记");
    save.type = "button";
    const status = node("div", "workspace-muted");
    status.setAttribute("role", "status");
    const latest = node("details", "workspace-card notebook-alternate");
    latest.hidden = true;
    const latestText = node("div", "workspace-sheet-copy");
    latest.append(node("summary", "", "查看另一页面保存的笔记"), latestText);
    const overwrite = node("button", "ghost", "用我的草稿覆盖");
    overwrite.type = "button";
    overwrite.hidden = true;
    let busy = false;
    let conflict = Boolean(draft && draft.revision !== server.revision);
    function syncControls() {
      save.disabled = busy || !draft || conflict;
      overwrite.hidden = !conflict;
      overwrite.disabled = busy;
      latest.hidden = !conflict;
      if (conflict) {
        latestText.innerHTML = renderMarkdown(notebook.text);
        status.textContent = "笔记已在另一页面更新。你的草稿仍在。";
      } else {
        status.textContent = busy ? "正在保存…" : draft ? "有未保存的修改" : notebook.updated_at ? "已保存" : "";
      }
    }
    editor.addEventListener("input", () => {
      draft = { text: editor.value, revision: draft?.revision ?? notebook.revision };
      notebookDrafts.set(id, draft);
      syncControls();
    });
    async function persist(expectedRevision) {
      if (!draft || busy) return;
      const submitted = draft;
      busy = true;
      syncControls();
      try {
        const saved = await notebookRequest(id, { method: "PUT", body: JSON.stringify({
          text: submitted.text, expected_revision: expectedRevision
        }) });
        if (notebookDrafts.get(id) === submitted) {
          notebookDrafts.delete(id);
          draft = undefined;
        } else {
          const newer = notebookDrafts.get(id);
          if (newer) newer.revision = saved.revision;
        }
        if (state.conversationId === id) notebook = saved;
        conflict = false;
      } catch (error) {
        if (!editor.isConnected) return;
        if (error.status === 409) {
          try {
            const current = await notebookRequest(id);
            if (!editor.isConnected) return;
            notebook = current;
            conflict = true;
          } catch (refreshError) {
            error = refreshError;
          }
        }
        if (!conflict) {
          busy = false;
          syncControls();
          status.textContent = error.message;
          return;
        }
      } finally {
        busy = false;
      }
      if (editor.isConnected) {
        syncControls();
        if (!draft && !conflict) showMode(false, editing);
      }
    }
    save.addEventListener("click", () => persist(draft?.revision));
    overwrite.addEventListener("click", () => persist(notebook.revision));
    actions.append(edit, save, overwrite, status);
    container.append(actions, preview, toolbar, editor, latest);
    syncControls();
    showMode(false, false);
  }

  function npcIdentity(npc, includeLocation = false) {
    const name = node("span", "workspace-record-name", npc.name || "未命名人物");
    const identity = node("span", "workspace-record-identity");
    identity.append(name);
    if (npc.status) identity.append(node("span", "workspace-record-status", npc.status));
    const title = node("span", "workspace-record-title");
    title.append(identity);
    const context = [npc.title || npc.role, includeLocation && npc.location].filter(Boolean).join(" · ");
    if (context) title.append(node("span", "workspace-record-meta", context));
    return title;
  }

  function renderPublicNpc(npc) {
    const facts = [["势力", npc.faction], ["与队伍的关系", npc.relationship],
      ["最近出现", npc.last_seen], ["备注", npc.notes]].filter(([, value]) => value);
    const hasDetails = Boolean(npc.description || facts.length);
    const card = node(hasDetails ? "details" : "article", "workspace-record workspace-npc-record");
    const identity = node(hasDetails ? "summary" : "div", "workspace-record-summary");
    identity.append(npcIdentity(npc));
    if (npc.description) identity.append(node("span", "workspace-record-copy workspace-record-preview", npc.description));
    card.append(identity);
    if (facts.length) {
      const list = node("dl", "workspace-record-facts");
      for (const [label, value] of facts) {
        list.append(node("dt", "", label), node("dd", "", value));
      }
      card.append(list);
    }
    return card;
  }

  function renderNpcs(container) {
    const npcs = state.data.npcs || [];
    const notes = state.data.player_notes?.npcs || [];
    const search = node("input", "workspace-npc-search");
    search.type = "search";
    search.setAttribute("aria-label", "搜索 NPC");
    search.placeholder = "搜索姓名、身份、地点或状态";
    search.value = state.npcSearch;

    const catalog = node("div", "workspace-records");
    const publicSection = node("section", "workspace-record-section");
    const publicHeader = node("div", "workspace-record-section-head");
    publicHeader.append(node("h3", "", "公开 NPC"), search);
    const results = node("div", "workspace-npc-results");
    publicSection.append(publicHeader, results);

    const notesSection = node("section", "workspace-record-section");
    const header = node("div", "workspace-record-section-head");
    header.append(node("h3", "", "我的 NPC 记录"));
    const add = node("button", "ghost workspace-record-add", "＋ 记录 NPC");
    add.type = "button";
    add.addEventListener("click", () => openNoteEditor("npc"));
    header.append(add);
    const list = node("div", "workspace-note-list");
    const noteCards = notes.map((note) => {
      const card = node("article", "workspace-note-card workspace-record workspace-npc-note");
      const content = node("div", "workspace-record-summary");
      content.append(npcIdentity(note, true));
      if (note.description) content.append(node("p", "workspace-record-copy", note.description));
      if (note.relationship) content.append(node("p", "workspace-note", "关系：" + note.relationship));
      if (note.notes) content.append(node("p", "workspace-note", note.notes));

      const actions = node("div", "workspace-note-actions");
      const edit = node("button", "ghost", "编辑");
      edit.type = "button";
      edit.setAttribute("aria-label", "编辑 " + (note.name || "未命名人物"));
      edit.addEventListener("click", () => openNoteEditor("npc", note));
      const remove = node("button", "ghost workspace-record-delete", "删除");
      remove.type = "button";
      remove.setAttribute("aria-label", "删除 " + (note.name || "未命名人物"));
      remove.addEventListener("click", () => deleteNote("npc", note));
      actions.append(edit, remove);
      card.append(content, actions);
      list.append(card);
      return card;
    });
    const notesEmpty = node("p", "workspace-record-empty");
    notesSection.append(header, list, notesEmpty);
    catalog.append(publicSection, notesSection);
    container.append(catalog);

    function showMatches() {
      const query = search.value.trim().toLocaleLowerCase();
      state.npcSearch = search.value;
      results.replaceChildren();
      const matches = (npc) => [
        npc.name, npc.title, npc.role, npc.status, npc.location, npc.faction,
        npc.relationship, npc.description, npc.notes
      ].some(value => String(value ?? "").toLocaleLowerCase().includes(query));
      const groups = new Map();
      npcs.filter(matches).sort((a, b) => String(a.name).localeCompare(String(b.name), "zh")).forEach(npc => {
        const location = npc.location || npc.faction || "未标注地点";
        if (!groups.has(location)) groups.set(location, []);
        groups.get(location).push(npc);
      });
      for (const [location, entries] of groups) {
        const group = node("section", "workspace-npc-location");
        group.append(node("h4", "", location), ...entries.map(renderPublicNpc));
        results.append(group);
      }
      if (!groups.size) {
        results.append(node("p", "workspace-record-empty", query ? "没有匹配的公开 NPC" : "暂无公开 NPC"));
      }
      notes.forEach((note, index) => { noteCards[index].hidden = !matches(note); });
      notesEmpty.hidden = noteCards.some(card => !card.hidden);
      notesEmpty.textContent = notes.length ? "没有匹配的个人记录" : "记录遇见的人物、关系和你的观察。";
    }
    search.addEventListener("input", showMatches);
    showMatches();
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

  function renderGmResources(container) {
    const gmResources = state.data.system?.gm || {};
    const chips = node("div", "workspace-chips");
    chip(chips, "Chaos", gmResources.chaos);
    chip(chips, "恐惧", gmResources.fear);
    chip(chips, "希望", gmResources.hope);
    if (chips.childElementCount) {
      const gmCard = node("section", "workspace-card");
      gmCard.append(node("h3", "", "GM 资源"), chips);
      container.append(gmCard);
    }

  }

  function renderWorld(container) {
    const fields = {
      major_event: "大事件", player_impact: "玩家造成的重大影响", completed_task: "已完成任务"
    };
    const milestones = state.data.milestones || [];
    if (!milestones.length) {
      empty(container, "暂无已登记的大事", "可以记录大事件、你的重大影响或已完成的任务。");
    }
    for (const [kind, label] of Object.entries(fields)) {
      const entries = milestones.filter(item => item.kind === kind);
      if (!entries.length) continue;
      const section = node("section", "workspace-info-group");
      section.append(node("h3", "", label));
      for (const item of entries) {
        const card = node("article", "workspace-card");
        card.append(node("h4", "", item.title));
        if (item.summary) card.append(node("p", "workspace-card-copy", item.summary));
        section.append(card);
      }
      container.append(section);
    }

    const notesSection = node("section");
    const head = node("div", "workspace-note-head");
    head.append(node("div", "workspace-section-title", "我的大事笔记"));
    const add = node("button", "workspace-add-note", "＋ 添加世界笔记");
    add.type = "button"; add.addEventListener("click", () => openNoteEditor("world"));
    head.append(add); notesSection.append(head);
    const notes = state.data.player_notes?.world || [];
    if (!notes.length) {
      notesSection.append(node("div", "workspace-muted", "记下已发生的大事、你改变的局势和已完成的任务。"));
    } else {
      const list = node("div", "workspace-note-list");
      const legacy = node("details", "workspace-card workspace-npc-group");
      legacy.append(node("summary", "", "其他已有笔记"));
      const primaryCategories = new Set(["大事件", "重大影响", "任务", "已完成任务"]);
      notes.slice().reverse().forEach((note) => {
        const card = node("article", "workspace-note-card");
        const title = node("div", "workspace-note-head");
        title.append(node("strong", "", note.title || "未命名记录"),
          node("span", "workspace-note-tag", note.category === "已完成任务" ? "任务" : note.category || "世界笔记"));
        card.append(title);
        if (note.body) card.append(node("p", "workspace-card-copy", note.body));
        if (note.tags?.length) card.append(node("div", "workspace-muted", note.tags.join(" · ")));
        const actions = node("div", "workspace-note-actions");
        const edit = node("button", "ghost", "编辑");
        edit.type = "button"; edit.addEventListener("click", () => openNoteEditor("world", note));
        const remove = node("button", "ghost", "删除");
        remove.type = "button"; remove.addEventListener("click", () => deleteNote("world", note));
        actions.append(edit, remove); card.append(actions);
        (primaryCategories.has(note.category) ? list : legacy).append(card);
      });
      if (list.childElementCount) notesSection.append(list);
      if (legacy.childElementCount > 1) notesSection.append(legacy);
    }
    container.append(notesSection);
  }


  function renderMap(container) {
    const prepared = state.data.prepared_maps || [];
    if (prepared.length) {
      const picker = node("div", "prepared-map-picker");
      const field = node("div", "field");
      const label = node("label", "", "已备好的玩家地图");
      label.htmlFor = "preparedMapSelect";
      const select = node("select");
      select.id = "preparedMapSelect";
      for (const map of prepared) {
        const option = node("option", "", map.title);
        option.value = map.id;
        select.append(option);
      }
      field.append(label, select);
      const apply = node("button", "ghost", "调用地图");
      apply.type = "button";
      const status = node("div", "workspace-muted");
      status.setAttribute("role", "status");
      apply.addEventListener("click", async () => {
        const id = state.conversationId;
        apply.disabled = true;
        try {
          const response = await fetch("/api/gm/workspace/" + encodeURIComponent(id) + "/prepared-map", {
            method: "POST", headers: { ...authHeaders(), "Content-Type": "application/json" },
            body: JSON.stringify({ map_id: select.value })
          });
          const result = await response.json();
          if (!response.ok) throw new Error(result.detail || "地图调用失败。");
          if (state.conversationId === id) await refresh();
        } catch (error) {
          status.textContent = error.message;
        } finally {
          apply.disabled = false;
        }
      });
      picker.append(field, apply);
      container.append(picker, status);
    }
    const map = state.data.map;
    if (!map) {
      empty(container, "当前没有可展示的地图",
        "开团时，需要把玩家可见的地图发布到当前会话。发布后，这里会显示已公开的地点标记。");
      return;
    }
    const layout = node("div", "workspace-map-layout");
    const mapCard = node("section", "workspace-map-card");
    const heading = node("div", "workspace-map-heading");
    heading.append(node("h3", "", map.title || "当前地图"));
    if (map.description) heading.append(node("p", "workspace-record-copy", map.description));
    mapCard.append(heading);
    layout.append(mapCard);
    container.append(layout);

    const markers = Array.isArray(map.markers) ? map.markers : [];
    if (!markers.length) {
      mapCard.append(node("div", "workspace-empty", "地图已发布，暂无带坐标的公开地点。"));
      return;
    }

    const surface = node("div", "workspace-map-surface");
    surface.setAttribute("role", "group");
    surface.setAttribute("aria-label", map.title || "当前地图");
    mapCard.append(surface);
    const locations = node("section", "workspace-location-list");
    locations.append(node("h3", "", "公开地点"));
    const rows = node("ul", "workspace-location-rows");
    locations.append(rows);
    layout.append(locations);

    const entries = markers.map((marker, index) => {
      const name = marker.name || marker.label || "地点 " + (index + 1);
      const pin = node("button", "workspace-map-marker", marker.label || name);
      pin.type = "button";
      pin.setAttribute("aria-label", name);
      pin.style.left = marker.x + "%";
      pin.style.top = marker.y + "%";
      surface.append(pin);

      const row = node("li", "workspace-record workspace-location-row");
      const select = node("button", "workspace-location-select");
      select.type = "button";
      const identity = node("span", "workspace-record-identity");
      identity.append(node("span", "workspace-record-name", name));
      if (marker.status) identity.append(node("span", "workspace-record-status", marker.status));
      select.append(identity);
      if (marker.category) select.append(node("span", "workspace-record-meta", marker.category));
      row.append(select);
      const notes = marker.notes ? node("p", "workspace-record-copy workspace-location-notes", marker.notes) : null;
      if (notes) row.append(notes);
      rows.append(row);
      pin.addEventListener("click", () => selectLocation(index, true));
      select.addEventListener("click", () => selectLocation(index));
      return { pin, row, select, notes };
    });

    function selectLocation(index, fromMap = false) {
      entries.forEach(({ pin, row, select, notes }, entryIndex) => {
        const active = index === entryIndex;
        row.classList.toggle("active", active);
        pin.setAttribute("aria-pressed", String(active));
        select.setAttribute("aria-pressed", String(active));
        if (notes) notes.hidden = !active;
      });
      if (fromMap) entries[index].row.scrollIntoView({ block: "nearest" });
    }

    selectLocation(0);
  }

  function renderRolls(container) {
    const conversationId = state.conversationId;
    window.TrpgRolls.render(container, state.data, {
      headers: authHeaders, refresh, formatDate: fmtDate,
      isCurrent: () => state.conversationId === conversationId,
    });
  }

  function renderRecap(container) {
    const recap = state.data.recap || {};
    const card = node("section", "workspace-card");
    const running = Boolean(state.recapRequest);
    if (recap.text) {
      card.append(node("p", "workspace-card-copy", recap.text));
      if (recap.updated_at) card.append(node("div", "workspace-muted", "更新于 " + fmtDate(recap.updated_at)));
    }
    const pending = recap.pending_messages || 0;
    const status = node("div", "workspace-muted", running ?
      (state.recapRequest.rebuild ? "正在从头重建总结…" : "正在整理新增对话…") :
      pending ? "还有 " + pending + " 条对话待整理" : recap.text ? "已覆盖当前对话" : "有对话内容后即可生成总结。");
    status.setAttribute("role", "status");
    const actions = node("div", "workspace-note-actions");
    const generate = node("button", "primary", recap.text ? "更新总结" : "生成总结");
    generate.type = "button";
    generate.disabled = running || !pending || recap.configured !== true;
    if (recap.configured !== true) status.textContent = "请在工作台设置中配置总结 API。";
    generate.addEventListener("click", () => generateRecap());
    actions.append(generate);
    const rebuild = node("button", "ghost", "全记忆刷新");
    rebuild.type = "button";
    rebuild.disabled = running || (!recap.text && !pending) || recap.configured !== true;
    rebuild.addEventListener("click", () => {
      if (window.confirm("要从头重建当前会话的总结吗？会重新读取本场全部可见对话，完成后替换现有总结。")) {
        generateRecap(true);
      }
    });
    actions.append(rebuild);
    if (recap.text) {
      const copy = node("button", "ghost", "复制总结");
      copy.type = "button";
      copy.addEventListener("click", () => copyText(copy, recap.text, "复制总结"));
      actions.append(copy);
    }
    card.append(status, actions);
    container.append(card);
    if (state.data.session?.mode === "campaign") renderRetrievalAliases(container, recap.configured === true);
  }

  let retrievalAliasRequest = null;

  function renderRetrievalAliases(container, configured) {
    const card = node("section", "workspace-card");
    const topic = node("input", "");
    topic.type = "text";
    topic.maxLength = 120;
    topic.placeholder = "优先主题（可选）";
    topic.setAttribute("aria-label", "优先生成检索词的主题");
    const status = node("div", "workspace-muted", configured ?
      "每批最多处理 20 节，生成时可以继续跑团。" : "请先配置总结模型。");
    status.setAttribute("role", "status");
    const button = node("button", "ghost", "生成一批检索词");
    button.type = "button";
    const conversationId = state.conversationId;
    function update() {
      button.disabled = !configured || Boolean(retrievalAliasRequest?.running);
      const current = retrievalAliasRequest;
      if (current?.conversationId === conversationId) status.textContent = current.message;
    }
    button.addEventListener("click", async () => {
      const request = { conversationId, running: true, message: "正在补检索词，可继续跑团。" };
      retrievalAliasRequest = request;
      update();
      try {
        const path = "/api/gm/workspace/" + encodeURIComponent(conversationId) + "/retrieval-aliases";
        const response = await fetch(path, {
          method: "POST",
          headers: { ...authHeaders(), "Content-Type": "application/json" },
          body: JSON.stringify({ topic: topic.value.trim() })
        });
        const result = await response.json();
        if (!response.ok) throw new Error(result.detail || "生成检索词失败。");
        request.message = result.processed ?
          "已检查 " + result.processed + " 节，保存 " + result.aliases + " 个检索词。剩余 " + result.remaining + " 节。" :
          "当前没有可更新的章节。";
      } catch (error) {
        request.message = error.message;
      } finally {
        request.running = false;
        if (state.conversationId === conversationId && state.tab === "recap") render();
      }
    });
    const actions = node("div", "workspace-note-actions");
    actions.append(topic, button);
    card.append(node("h3", "", "资料检索词"), status, actions);
    update();
    container.append(card);
  }

  async function generateRecap(rebuild = false) {
    if (state.recapRequest) return;
    const conversationId = state.conversationId;
    const request = new AbortController();
    request.rebuild = rebuild;
    state.recapRequest = request;
    render();
    let error = "";
    try {
      let previousCursor = state.data.recap?.through_message_id || 0;
      const path = "/api/gm/workspace/" + encodeURIComponent(conversationId) + "/recap";
      const batchLimit = rebuild ? 1 : 6;
      for (let batch = 0; batch < batchLimit && state.recapRequest === request; batch++) {
        const response = await fetch(path + (rebuild ? "?rebuild=true" : ""), {
          method: "POST", headers: authHeaders(), signal: request.signal
        });
        const recap = await response.json();
        if (!response.ok) throw new Error(recap.detail || "生成总结失败，请重试。");
        if (state.recapRequest !== request) return;
        if (state.data) state.data.recap = recap;
        if (!recap.pending_messages || recap.through_message_id <= previousCursor) break;
        previousCursor = recap.through_message_id;
      }
    } catch (failure) {
      error = failure.message;
    } finally {
      if (state.recapRequest === request) {
        state.recapRequest = null;
        render();
        const status = $("workspaceContent").querySelector('[role="status"]');
        if (state.tab === "recap" && error && status) status.textContent = error;
      }
    }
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
      const category = $("workspaceWorldCategory");
      category.querySelector("[data-existing-category]")?.remove();
      const stored = note ? note.category === "已完成任务" ? "任务" : String(note.category || "") : "大事件";
      if (![...category.options].some(option => option.value === stored)) {
        const option = node("option", "", stored || "原笔记未分类");
        option.value = stored;
        option.dataset.existingCategory = "";
        category.append(option);
      }
      category.value = stored;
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
    const tabs = Array.from(document.querySelectorAll("[data-workspace-tab]"));
    tabs.forEach((button, index) => {
      button.addEventListener("click", () => {
        if (state.tab === button.dataset.workspaceTab) return;
        state.tab = button.dataset.workspaceTab;
        render();
        $("workspaceContent").scrollTop = 0;
      });
      button.addEventListener("keydown", (event) => {
        const targets = {
          ArrowLeft: (index + tabs.length - 1) % tabs.length,
          ArrowRight: (index + 1) % tabs.length,
          Home: 0,
          End: tabs.length - 1
        };
        if (!Object.hasOwn(targets, event.key)) return;
        event.preventDefault();
        const target = tabs[targets[event.key]];
        target.click();
        target.focus();
      });
    });
    window.setInterval(async () => {
      const conversationId = state.conversationId;
      const dialog = $("workspaceDialog");
      if (!dialog.open || document.hidden || state.view !== "resources" || !conversationId || state.request) return;
      const previous = state.data;
      try {
        const data = await fetchWorkspace(conversationId, AbortSignal.timeout(4500));
        if (state.conversationId !== conversationId || state.view !== "resources" || !dialog.open || state.data !== previous
            || state.request) return;
        const unchanged = previous && previous.session.state_revision === data.session.state_revision
          && previous.system?.state_revision === data.system?.state_revision;
        if (!unchanged) {
          state.data = data;
          state.error = null;
          render();
        } else if ($("workspaceStatus").textContent === "同步失败，正在等待下一次更新") renderHeader();
      } catch (_) {
        if (state.conversationId === conversationId && state.view === "resources" && dialog.open && state.data === previous)
          $("workspaceStatus").textContent = "同步失败，正在等待下一次更新";
      }
    }, 5000);
    window.TRPGWorkspace = { open, refresh, setSession, renderSheet };
  }

  init();
})();
