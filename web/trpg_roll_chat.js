(() => {
  const { input, operationId, renderDetails, request } = window.TrpgRolls;
  const reveals = new Set();
  const expanded = new Map();
  const verdictIcons = { success: "✓", failure: "×", critical: "✦" };
  const trianglePreview = {
    action: "请求机构协助",
    phase: "awaiting_choice",
    verdict: { tone: "success", label: "成功", qualifier: "自然三重升华" },
    metrics: [{ label: "Chaos", value: 0 }],
    dice: [3, 3, 1, 2, 4, 3].map((raw, index) => ({ label: "骰位 " + (index + 1), raw, sides: 4 })),
  };

  function el(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text != null) element.textContent = text;
    return element;
  }

  function button(text, action, primary = false) {
    const control = el("button", primary ? "primary" : "ghost", text);
    control.type = "button";
    control.addEventListener("click", action);
    return control;
  }

  function tray(dice, rolling = false) {
    const list = el("ul", "chat-dice-tray");
    list.setAttribute("aria-label", "骰盘");
    for (const die of dice) {
      const item = el("li", "chat-die");
      item.dataset.tone = ["hope", "fear"].includes(die.tone) ? die.tone : "neutral";
      item.classList.toggle("die-used", die.used === true);
      item.classList.toggle("die-faded", die.used === false || die.removed === true);
      const shape = el("span", "chat-die-shape");
      const value = rolling ? "·" : die.removed ? die.raw : die.final ?? die.raw;
      shape.append(el("b", "", value ?? "—"));
      const label = [die.label, Number.isInteger(die.sides) ? "d" + die.sides : null].filter(Boolean).join(" · ");
      item.append(shape, el("span", "chat-die-label", label));
      if (die.used === true) item.append(el("span", "chat-die-mark", "采用"));
      if (die.removed) item.append(el("span", "chat-die-mark", "已移除"));
      if (rolling) shape.setAttribute("aria-hidden", "true");
      list.append(item);
    }
    return list;
  }

  function renderCheck(view, reveal) {
    const card = el("section", "chat-check");
    card.classList.toggle("chat-check-reveal", reveal);
    const header = el("header", "chat-check-head");
    header.append(el("h3", "", view.action));
    const trait = view.details?.find(field => field.label === "属性")?.value;
    if (trait) header.append(el("span", "chat-check-trait", trait + "检定"));
    card.append(header);

    const metrics = view.metrics || [];
    const tone = view.verdict?.tone;
    const state = Object.hasOwn(verdictIcons, tone) ? tone : "neutral";
    card.dataset.verdict = state;
    const outcome = view.verdict?.label ?? (view.phase === "declared" ? "待投掷" : view.outcome);
    const status = el("div", "chat-check-status-row");
    if (outcome != null) {
      const result = el("div", "chat-check-result");
      if (state !== "neutral") {
        const icon = el("span", "chat-check-icon", verdictIcons[state]);
        icon.setAttribute("aria-hidden", "true");
        result.append(icon);
      }
      const copy = el("div", "chat-check-result-copy");
      copy.append(el("strong", "chat-check-verdict", outcome));
      if (view.verdict?.qualifier) copy.append(el("span", "chat-check-qualifier", view.verdict.qualifier));
      result.append(copy);
      status.append(result);
    }
    const number = metrics.find(field => field.label === "总值" || field.label === "攻击总值");
    const difficulty = metrics.find(field => field.label === "难度");
    if (number) {
      const score = el("div", "chat-check-score");
      const label = view.kind === "damage" ? "伤害" : number.label;
      score.append(el("span", "chat-check-metric-name", label), el("strong", "chat-check-total", number.value));
      if (difficulty) score.append(el("span", "chat-check-difficulty", "难度 " + difficulty.value));
      status.append(score);
    } else if (difficulty) {
      status.append(el("span", "chat-check-difficulty", "难度 " + difficulty.value));
    }
    if (status.childElementCount) card.append(status);
    if (view.dice?.length) card.append(tray(view.dice));

    const formula = view.details?.find(field => field.label === "公式")?.value;
    const summary = [
      formula != null ? "公式 " + formula : null,
      ...metrics.filter(field => field !== number && field !== difficulty).map(field => field.label + " " + field.value),
    ].filter(Boolean);
    if (summary.length) card.append(el("p", "chat-check-formula", summary.join(" ／ ")));
    if (view.resource_changes?.length) {
      const resources = el("ul", "chat-check-resources");
      for (const change of view.resource_changes) {
        const delta = (change.delta > 0 ? "+" : "") + change.delta;
        resources.append(el("li", "", change.label + " " + delta));
      }
      card.append(resources);
    }
    const details = renderDetails(view);
    if (details) card.append(details);
    return card;
  }

  function renderResources(entries) {
    const card = el("section", "chat-resource-card");
    const changes = el("ul");
    for (const change of entries) {
      const row = el("li");
      const label = [change.owner, change.label].filter(Boolean).join(" · ");
      const delta = el("strong", "chat-resource-delta", (change.delta > 0 ? "+" : "−") + Math.abs(change.delta));
      delta.dataset.tone = change.tone;
      row.append(el("span", "", label), el("span", "chat-resource-value", change.before + " → " + change.after), delta);
      changes.append(row);
    }
    card.append(el("h3", "", "资源变化"), changes);
    return card;
  }

  function create(conversationId, checks, {
    headers, refresh, isCurrent, scroll, showError, reportRoll, confirmCheck, liveCheck, pending, testMode,
    reissueCheck, resourceCards = [],
  }) {
    const sessionPath = checks && "/api/gm/sessions/" + encodeURIComponent(checks.id);
    const playerPath = sessionPath && sessionPath + "/rolls/player";
    const messages = new Map();
    const timeline = checks?.cards ?? [];
    const resourcesById = new Map(resourceCards.map(item => [item.id, item.changes]));
    const mountedResources = new Set();
    let busy = false;

    function render(entry) {
      const wrapper = el("article", "msg chat-roll-message");
      wrapper.dataset.rollId = entry.id;
      messages.set(entry.id, { wrapper, entry });
      const reveal = reveals.delete(entry.id);
      wrapper.append(el("div", "who", "检定"));
      for (const [view, eventId] of [[entry.view, entry.view_event_id], [entry.damage, entry.damage_event_id]]) {
        if (!view) continue;
        const changes = resourcesById.get(eventId);
        if (changes) {
          const check = renderCheck({ ...view, resource_changes: [] }, reveal);
          check.append(renderResources(changes));
          wrapper.append(check);
          mountedResources.add(eventId);
        } else {
          wrapper.append(renderCheck(view, reveal));
        }
      }
      return wrapper;
    }

    async function mutate(path, body, notice, applyResult) {
      if (busy) return;
      busy = true;
      notice.textContent = "正在结算…";
      try {
        const updated = await request(path, headers, body);
        if (isCurrent()) {
          if (applyResult) {
            applyResult(updated);
            return;
          }
          if (path.endsWith("/damage-example")) reveals.add(updated.id);
          await refresh();
          if (document.body.dataset.conversationId === conversationId) scroll();
        }
      } catch (error) {
        if (isCurrent()) {
          await refresh().catch(() => {});
          if (document.body.dataset.conversationId === conversationId) showError(error.message);
        }
      } finally {
        busy = false;
        notice.textContent = "";
      }
    }

    function mountChoices() {
      if (checks?.mode !== "daggerheart_test" || !timeline.length) return;
      const latest = timeline[timeline.length - 1];
      if (latest.revision !== checks.state_revision ||
          (latest.view?.phase !== "declared" && latest.damage?.phase !== "rolled")) return;
      request(playerPath + "/current", headers).then(current => {
        if (!isCurrent() || !current?.choices?.length) return;
        const match = messages.get(current.id);
        if (!match?.wrapper.isConnected || match.entry.revision !== current.revision) return;
        const target = match.wrapper.lastElementChild;
        const controls = el("div", "chat-check-actions");
        const notice = el("span", "chat-check-status");
        notice.setAttribute("role", "status");
        const buttons = current.choices.map(choice => button(choice.label, async () => {
          if (busy) return;
          for (const item of buttons) item.disabled = true;
          let rolling;
          if (choice.id === "roll") {
            rolling = tray([{ label: "希望骰", sides: 12, tone: "hope" }, { label: "恐惧骰", sides: 12, tone: "fear" }], true);
            rolling.classList.add("chat-dice-rolling");
            target.insertBefore(rolling, controls);
          }
          await mutate(playerPath + "/" + encodeURIComponent(current.id) + "/choose", {
            revision: current.revision, choice: choice.id,
          }, notice, updated => {
            target.replaceWith(renderCheck(updated.view, choice.id === "roll"));
            checks.state_revision = updated.revision;
            match.entry.narration = updated.narration;
            mountNarration();
            scroll();
          });
          rolling?.remove();
          for (const item of buttons) item.disabled = false;
        }, choice.id !== "accept_damage"));
        controls.append(...buttons, notice);
        target.append(controls);
        scroll();
      }).catch(() => {});
    }

    function mountNarration() {
      for (const { wrapper, entry } of messages.values()) {
        if (!entry.narration || entry.narration === "completed" || wrapper.dataset.hasNarration) continue;
        wrapper.dataset.hasNarration = "true";
        const block = el("div", "msg assistant roll-narration");
        block.append(el("div", "who", "GM"));
        const text = el("div", "bubble", entry.narration === "processing" ? "准备续叙…" : "GM 续叙未完成。");
        block.append(text);
        wrapper.after(block);
        if (entry.narration !== "processing") continue;
        const path = playerPath + "/" + encodeURIComponent(entry.id) + "/narration";
        async function poll() {
          if (!isCurrent() || !block.isConnected) return;
          try {
            const progress = await request(path, headers);
            if (!isCurrent()) return;
            if (progress.status === "completed") {
              text.textContent = progress.text;
              return;
            }
            if (progress.status !== "processing") {
              text.textContent = "GM 续叙未完成。";
              return;
            }
            if (progress.text) text.textContent = progress.text;
            scroll();
          } catch (_) {}
          setTimeout(poll, 450);
        }
        poll();
      }
    }

    function mountControls(host, toggle) {
      const pendingRoll = pending?.wait === "roll";
      const testTable = testMode && checks?.mode === "daggerheart_test";
      const available = pendingRoll || testTable || checks?.mode === "campaign";
      toggle.hidden = !available;
      host.replaceChildren();
      host.hidden = !available || !expanded.get(conversationId);
      toggle.setAttribute("aria-expanded", String(!host.hidden));
      toggle.onclick = () => {
        host.hidden = !host.hidden;
        expanded.set(conversationId, !host.hidden);
        toggle.setAttribute("aria-expanded", String(!host.hidden));
        if (!host.hidden) host.querySelector("input,button")?.focus();
      };
      if (!available) return;
      if (pendingRoll || !testTable) {
        if (pendingRoll && liveCheck) {
          mountLiveCheck(host);
          return;
        }
        const result = input("骰面与修正", { required: true, maxLength: 320, placeholder: "按 GM 要求填写骰面和修正" });
        const form = el("form", "roll-report");
        const submit = el("button", "primary", "回报");
        submit.type = "submit";
        form.append(result.wrapper, submit);
        form.addEventListener("submit", async event => {
          event.preventDefault();
          const value = result.field.value.trim();
          if (!value || submit.disabled || !isCurrent()) return;
          submit.disabled = true;
          expanded.delete(conversationId);
          try {
            const name = pending?.roll_name ? "「" + pending.roll_name + "」" : "";
            if (!await reportRoll(name + "检定结果：" + value) && isCurrent()) expanded.set(conversationId, true);
          } finally {
            submit.disabled = false;
          }
        });
        host.append(form);
        if (!pendingRoll && reissueCheck) {
          const actions = el("div", "roll-form-actions roll-reissue");
          const reissue = button("请 GM 重新发起检定", async () => {
            reissue.disabled = true;
            try { await reissueCheck(); }
            finally { reissue.disabled = false; }
          });
          actions.append(reissue);
          host.append(actions);
        }
        return;
      }
      const notice = el("span", "chat-check-status");
      notice.setAttribute("role", "status");
      const action = input("行动", { required: true, maxLength: 160, placeholder: "例如 翻过矮墙" });
      const trait = input("属性", { required: true, maxLength: 160, value: "敏捷" });
      const modifier = input("修正", { type: "number", min: -99, max: 99, value: 1, required: true });
      const difficulty = input("难度", { type: "number", min: 0, max: 999, value: 12, required: true });
      const visible = input("公开难度", { type: "checkbox" });
      const form = el("form", "roll-form");
      const fields = el("fieldset", "roll-fields");
      const actions = el("div", "roll-form-actions");
      const submit = el("button", "primary", "检定");
      submit.type = "submit";
      actions.append(visible.wrapper, submit, notice);
      action.wrapper.className = "roll-action-field";
      fields.append(action.wrapper, trait.wrapper, modifier.wrapper, difficulty.wrapper);
      form.append(fields, actions);
      form.addEventListener("submit", async event => {
        event.preventDefault();
        if (busy) return;
        const body = {
          operation_id: operationId(), expected_state_revision: checks.state_revision,
          action: action.field.value,
          input: { trait: trait.field.value, modifier: modifier.field.valueAsNumber,
                   difficulty: difficulty.field.valueAsNumber, show_difficulty: visible.field.checked },
        };
        expanded.set(conversationId, false);
        await mutate(playerPath + "/offer", body, notice);
      });
      host.append(form);
    }

    function mountLiveCheck(host) {
      if (liveCheck.warning) {
        host.append(el("p", "roll-hint", liveCheck.warning));
        return;
      }
      if (liveCheck.message_id) {
        host.append(button("继续 GM 裁定", () => confirmCheck(liveCheck), true));
        return;
      }
      const adapter = { daggerheart: mountDaggerheartCheck, triangle_agency: mountTriangleCheck,
        blades_in_the_dark: mountBladesCheck, mothership: mountMothershipCheck }[liveCheck.system_id];
      if (adapter) adapter(host);
      else host.append(el("p", "roll-hint", "当前界面尚未适配该系统的自动检定。"));
    }

    function mountTriangleCheck(host) {
      const form = el("form", "roll-form live-roll-form staged-roll-form");
      const options = el("div", "live-roll-options");
      form.append(el("strong", "", liveCheck.character + " · " + liveCheck.quality),
        el("div", "", liveCheck.effect), el("p", "roll-hint", liveCheck.causality_chain));
      const adjustments = [];
      const recovery = [];
      let reward;
      let additional;
      if (liveCheck.stage === "settle") {
        const dice = liveCheck.dice.map(die => ({
          label: "骰位 " + die.slot, raw: die.raw_value, final: die.current_value, sides: 4,
          removed: die.status === "REMOVED",
        }));
        form.append(tray(dice));
        if (Object.keys(liveCheck.rewards).length) {
          options.append(el("strong", "", "自然三重升华 · 请选择奖励"));
          reward = el("select");
          reward.setAttribute("aria-label", "三重升华奖励");
          reward.append(new Option("请选择", ""));
          for (const [key, label] of Object.entries(liveCheck.rewards)) reward.append(new Option(label, key));
          reward.required = true;
          options.append(reward);
          additional = input("追加的 3", { type: "number", value: 0, min: 0, step: 1 });
          options.append(additional.wrapper);
          for (const item of liveCheck.recoverable) {
            const field = input("恢复 " + item.label + " QA", { type: "number", value: 0, min: 0, max: item.max, step: 1 });
            options.append(field.wrapper);
            recovery.push([item.key, field]);
          }
          const update = () => {
            additional.wrapper.hidden = additional.field.disabled = reward.value !== "all_hands";
            for (const [, field] of recovery) field.wrapper.hidden = field.field.disabled = reward.value !== "circle_back";
          };
          reward.addEventListener("change", update);
          update();
        } else {
          options.append(el("strong", "", liveCheck.quality + " QA · 可用 " + liveCheck.qa));
          for (const die of liveCheck.dice) {
            if (die.status === "REMOVED" || !liveCheck.qa) continue;
            const select = el("select");
            const label = el("label", "", "骰位 " + die.slot + " · " + die.current_value);
            select.append(new Option("保留", ""));
            const faces = die.current_value === 3 ? [1, 2, 4] : [3];
            for (const face of faces) select.append(new Option("改为 " + face + " · 1 QA", face));
            label.append(select);
            options.append(label);
            adjustments.push([die.slot, select]);
          }
        }
      }
      const submit = el("button", "primary", liveCheck.stage === "roll" ? "掷 6d4" : "确认结算");
      submit.type = "submit";
      const warning = el("p", "roll-hint live-roll-warning");
      warning.setAttribute("role", "alert");
      const actions = el("div", "roll-form-actions");
      actions.append(warning, submit);
      if (options.childElementCount) form.append(options);
      form.append(actions);
      form.addEventListener("submit", async event => {
        event.preventDefault();
        if (!isCurrent() || submit.disabled) return;
        submit.disabled = true;
        warning.textContent = "";
        const choices = {};
        if (reward) {
          choices.reward = reward.value;
          if (reward.value === "all_hands") choices.additional_threes = additional.field.valueAsNumber;
          if (reward.value === "circle_back") choices.recover = Object.fromEntries(
            recovery.filter(([, field]) => field.field.valueAsNumber > 0)
              .map(([key, field]) => [key, field.field.valueAsNumber]));
        } else if (adjustments.length) {
          choices.adjustments = adjustments.filter(([, select]) => select.value)
            .map(([slot, select]) => ({ slot, face: Number(select.value) }));
        }
        try {
          await confirmCheck({ decision_id: liveCheck.decision_id, state_revision: liveCheck.state_revision,
            stage: liveCheck.stage, input: choices });
        } catch (error) {
          warning.textContent = error.message;
        } finally {
          submit.disabled = false;
        }
      });
      host.append(form);
    }

    function mountMothershipCheck(host) {
      const form = el("form", "roll-form live-roll-form staged-roll-form");
      const panic = liveCheck.mechanic === "panic";
      const edge = { advantage: "优势", disadvantage: "劣势" }[liveCheck.edge];
      const dice = panic ? "1d20" : (edge ? "2d100" : "1d100");
      const threshold = (panic ? "压力 " : "目标 ") + liveCheck.threshold;
      const skill = liveCheck.skill ? liveCheck.skill + " +" + liveCheck.modifier : null;
      form.append(el("strong", "", liveCheck.character + " · " + liveCheck.trait),
        el("p", "roll-hint", [threshold, skill, edge, liveCheck.repair ? "修理" : null].filter(Boolean).join(" · ")));
      const submit = el("button", "primary", "掷 " + dice);
      submit.type = "submit";
      const warning = el("p", "roll-hint live-roll-warning");
      warning.setAttribute("role", "alert");
      const actions = el("div", "roll-form-actions");
      actions.append(warning, submit);
      form.append(actions);
      form.addEventListener("submit", async event => {
        event.preventDefault();
        if (!isCurrent() || submit.disabled) return;
        submit.disabled = true;
        warning.textContent = "";
        try {
          await confirmCheck({ decision_id: liveCheck.decision_id, state_revision: liveCheck.state_revision });
        } catch (error) {
          warning.textContent = error.message;
        } finally {
          submit.disabled = false;
        }
      });
      host.append(form);
    }

    function mountBladesCheck(host) {
      const form = el("form", "roll-form live-roll-form staged-roll-form");
      const rolling = liveCheck.stage === "roll";
      const options = el("div", "live-roll-options");
      form.append(el("strong", "", liveCheck.character + " · " + liveCheck.action_name),
        el("div", "", liveCheck.intended_effect),
        el("p", "roll-hint", [liveCheck.position, liveCheck.effect + "效果",
          liveCheck.pool ? liveCheck.pool + "d6" : "0d · 两骰取低"].filter(Boolean).join(" · ")));
      if (!rolling) {
        form.append(tray(liveCheck.faces.map((face, index) => ({
          label: "骰位 " + (index + 1), raw: face, sides: 6,
          removed: !liveCheck.usable_slots.includes(index + 1),
        }))));
      }
      const slots = liveCheck.threats.map((threat, index) => {
        const label = threat.name + (threat.severe ? " · 严峻" : "");
        options.append(el("strong", "", label), el("div", "", threat.full));
        if (!threat.severe) options.append(el("p", "roll-hint", "减轻后果 · " + threat.reduced));
        if (rolling) return null;
        const select = el("select");
        select.required = true;
        select.setAttribute("aria-label", label + "骰位");
        select.append(new Option("选择骰位", ""));
        for (const slot of liveCheck.usable_slots) {
          select.append(new Option("骰位 " + slot + " · " + liveCheck.faces[slot - 1], slot));
        }
        if (liveCheck.usable_slots.length === 1 && index === 0) select.value = String(liveCheck.usable_slots[0]);
        options.append(select);
        return select;
      });
      let blade;
      let spend;
      if (rolling && liveCheck.can_spend_blade) {
        spend = input("花费一枚刀锋 · +1d", { type: "checkbox" });
        options.append(spend.wrapper);
      } else if (!rolling && liveCheck.earned_blade) {
        blade = el("select");
        blade.required = true;
        blade.setAttribute("aria-label", "刀锋用途");
        blade.append(new Option("选择刀锋用途", ""), new Option("保留刀锋", "bank"), new Option("立即提高效果", "effect"));
        options.append(blade);
      }
      const submit = el("button", "primary", rolling ? "掷骰" : "确认结算");
      submit.type = "submit";
      const warning = el("p", "roll-hint live-roll-warning");
      warning.setAttribute("role", "alert");
      const actions = el("div", "roll-form-actions");
      actions.append(warning, submit);
      if (options.childElementCount) form.append(options);
      form.append(actions);
      form.addEventListener("submit", async event => {
        event.preventDefault();
        if (!isCurrent() || submit.disabled) return;
        warning.textContent = "";
        const choices = {};
        if (rolling) {
          if (spend?.field.checked) choices.spend_blade = true;
        } else {
          choices.slots = slots.map(select => Number(select.value));
          if (new Set(choices.slots).size !== choices.slots.length) {
            warning.textContent = "请为每项威胁选择一枚不同的骰。";
            return;
          }
          if (blade) choices.blade = blade.value;
        }
        submit.disabled = true;
        try {
          await confirmCheck({ decision_id: liveCheck.decision_id, state_revision: liveCheck.state_revision,
            stage: liveCheck.stage, input: choices });
        } catch (error) {
          warning.textContent = error.message;
        } finally {
          submit.disabled = false;
        }
      });
      host.append(form);
    }

    function mountDaggerheartCheck(host) {
      const form = el("form", "roll-form live-roll-form");
      const info = el("strong", "", [liveCheck.character,
        liveCheck.trait + " " + (liveCheck.modifier >= 0 ? "+" : "") + liveCheck.modifier,
        liveCheck.difficulty == null ? null : "难度 " + liveCheck.difficulty].filter(Boolean).join(" · "));
      const extra = el("details");
      extra.append(el("summary", "", "经历、能力与备注"));
      const grid = el("div", "live-roll-options");
      const selector = (label, choices, describe) => {
        if (!choices.length) return [];
        grid.append(el("strong", "", label));
        return choices.map(choice => {
          const option = input(describe(choice), { type: "checkbox", value: choice.name });
          option.wrapper.className = "live-roll-choice";
          grid.append(option.wrapper);
          return option.field;
        });
      };
      const balances = liveCheck.resources;
      const signed = value => (value >= 0 ? "+" : "") + value;
      const experiences = selector("经历 · 希望 " + balances.hope, liveCheck.experiences,
        item => item.name + " " + signed(item.value) + " · 花费 1 希望");
      const abilities = selector("能力 · 压力 " + balances.stress + " / " + balances.stress_max, liveCheck.abilities,
        item => item.name + " " + signed(item.modifier) + " · " + (item.resource === "hope" ? "花费 " + item.cost + " 希望" : "标记 " + item.cost + " 压力"));
      const modifier = input("额外修正", { type: "number", value: 0, min: -20, max: 20, step: 1 });
      const note = input("备注", { maxLength: 500, placeholder: "例如发动能力的方式，或额外修正的依据" });
      grid.append(modifier.wrapper, note.wrapper);
      extra.append(grid);
      const submit = el("button", "primary", "掷骰");
      submit.type = "submit";
      const warning = el("p", "roll-hint live-roll-warning");
      warning.setAttribute("role", "alert");
      const actions = el("div", "roll-form-actions");
      actions.append(warning, submit);
      form.append(info, extra, actions);
      form.addEventListener("submit", async event => {
        event.preventDefault();
        if (!isCurrent() || submit.disabled) return;
        const selected = fields => fields.filter(field => field.checked).map(field => field.value);
        submit.disabled = true;
        warning.textContent = "";
        try {
          await confirmCheck({
            decision_id: liveCheck.decision_id, state_revision: liveCheck.state_revision, note: note.field.value,
            input: { experiences: selected(experiences), abilities: selected(abilities), modifier: modifier.field.valueAsNumber || 0 },
          });
        } catch (error) {
          warning.textContent = error.message;
        } finally {
          submit.disabled = false;
        }
      });
      host.append(form);
    }

    function mountPreview(host, system, openComposer, close) {
      host.replaceChildren();
      if (!testMode || !checks) return;
      if (system === "triangle_agency") {
        const preview = el("div", "chat-roll-message");
        preview.append(renderCheck(trianglePreview, false));
        host.append(el("p", "roll-hint", "样例 · 预览六枚骰子、Chaos 和自然三重升华。"), preview);
        return;
      }
      const controls = el("div", "chat-check-actions");
      const notice = el("span", "chat-check-status");
      notice.setAttribute("role", "status");
      if (checks.mode === "sandbox") {
        controls.append(button("启用匕首心测试桌", () =>
          mutate(sessionPath + "/systems/daggerheart/test-bind", {}, notice), true));
      } else if (checks.mode === "daggerheart_test") {
        controls.append(button("行动检定", () => { close(); openComposer(); }, true));
        controls.append(button("试玩敌方攻击", () => {
          if (busy) return;
          close();
          return mutate(playerPath + "/damage-example", {
            operation_id: operationId(), expected_state_revision: checks.state_revision,
          }, notice);
        }));
      }
      controls.append(notice);
      host.append(controls);
    }

    return { render, mountedResources, mountChoices, mountControls, mountNarration, mountPreview };
  }

  window.TrpgRollChat = { create, renderResources };
})();
