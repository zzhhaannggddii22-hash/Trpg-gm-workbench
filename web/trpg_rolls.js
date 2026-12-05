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

  function detailSection(title, rows) {
    const section = el("section", null, "roll-detail-section");
    section.append(el("h4", title), rows);
    return section;
  }

  function detailRow(rows, label, value, note) {
    const row = el("div", null, "roll-detail-row");
    const term = el("dt", label);
    const definition = el("dd", null, "roll-detail-value");
    definition.append(el("strong", value));
    if (note) definition.append(el("span", note, "roll-detail-note"));
    row.append(term, definition);
    rows.append(row);
    return row;
  }

  function renderDetails(view, label = "查看骰面与结算明细") {
    const sections = el("div", null, "roll-detail-grid");
    if (view.dice?.length) {
      const rows = el("dl", null, "roll-detail-rows");
      for (const die of view.dice) {
        const face = die.raw ?? "—";
        const value = die.final != null && die.final !== die.raw ? face + " → " + die.final : face;
        const name = Number.isInteger(die.sides) ? die.label + " · d" + die.sides : die.label;
        const note = die.removed ? "已移除" : die.used === true ? "采用" : die.used === false ? "未采用" : null;
        const row = detailRow(rows, name, value, note);
        if (die.steps?.length) {
          const steps = el("ol", null, "roll-detail-steps");
          for (const step of die.steps) {
            const text = [step.label, (step.before ?? "—") + " → " + (step.after ?? "—")];
            steps.append(el("li", text.join(" · ")));
          }
          row.lastElementChild.append(steps);
        }
      }
      sections.append(detailSection("骰面", rows));
    }
    if (view.details?.length) {
      const rows = el("dl", null, "roll-detail-rows");
      for (const field of view.details) detailRow(rows, field.label, field.value);
      sections.append(detailSection("计算", rows));
    }
    if (view.resource_changes?.length) {
      const rows = el("dl", null, "roll-detail-rows");
      for (const change of view.resource_changes) {
        const delta = (change.delta > 0 ? "+" : "") + change.delta;
        const balance = change.current_pending ? "当前值待核" :
          change.current == null ? null : "结算后 " + change.current;
        detailRow(rows, change.label, delta, balance);
      }
      sections.append(detailSection("资源结算", rows));
    }
    if (!sections.childElementCount) return null;
    const details = el("details", null, "roll-details");
    details.append(el("summary", label), sections);
    return details;
  }

  function renderCard(view, date) {
    const card = el("article", null, "workspace-event roll-result");
    const head = el("div", null, "workspace-event-head");
    head.append(el("strong", view.action || "系统检定"), el("time", date));
    card.append(head);
    const main = el("div", null, "roll-history-main");
    const result = el("div", null, "roll-history-result");
    const verdict = view.verdict;
    const phase = phases[view.phase];
    const summary = el("div", null, "roll-history-outcome");
    const decision = verdict?.label ?? view.outcome;
    if (decision != null) {
      const badge = el("strong", decision, "roll-history-verdict");
      badge.dataset.tone = verdict?.label === "部分成功" ? "warning" : verdict?.tone || "neutral";
      summary.append(badge);
    } else {
      summary.append(el("span", view.phase === "recorded" || view.phase === "resolved" ? "未记录判定" : phase || "未记录判定"));
    }
    if (verdict?.qualifier && verdict.qualifier !== decision) summary.append(el("span", verdict.qualifier));
    if (view.outcome != null && phase && view.phase !== "resolved" && view.phase !== "recorded") {
      summary.append(el("span", phase));
    }
    result.append(summary);

    const keyValues = el("div", null, "workspace-chips");
    for (const field of view.metrics || []) {
      const label = view.kind === "damage" && field.label === "总值" ? "伤害总值" : field.label;
      keyValues.append(el("span", label + " " + field.value, "workspace-chip"));
    }
    if (keyValues.childElementCount) result.append(keyValues);

    const followup = el("div", null, "roll-history-followup");
    if (view.selected) followup.append(el("p", view.selected));
    else if (view.notice) followup.append(el("p", view.notice));
    const changes = el("ul");
    for (const change of view.resource_changes || []) {
      const amount = (change.delta > 0 && !change.label.startsWith("标记") ? "+" : "") + change.delta;
      const balance = change.current != null ? " · 结算后 " + change.current : "";
      changes.append(el("li", change.label + " " + amount + balance));
    }
    if (changes.childElementCount) followup.append(changes);
    if (view.choices?.length) {
      const choices = el("ul");
      for (const choice of view.choices) choices.append(el("li", choice));
      followup.append(choices);
    }
    if (followup.childElementCount) result.append(followup);
    main.append(result);
    if (view.dice?.length) main.append(window.TrpgRollChat.tray(view.dice));
    card.append(main);
    const details = renderDetails(view, "查看骰面与结算");
    if (details) card.append(details);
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

  window.TrpgRolls = { render, renderDetails, input, request, operationId };
})();
