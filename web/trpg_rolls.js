(() => {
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

  function render(container, data, options) {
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

  window.TrpgRolls = { render, renderCard, input, request, operationId };
})();
