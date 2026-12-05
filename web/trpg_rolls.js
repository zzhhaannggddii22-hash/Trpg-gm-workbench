(() => {
  const pending = new Map();
  const busy = new Set();
  const notices = new Map();
  const activeCards = new Map();
  const phases = {
    declared: "等待确认", rolled: "等待结算", awaiting_choice: "等待玩家选择",
    resolved: "已结算", pending: "待核", cancelled: "已取消", recorded: "历史记录"
  };

  function el(tag, text, className) {
    const element = document.createElement(tag);
    if (text !== undefined && text !== null) element.textContent = String(text);
    if (className) element.className = className;
    return element;
  }

  function readPending(sessionId) {
    if (pending.has(sessionId)) return pending.get(sessionId);
    try { return JSON.parse(sessionStorage.getItem("trpg-roll:" + sessionId)); }
    catch (_) { return null; }
  }

  function savePending(sessionId, body) {
    pending.set(sessionId, body);
    try {
      if (body) sessionStorage.setItem("trpg-roll:" + sessionId, JSON.stringify(body));
      else sessionStorage.removeItem("trpg-roll:" + sessionId);
    } catch (_) {} // The active page still retains the exact request.
  }

  function operationId() {
    return Array.from(crypto.getRandomValues(new Uint8Array(16)), byte => byte.toString(16).padStart(2, "0")).join("");
  }

  async function request(path, headers, body) {
    const response = await fetch(path, {
      method: body === undefined ? "GET" : "POST",
      headers: { ...headers(), "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
      cache: "no-store"
    });
    const result = await response.json();
    if (response.ok) return result;
    const error = new Error(typeof result.detail === "string" ? result.detail : "请求未完成。");
    error.status = response.status;
    throw error;
  }

  function renderCard(view, date) {
    const card = el("article", null, "workspace-event roll-result");
    const head = el("div", null, "workspace-event-head");
    head.append(el("strong", view.action || "系统检定"), el("time", date));
    card.append(head);
    const keyValues = el("div", null, "workspace-chips");
    for (const field of view.metrics || []) keyValues.append(el("span", field.label + " " + field.value, "workspace-chip"));
    const summary = el("p");
    const phase = phases[view.phase];
    summary.append(el("strong", view.outcome ?? phase ?? "检定记录"));
    if (view.outcome != null && phase && view.phase !== "resolved" && view.phase !== "recorded") {
      summary.append(el("span", " · " + phase));
    }
    card.append(summary);
    if (keyValues.childElementCount) card.append(keyValues);
    if (view.notice) card.append(el("p", view.notice));
    if (view.choices?.length) {
      const choices = el("ul");
      for (const choice of view.choices) choices.append(el("li", choice));
      card.append(choices);
    }
    const detail = el("details", null, "roll-details");
    const lines = el("ul");
    for (const die of view.dice || []) {
      const change = die.removed ? "（已移除）" : die.final != null && die.final !== die.raw ? " → " + die.final : "";
      const row = el("li", die.label + " " + (die.raw ?? "—") + change);
      if (die.steps?.length) {
        const steps = el("ul");
        for (const step of die.steps) {
          steps.append(el("li", step.label + " " + (step.before ?? "—") + " → " + (step.after ?? "—")));
        }
        row.append(steps);
      }
      lines.append(row);
    }
    for (const field of view.details || []) lines.append(el("li", field.label + " " + field.value));
    for (const change of view.resource_changes || []) {
      const balance = change.current_pending ? "（当前待核）" : change.current == null ? "" : "（结算后 " + change.current + "）";
      lines.append(el("li", change.label + " " + (change.delta > 0 ? "+" : "") + change.delta + balance));
    }
    if (lines.childElementCount) {
      detail.append(el("summary", "查看骰面与结算"), lines);
      card.append(detail);
    }
    return card;
  }

  function input(label, props) {
    const field = Object.assign(el("input"), props);
    const wrapper = el("label");
    wrapper.append(el("span", label), field);
    return { field, wrapper };
  }

  function renderPlayerCard(container, base, { headers, isCurrent, refresh }, data, fields, quickRoll) {
    const { id } = data.session;
    const endpoint = base + "/rolls/player";
    const section = el("section", null, "workspace-card roll-controls");
    const controls = el("div", null, "roll-player-actions");
    const current = el("div");
    const notice = el("p", null, "workspace-card-copy");
    notice.setAttribute("role", "status");
    const newRoll = el("button", "生成玩家检定卡");
    const damage = el("button", "试玩敌方攻击与护甲");
    controls.append(newRoll, damage);
    section.append(controls, current, notice);
    container.append(section);
    let inFlight = false;
    let card = activeCards.get(id) ?? null;
    function draw() {
      const locked = inFlight || Boolean(card?.choices.length);
      newRoll.disabled = damage.disabled = locked;
      quickRoll.disabled = locked || busy.has(id);
      const options = (card?.choices || []).map(option => {
        const button = el("button", option.label, "primary");
        button.disabled = inFlight;
        button.onclick = () => change("/" + encodeURIComponent(card.id) + "/choose", {
          revision: card.revision, choice: option.id,
        });
        return button;
      });
      current.replaceChildren();
      if (card) {
        const playerCard = renderCard(card.view);
        if (options.length) {
          const actions = el("div", null, "roll-player-actions");
          actions.append(...options);
          playerCard.append(actions);
        }
        current.append(playerCard);
      }
    }
    async function change(path, body) {
      if (inFlight) return;
      inFlight = true;
      draw();
      notice.textContent = "正在结算…";
      try {
        card = await request(endpoint + path, headers, body);
        activeCards.set(id, card);
        notice.textContent = "";
      } catch (error) {
        notice.textContent = error.message;
        try {
          card = await request(endpoint + "/current", headers);
          activeCards.set(id, card);
        } catch (_) {}
      } finally {
        inFlight = false;
        draw();
      }
      if (isCurrent() && card?.choices.length === 0) await refresh();
    }
    newRoll.onclick = () => {
      for (const field of Object.values(fields)) if (!field.field.reportValidity()) return;
      change("/offer", {
        operation_id: operationId(), expected_state_revision: card?.revision ?? data.system.state_revision,
        action: fields.action.field.value,
        input: { trait: fields.trait.field.value, modifier: fields.modifier.field.valueAsNumber,
                 difficulty: fields.difficulty.field.valueAsNumber, show_difficulty: fields.visible.field.checked },
      });
    };
    damage.onclick = () => change("/damage-example", {
      operation_id: operationId(), expected_state_revision: card?.revision ?? data.system.state_revision,
    });
    draw();
    request(endpoint + "/current", headers).then(latest => {
      if (!inFlight && isCurrent() && section.isConnected && (latest?.revision ?? 0) >= (card?.revision ?? 0)) {
        card = latest;
        activeCards.set(id, card);
        draw();
      }
    }).catch(() => {});
  }

  function renderControls(container, data, { headers, refresh, isCurrent }) {
    const { id, mode } = data.session;
    if (mode !== "sandbox" && mode !== "daggerheart_test") return;
    const base = "/api/gm/sessions/" + encodeURIComponent(id);
    const panel = el("section", null, "workspace-card roll-controls");
    const notice = el("p", notices.get(id), "workspace-card-copy");
    notice.setAttribute("role", "status");
    const button = el("button", mode === "sandbox" ? "启用匕首心检定测试桌" : "发起检定");
    button.disabled = busy.has(id);
    const form = el("form", null, "roll-form");
    const prior = readPending(id);
    const action = input("行动", { required: true, maxLength: 160, value: prior?.action || "" });
    const trait = input("属性", { required: true, maxLength: 160, value: prior?.input.trait || "敏捷" });
    const modifier = input("修正", { type: "number", min: -99, max: 99, required: true, value: prior?.input.modifier ?? 0 });
    const difficulty = input("难度", { type: "number", min: 0, max: 999, required: true, value: prior?.input.difficulty ?? 12 });
    const visible = input("公开难度", { type: "checkbox", checked: prior?.input.show_difficulty ?? false });
    const fields = el("fieldset", null, "roll-fields");
    fields.append(action.wrapper, trait.wrapper, modifier.wrapper, difficulty.wrapper, visible.wrapper);
    const setNotice = (text) => {
      notices.set(id, text);
      notice.textContent = text;
    };
    async function run(body) {
      if (busy.has(id)) return;
      busy.add(id);
      button.disabled = true;
      fields.disabled = true;
      setNotice(body ? "正在请求服务端 · 收据 " + body.operation_id : "正在请求服务端…");
      let refreshView = false;
      try {
        const result = body
          ? await request(base + "/rolls", headers, body)
          : await request(base + "/systems/daggerheart/test-bind", headers, {});
        savePending(id, null);
        setNotice(body ? "已结算 · 收据 " + result.operation_id : "");
        refreshView = true;
      } catch (error) {
        setNotice(error.message);
        if (body) {
          try {
            const receipt = await request(base + "/rolls/" + encodeURIComponent(body.operation_id), headers);
            if (receipt.status === "completed") {
              savePending(id, null);
              setNotice("已结算 · 收据 " + body.operation_id);
              refreshView = true;
            } else if (receipt.status === "indeterminate") {
              savePending(id, null);
              setNotice("检定待核，请保留收据 " + body.operation_id + "，先核对状态再继续。");
              refreshView = true;
            } else {
              setNotice("检定收据处理中 · " + body.operation_id);
            }
          } catch (lookupError) {
            if (lookupError.status === 404 && (error.status === 422 || error.message === "stale Daggerheart state revision")) {
              savePending(id, null);
              if (error.status === 409) {
                setNotice("桌面状态已更新，请核对最新结果和修正后再发起。");
                refreshView = true;
              }
            }
          }
        }
      } finally {
        busy.delete(id);
        button.disabled = false;
        fields.disabled = Boolean(readPending(id));
        if (body) button.textContent = fields.disabled ? "查询或重试同一检定" : "发起检定";
      }
      if (refreshView && isCurrent()) await refresh();
    }
    if (mode === "sandbox") {
      button.type = "button";
      button.addEventListener("click", () => run());
      panel.append(button, notice);
    } else {
      panel.append(el("strong", "GM 发起检定 · 匕首心测试桌"), form, notice);
      fields.disabled = Boolean(prior);
      button.type = "submit";
      if (prior) button.textContent = "查询或重试同一检定";
      form.append(fields, button);
      form.addEventListener("submit", (event) => {
        event.preventDefault();
        if (busy.has(id)) return;
        const body = readPending(id) || {
          operation_id: operationId(),
          expected_state_revision: data.system.state_revision,
          action: action.field.value,
          input: { trait: trait.field.value, modifier: modifier.field.valueAsNumber,
                   difficulty: difficulty.field.valueAsNumber, show_difficulty: visible.field.checked }
        };
        savePending(id, body);
        run(body);
      });
    }
    container.append(panel);
    if (mode === "daggerheart_test") {
      renderPlayerCard(container, base, { headers, refresh, isCurrent }, data, { action, trait, modifier, difficulty, visible }, button);
    }
  }

  function render(container, data, options) {
    renderControls(container, data, options);
    const rolls = data.rolls || [];
    if (!rolls.length) {
      container.append(el("p", "当前没有结构化检定结果", "workspace-empty"));
      return;
    }
    const list = el("div", null, "workspace-timeline");
    for (const roll of rolls) {
      const card = roll.card || {};
      const view = roll.view || {
        action: card.action || card.headline || roll.operation, phase: "recorded",
        outcome: card.result ?? card.outcome ?? card.summary
      };
      list.append(renderCard(view, options.formatDate(roll.created_at)));
    }
    container.append(list);
  }

  window.TrpgRolls = { render, renderCard };
})();
