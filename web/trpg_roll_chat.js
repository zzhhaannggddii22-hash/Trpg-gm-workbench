(() => {
  const { input, operationId, renderDetails, request } = window.TrpgRolls;
  const reveals = new Set();
  const expanded = new Map();
  const verdictIcons = { success: "✓", failure: "×", critical: "✦", fumble: "×", warning: "!" };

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

  function triangleDie(slot, raw, final, removed = false) {
    return { label: "骰位 " + slot, sides: 4, raw, final, removed,
      tone: (final ?? raw) === 3 ? "three" : "miss" };
  }

  function triangleVerdict(count, natural) {
    if (natural) return { tone: "critical", label: "三重升华" };
    if (count === 3) return { tone: "success", label: "成功", qualifier: "稳定 · 0 混沌" };
    return count ? { tone: "success", label: "成功" } : { tone: "failure", label: "失败" };
  }

  function bladesVerdict(faces, rating) {
    const face = rating ? Math.max(...faces) : Math.min(...faces);
    if (rating && faces.filter(value => value === 6).length >= 2) {
      return { tone: "critical", label: "大成功", qualifier: "多枚 6 · 效果提升" };
    }
    if (face === 6) return { tone: "success", label: "成功" };
    if (face >= 4) return { tone: "success", label: "部分成功", qualifier: "行动有后果" };
    return { tone: "failure", label: "失败" };
  }

  function bladesDice(faces, used) {
    return faces.map((face, index) => ({
      label: "骰位 " + (index + 1), raw: face, sides: 6, used: used.includes(index + 1),
    }));
  }

  function tray(dice, rolling = false) {
    const list = el("ul", "chat-dice-tray");
    list.setAttribute("aria-label", "骰盘");
    for (const die of dice) {
      const item = el("li", "chat-die");
      if (Number.isInteger(die.sides)) item.dataset.sides = die.sides;
      item.dataset.tone = ["hope", "fear", "three", "miss"].includes(die.tone) ? die.tone : "neutral";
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
    const duality = view.dice?.some(die => die.tone === "hope") && view.dice.some(die => die.tone === "fear");
    const system = view.system_id || (duality ? "daggerheart" : null);
    if (system) card.dataset.system = system;
    const header = el("header", "chat-check-head");
    header.append(el("h3", "", view.action));
    const trait = view.details?.find(field => field.label === "属性")?.value;
    if (trait) header.append(el("span", "chat-check-trait", trait + "检定"));
    card.append(header);

    const metrics = view.metrics || [];
    const verdict = view.verdict;
    const tone = verdict?.tone;
    const state = Object.hasOwn(verdictIcons, tone) ? tone : "neutral";
    card.dataset.verdict = state;
    if (system === "mothership" && view.outcome === "关键失败") card.classList.add("chat-critical-failure");
    const double = duality && state === "critical";
    if (double) card.classList.add("chat-check-double");
    if (system === "blades_in_the_dark" && state === "critical") card.classList.add("chat-blades-critical");
    const outcome = double ? "大成功" : verdict?.label ?? (view.phase === "declared" ? "待投掷" : view.outcome);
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
      const qualifier = double ? "双骰同点" : verdict?.qualifier;
      if (qualifier) {
        const chip = el("span", "chat-check-qualifier", qualifier);
        if (system === "mothership" && view.outcome === "关键失败" && qualifier.includes("待掷惊恐")) {
          const notes = qualifier.split(" · ").filter(note => note !== "待掷惊恐");
          chip.textContent = notes.join(" · ");
          copy.append(el("span", "chat-panic-status", "待掷惊恐"));
        }
        if (duality && qualifier === "带恐惧") chip.dataset.tone = "fear";
        if (duality && qualifier === "带希望") chip.dataset.tone = "hope";
        if (chip.textContent) copy.append(chip);
      }
      result.append(copy);
      status.append(result);
    }
    const comparison = view.roll_comparison;
    const number = metrics.find(field => field.label === "总值" || field.label === "攻击总值");
    const target = metrics.find(field => field.label === "难度" || field.label === "目标闪避"
      || (comparison && ["目标", "压力"].includes(field.label)));
    const targetLabel = target?.label === "难度" && system === "daggerheart" ? "目标值" : target?.label;
    if (comparison) {
      const score = el("div", "chat-check-score");
      score.append(el("span", "chat-check-metric-name", comparison.label),
        el("strong", "chat-check-total", comparison.value),
        el("span", "chat-check-difficulty", "通过条件 " + comparison.rule + " " + comparison.target_label + " " + comparison.target));
      status.append(score);
    } else if (number) {
      const score = el("div", "chat-check-score");
      const label = view.kind === "damage" ? "伤害总值" : number.label;
      score.append(el("span", "chat-check-metric-name", label), el("strong", "chat-check-total", number.value));
      if (target) score.append(el("span", "chat-check-difficulty", targetLabel + " " + target.value));
      else if (duality) score.append(el("span", "chat-check-difficulty", "目标值未公开"));
      status.append(score);
    } else if (target) {
      status.append(el("span", "chat-check-difficulty", targetLabel + " " + target.value));
    }
    if (status.childElementCount) card.append(status);
    if (view.dice?.length) card.append(tray(view.dice));
    if (view.threshold_comparison) card.append(renderThresholds(view.threshold_comparison, view.phase === "resolved"));
    if (view.damage_steps?.length) {
      const steps = el("dl", "chat-roll-damage-steps");
      for (const step of view.damage_steps) {
        const field = el("div", "");
        if (step.label === "有效伤害") field.classList.add("chat-roll-damage-total");
        if (step.label === "伤疤查表") field.classList.add("chat-roll-damage-scar");
        field.append(el("dt", "", step.label), el("dd", "", step.value));
        steps.append(field);
      }
      card.append(steps);
    }

    const formula = view.details?.find(field => field.label === "公式")?.value;
    const summary = [
      formula != null ? "公式 " + formula : null,
      ...metrics.filter(field => field !== number && field !== target).map(field => field.label + " " + field.value),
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

  function renderThresholds(values, resolved) {
    const comparison = el("section", "chat-damage-thresholds");
    comparison.setAttribute("aria-label", "有效伤害与阈值对比");
    const label = el("div", "chat-threshold-label");
    label.append("有效伤害 ", el("strong", "", values.effective));
    const grid = el("div", "chat-threshold-grid");
    const range = (first, last) => first > last ? "—" : first === last ? String(first) : first + "–" + last;
    const ranges = [range(1, values.major - 1), range(Math.max(1, values.major), values.severe - 1),
      Math.max(1, values.severe) + "+"];
    for (const [index, name] of ["轻度", "重度", "严重"].entries()) {
      const tile = el("div", "");
      if (values.initial_severity === index + 1) {
        tile.classList.add("chat-threshold-hit");
        tile.setAttribute("aria-current", "true");
      }
      tile.append(el("span", "", name), el("strong", "", ranges[index]), el("small", "", "标记 " + (index + 1) + " 生命"));
      grid.append(tile);
    }
    comparison.append(label, grid);
    if (resolved && values.armor) {
      comparison.append(el("div", "chat-threshold-label", "标记 " + values.armor + " 护甲后，实际标记 " + values.hp + " 生命"));
    }
    return comparison;
  }

  function renderResources(entries) {
    const card = el("section", "chat-resource-card");
    const changes = el("ul");
    for (const change of entries) {
      const row = el("li");
      const label = [change.owner, change.label].filter(Boolean).join(" · ");
      const delta = el("strong", "chat-resource-delta", (change.delta > 0 ? "+" : "−") + Math.abs(change.delta));
      delta.dataset.tone = change.tone;
      row.append(el("span", "", label));
      if (change.before != null && change.after != null) {
        row.append(el("span", "chat-resource-value", change.before + " → " + change.after));
      } else if (change.current != null) {
        row.append(el("span", "chat-resource-value", "当前 " + change.current));
      }
      row.append(delta);
      changes.append(row);
    }
    card.append(el("h3", "", "资源变化"), changes);
    return card;
  }

  function create(conversationId, checks, {
    headers, refresh, isCurrent, scroll, showError, reportRoll, confirmCheck, liveCheck, pending, testMode,
    reissueCheck, freeRoll, resourceCards = [],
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
          wrapper.append(renderCheck({ ...view, resource_changes: [] }, reveal), renderResources(changes));
          mountedResources.add(eventId);
        } else {
          wrapper.append(renderCheck({ ...view, resource_changes: [] }, reveal));
          if (view.resource_changes?.length) wrapper.append(renderResources(view.resource_changes));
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
        const target = [...match.wrapper.querySelectorAll(":scope > .chat-check")].at(-1);
        if (!target) return;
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
            const card = renderCheck({ ...updated.view, resource_changes: [] }, choice.id === "roll");
            target.replaceWith(card);
            if (updated.view.resource_changes?.length) card.after(renderResources(updated.view.resource_changes));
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
      const available = Boolean(conversationId);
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
      if (liveCheck?.message_id) {
        toggle.hidden = true;
        closeControls(conversationId, host, toggle);
        return;
      }
      const free = el("details", "free-roll");
      free.append(el("summary", "", "自由投掷"));
      const expression = input("骰式", { required: true, maxLength: 32, placeholder: "例如 3d6" });
      const purpose = input("用途", { maxLength: 200, placeholder: "可选" });
      expression.field.name = "expression";
      purpose.field.name = "purpose";
      const freeForm = el("form", "roll-report free-roll-fields");
      const freeSubmit = el("button", "primary", "掷骰");
      freeSubmit.type = "submit";
      const warning = el("span", "roll-hint");
      warning.setAttribute("role", "alert");
      let freeId = operationId();
      freeForm.append(expression.wrapper, purpose.wrapper, freeSubmit, warning);
      freeForm.addEventListener("input", () => { freeId = operationId(); });
      freeForm.addEventListener("submit", async event => {
        event.preventDefault();
        if (freeSubmit.disabled) return;
        freeSubmit.disabled = true;
        warning.textContent = "";
        try { await freeRoll(expression.field.value, purpose.field.value, freeId); }
        catch (error) { warning.textContent = error.message; }
        finally { freeSubmit.disabled = false; }
      });
      free.append(freeForm);
      host.append(free);
      if (pendingRoll || !testTable) {
        if (pendingRoll && liveCheck && !liveCheck.warning) {
          mountLiveCheck(host);
          return;
        }
        if (!pendingRoll) {
          if (reissueCheck) host.append(button("请 GM 重新发起检定", reissueCheck));
          return;
        }
        if (liveCheck?.warning) host.append(el("p", "roll-hint", liveCheck.warning));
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
        return;
      }
      const notice = el("span", "chat-check-status");
      notice.setAttribute("role", "status");
      const action = input("行动", { required: true, maxLength: 160, placeholder: "例如 翻过矮墙" });
      const trait = input("属性", { required: true, maxLength: 160, value: "敏捷" });
      const modifier = input("修正", { type: "number", min: -99, max: 99, value: 1, required: true });
      const difficulty = input("难度", { type: "number", min: 0, max: 999, value: 12, required: true });
      const visible = input("公开目标值", { type: "checkbox", checked: true });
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
      const adapter = { daggerheart: mountDaggerheartCheck, triangle_agency: mountTriangleCheck,
        blades_in_the_dark: mountBladesCheck, mothership: mountMothershipCheck, cairn: mountCairnCheck }[liveCheck.system_id];
      if (adapter) adapter(host, liveCheck, confirmCheck);
      else host.append(el("p", "roll-hint", "当前界面尚未适配该系统的自动检定。"));
    }

    function mountTriangleCheck(host, liveCheck, confirmCheck) {
      const form = el("form", "roll-form live-roll-form staged-roll-form");
      const options = el("div", "live-roll-options");
      form.append(el("strong", "", [liveCheck.character, liveCheck.ability, liveCheck.quality].filter(Boolean).join(" · ")),
        el("div", "", liveCheck.effect));
      if (liveCheck.causality_chain) form.append(el("p", "roll-hint", liveCheck.causality_chain));
      const adjustments = [];
      const recovery = [];
      let verifyBudget = () => true;
      let reward;
      let additional;
      let effect;
      let note;
      let refreshEffects = () => {};
      if (liveCheck.stage === "settle") {
        const dice = liveCheck.dice.map(die =>
          triangleDie(die.slot, die.raw_value, die.current_value, die.status === "REMOVED"));
        const board = tray(dice);
        form.append(board);
        if (Object.keys(liveCheck.rewards).length) {
          options.append(el("strong", "", "三重升华 · 原骰恰好三个 3"));
          reward = el("select");
          reward.setAttribute("aria-label", "三重升华效果");
          reward.append(new Option("选择一个升华效果", ""));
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
            refreshEffects();
          };
          reward.addEventListener("change", update);
          update();
        } else {
          const budget = el("span", "roll-qa-budget");
          budget.setAttribute("role", "status");
          const heading = el("div", "roll-qa-heading");
          heading.append(el("strong", "", liveCheck.quality + " QA"), budget);
          const slots = el("div", "roll-qa-slots");
          options.append(heading, slots);
          for (const die of liveCheck.dice) {
            if (die.status === "REMOVED") continue;
            const select = el("select");
            const label = el("label", "roll-qa-slot");
            select.setAttribute("aria-label", "调整骰位 " + die.slot);
            label.append(el("span", "", "骰位 " + die.slot), el("strong", "roll-qa-face", die.current_value));
            select.append(new Option("保留", ""));
            const faces = die.current_value === 3 ? [1, 2, 4] : [3];
            for (const face of faces) select.append(new Option("改为 " + face + " · 1 QA", face));
            label.append(select);
            slots.append(label);
            adjustments.push([die.slot, select]);
            select.addEventListener("change", () => verifyBudget(select));
          }
          verifyBudget = changed => {
            let used = adjustments.filter(([, select]) => select.value).length;
            if (used > liveCheck.qa && changed) {
              changed.value = "";
              used -= 1;
            }
            const remaining = liveCheck.qa - used;
            budget.textContent = "剩余 " + Math.max(0, remaining) + " / " + liveCheck.qa;
            for (const [, select] of adjustments) {
              select.disabled = remaining <= 0 && !select.value;
              select.closest("label").classList.toggle("roll-qa-chosen", Boolean(select.value));
            }
            const choices = new Map(adjustments.filter(([, select]) => select.value)
              .map(([slot, select]) => [slot, Number(select.value)]));
            const updated = liveCheck.dice.map(die => triangleDie(die.slot, die.raw_value,
              choices.get(die.slot) ?? die.current_value, die.status === "REMOVED"));
            board.replaceChildren(...tray(updated).children);
            refreshEffects();
            return remaining >= 0;
          };
          verifyBudget();
        }
        if (liveCheck.extra_effects?.length) {
          const label = el("label", "roll-triangle-effect", "额外能力效果");
          effect = el("select");
          label.append(effect);
          options.append(label);
          refreshEffects = () => {
            const selected = effect.value;
            const changed = new Map(adjustments.filter(([, select]) => select.value)
              .map(([slot, select]) => [slot, Number(select.value)]));
            const threes = liveCheck.dice.filter(die => (changed.get(die.slot) ?? die.current_value) === 3).length
              + (reward?.value === "all_hands" ? additional.field.valueAsNumber || 0 : 0);
            effect.replaceChildren(new Option("不选择额外效果", ""));
            for (const option of liveCheck.extra_effects) {
              const item = new Option(option.label + " · 需要 " + option.min_threes + " 个 3", option.label);
              item.disabled = threes < option.min_threes;
              effect.append(item);
            }
            if ([...effect.options].some(option => !option.disabled && option.value === selected)) effect.value = selected;
          };
          additional?.field.addEventListener("input", refreshEffects);
          refreshEffects();
        }
        const noteLabel = el("label", "roll-triangle-effect", "给 GM 的说明（选填）");
        note = el("textarea");
        note.rows = 2;
        note.maxLength = 500;
        note.placeholder = "描述你想让效果怎样发生";
        noteLabel.append(note);
        options.append(noteLabel);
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
        if (!form.isConnected || submit.disabled) return;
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
          if (!verifyBudget()) {
            warning.textContent = "QA 不足，请减少调整骰位。";
            submit.disabled = false;
            return;
          }
          choices.adjustments = adjustments.filter(([, select]) => select.value)
            .map(([slot, select]) => ({ slot, face: Number(select.value) }));
        }
        if (effect?.value) choices.ability_effect = effect.value;
        try {
          await confirmCheck({ decision_id: liveCheck.decision_id, state_revision: liveCheck.state_revision,
            stage: liveCheck.stage, input: choices, note: note?.value.trim() });
        } catch (error) {
          warning.textContent = error.message;
        } finally {
          submit.disabled = false;
        }
      });
      host.append(form);
    }

    function mountCairnCheck(host, check, confirm) {
      const title = { save: check.trait + "豁免", damage: "伤害", aid: "稳定重伤", rest: "恢复 HP", update: "资源变更" }[check.mechanic];
      const detail = check.mechanic === "save" ? "目标 " + check.threshold
        : check.mechanic === "damage" ? "护甲 " + check.armor : check.summary;
      const pool = check.damage_dice?.map(sides => "d" + sides).join(" / ");
      const button = pool ? "掷 " + pool + " 取高" : check.sides ? "掷 1d" + check.sides : "确认" + title;
      mountDirectCheck(host, check, confirm, check.character + " · " + title, detail, button);
    }

    function mountMothershipCheck(host, liveCheck, confirmCheck) {
      const panic = liveCheck.mechanic === "panic";
      const edge = { advantage: "优势", disadvantage: "劣势" }[liveCheck.edge];
      const dice = (edge ? "2d" : "1d") + (panic ? "20" : "100");
      const threshold = (panic ? "压力 " : "目标 ") + liveCheck.threshold;
      const skill = liveCheck.skill ? liveCheck.skill + " +" + liveCheck.modifier : null;
      const detail = [threshold, skill, edge, liveCheck.repair ? "修理" : null].filter(Boolean).join(" · ");
      mountDirectCheck(host, liveCheck, confirmCheck, liveCheck.character + " · " + liveCheck.trait, detail, "掷 " + dice);
    }

    function mountDirectCheck(host, liveCheck, confirmCheck, title, detail, button) {
      const form = el("form", "roll-form live-roll-form staged-roll-form");
      form.append(el("strong", "", title));
      if (detail) form.append(el("p", "roll-hint", detail));
      const submit = el("button", "primary", button);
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

    function mountBladesCheck(host, liveCheck, confirmCheck) {
      const form = el("form", "roll-form live-roll-form staged-roll-form");
      const rolling = liveCheck.stage === "roll";
      const options = el("div", "live-roll-options");
      const adopted = rolling ? [] : [...liveCheck.usable_slots].sort(
        (left, right) => liveCheck.faces[right - 1] - liveCheck.faces[left - 1]
      ).slice(0, Math.max(1, liveCheck.threats.length));
      const board = rolling ? null : tray(bladesDice(liveCheck.faces, adopted));
      const assignments = [];
      const updateAssignments = () => {
        board.replaceChildren(...tray(bladesDice(liveCheck.faces, assignments.map(select => Number(select.value)))).children);
      };
      form.append(el("strong", "", liveCheck.character + " · " + liveCheck.action_name),
        el("div", "", liveCheck.intended_effect),
        el("p", "roll-hint", [liveCheck.position, liveCheck.effect + "效果",
          liveCheck.rating === 0 ? (liveCheck.pool ? "基础两骰取低 · 额外威胁 +" + liveCheck.pool + "d6" : "0d · 两骰取低")
            : liveCheck.pool + "d6"].filter(Boolean).join(" · ")));
      if (board) form.append(board);
      liveCheck.threats.forEach((threat, index) => {
        const label = threat.name + (threat.severe ? " · 严峻" : "");
        options.append(el("strong", "", label), el("div", "", threat.full));
        if (!threat.severe) options.append(el("p", "roll-hint", "减轻后果 · " + threat.reduced));
        if (!rolling) {
          const field = el("label", "roll-triangle-effect", "分配给「" + threat.name + "」");
          const select = el("select");
          select.required = true;
          select.append(new Option("选择骰位", ""));
          for (const slot of liveCheck.usable_slots) {
            select.append(new Option("骰位 " + slot + " · " + liveCheck.faces[slot - 1], slot));
          }
          select.value = adopted[index] ? String(adopted[index]) : "";
          select.addEventListener("change", () => {
            const duplicate = select.value && assignments.find(other => other !== select && other.value === select.value);
            if (duplicate) duplicate.value = "";
            updateAssignments();
          });
          field.append(select);
          options.append(field);
          assignments.push(select);
        }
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
        if (!form.isConnected || submit.disabled) return;
        warning.textContent = "";
        const choices = {};
        if (rolling) {
          if (spend?.field.checked) choices.spend_blade = true;
        } else {
          if (assignments.length) choices.slots = assignments.map(select => Number(select.value));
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
      if (liveCheck.stage === "settle") {
        const preview = renderCheck({ ...liveCheck.preview, resource_changes: [] }, false);
        const actions = el("div", "chat-check-actions");
        const status = el("span", "chat-check-status");
        status.setAttribute("role", "alert");
        const settle = async (reroll, target) => {
          for (const control of controls) control.disabled = true;
          try {
            await confirmCheck({ decision_id: liveCheck.decision_id, state_revision: liveCheck.state_revision,
              stage: "settle", input: { reroll, target } });
          } catch (error) {
            status.textContent = error.message;
            for (const control of controls) control.disabled = false;
          }
        };
        const controls = [button("确认结算", () => settle(null), true)];
        for (const option of liveCheck.rerolls || []) {
          const targets = Object.entries(option.targets || {});
          if (targets.length) {
            const picker = el("select");
            picker.setAttribute("aria-label", option.name + "重投骰子");
            for (const [id, label] of targets) picker.append(new Option(label, id));
            controls.push(picker, button(option.label + " · 重投", () => settle(option.name, picker.value)));
          } else {
            controls.push(button(option.label + " · 重投", () => settle(option.name)));
          }
        }
        actions.append(...controls, status);
        preview.append(actions);
        host.append(preview);
        return;
      }
      const form = el("form", "roll-form live-roll-form");
      const info = el("strong", "", [liveCheck.character,
        liveCheck.trait + " " + (liveCheck.modifier >= 0 ? "+" : "") + liveCheck.modifier,
        liveCheck.difficulty == null ? "目标值未公开" : "目标值 " + liveCheck.difficulty].filter(Boolean).join(" · "));
      const extra = el("details");
      extra.append(el("summary", "", "经历、能力与备注"));
      const grid = el("div", "live-roll-options");
      const selector = (label, choices, describe) => {
        if (!choices.length) return [];
        grid.append(el("strong", "", label));
        return choices.map(choice => {
          const unavailable = choice.relevance === "inapplicable";
          const option = input(describe(choice) + (unavailable ? " · 本次不适用" : ""),
            { type: "checkbox", value: choice.name, disabled: unavailable });
          option.wrapper.className = "live-roll-choice";
          option.wrapper.classList.toggle("roll-option-unavailable", unavailable);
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
      const note = input("备注", { maxLength: 500, placeholder: "例如发动能力的方式，或额外修正的依据" });
      if (liveCheck.confirmed_modifier) {
        grid.append(el("p", "roll-hint", "GM 已确认的额外修正 " + signed(liveCheck.confirmed_modifier)));
      }
      grid.append(note.wrapper);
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
            input: { experiences: selected(experiences), abilities: selected(abilities) },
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
      if (!testMode) return;
      const desk = el("section", "roll-preview-panel");
      host.append(desk);
      const roll = (number, sides) => Array.from({ length: number }, () => 1 + Math.floor(Math.random() * sides));
      const result = (view, reset) => desk.replaceChildren(renderCheck(view, true), button("重新试投", reset));
      const title = "雨前过桥";
      if (system === "mothership" || system === "cairn") {
        const mothership = system === "mothership";
        const form = el("form", "roll-practice-options");
        const output = el("div", "roll-practice-result");
        const mechanicLabel = el("label", "", "检定类型");
        const mechanic = el("select");
        mechanic.append(...(mothership
          ? [new Option("智力检定 · d100", "stat"), new Option("恐惧豁免 · d100", "save"), new Option("惊恐 · d20", "panic")]
          : [new Option("敏捷豁免 · d20", "save"), new Option("伤害 · d8", "damage")]));
        mechanicLabel.append(mechanic);
        form.append(mechanicLabel);
        const edge = el("select");
        if (mothership) {
          const edgeLabel = el("label", "", "优劣势");
          edge.append(new Option("普通", "normal"), new Option("优势", "advantage"), new Option("劣势", "disadvantage"));
          edgeLabel.append(edge);
          form.append(edgeLabel);
        }
        const submit = el("button", "primary", "试投");
        submit.type = "submit";
        form.append(submit);
        desk.append(form, output);
        form.addEventListener("submit", async event => {
          event.preventDefault();
          submit.disabled = true;
          try {
            const view = await request("/api/gm/roll-practice", headers, {
              system, mechanic: mechanic.value, edge: edge.disabled ? "normal" : edge.value || "normal",
            });
            output.replaceChildren(renderCheck(view, true));
          } catch (error) {
            const warning = el("p", "roll-hint", error.message);
            warning.setAttribute("role", "alert");
            output.replaceChildren(warning);
          } finally {
            submit.disabled = false;
          }
        });
        return;
      }
      if (system === "triangle_agency") {
        const renderTriangle = (stage, faces = []) => {
          const natural = faces.filter(face => face === 3).length === 3;
          desk.replaceChildren();
          mountTriangleCheck(desk, {
            stage, character: "练习特工", quality: "共情", effect: "请机构让守桥人愿意听完你的方案",
            causality_chain: "你先帮他整理备用绳，再提出送面包的办法。", qa: 2,
            rewards: natural ? { employee_of_the_moment: "当刻最佳员工", all_hands: "全员上阵" } : {},
            recoverable: [], dice: faces.map((face, index) => ({
              slot: index + 1, raw_value: face, current_value: face, status: "ACTIVE",
            })),
          }, async ({ input }) => {
            if (stage === "roll") return renderTriangle("settle", roll(6, 4));
            const changes = new Map(input.adjustments?.map(item => [item.slot, item.face]));
            const dice = faces.map((face, index) => triangleDie(index + 1, face, changes.get(index + 1) ?? face));
            const threes = dice.filter(die => die.final === 3).length + (input.additional_threes || 0);
            result({ action: title + " · 请求机构", phase: "resolved", system_id: system, dice,
              verdict: triangleVerdict(threes, natural), metrics: [{ label: "有效的 3", value: threes }] },
            () => renderTriangle("roll"));
          });
        };
        renderTriangle("roll");
        return;
      }
      if (system === "blades_in_the_dark") {
        const options = el("div", "roll-practice-options");
        const pool = el("select");
        for (let rating = 0; rating <= 4; rating++) pool.append(new Option(String(rating), rating));
        pool.value = "2";
        const ratingLabel = el("label", "", "技能等级");
        ratingLabel.append(pool);
        const reroll = input("模拟拥有重投能力", { type: "checkbox" });
        const output = el("div", "roll-practice-result");
        options.append(ratingLabel, reroll.wrapper);
        desk.append(el("p", "roll-hint", "避开守桥人的视线，把面包送过河。"), options, output);
        const display = (faces, rating, canReroll) => {
          const face = rating ? Math.max(...faces) : Math.min(...faces);
          const verdict = bladesVerdict(faces, rating);
          const critical = verdict.tone === "critical";
          const adopted = faces.indexOf(face);
          const used = critical ? faces.flatMap((value, index) => value === 6 ? [index + 1] : []) : [adopted + 1];
          output.replaceChildren(renderCheck({
            action: title + " · 潜行", phase: "resolved", system_id: system,
            verdict: { ...verdict, qualifier: verdict.qualifier || (rating ? "取最高" : "两骰取低") },
            dice: bladesDice(faces, used),
          }, true));
          if (canReroll) {
            const actions = el("div", "chat-check-actions");
            actions.append(button("重投采用骰", () => display(
              faces.map((value, index) => index === adopted ? roll(1, 6)[0] : value), rating, false)));
            output.append(actions);
          }
        };
        options.append(button("掷骰", () => {
          const rating = Number(pool.value);
          display(roll(rating || 2, 6), rating, reroll.field.checked);
        }, true));
        return;
      }

      const difficulty = 12;
      const modifier = 1;
      const description = el("p", "roll-hint", "敏捷 +1 · 难度 12 · 试着踏过浅滩上湿滑的石头。");
      const rollDaggerheart = () => {
        const [hope, fear] = roll(2, 12);
        const total = hope + fear + modifier;
        const success = total >= difficulty;
        const verdict = hope === fear ? { tone: "critical", label: "暴击成功" } : {
          tone: success ? "success" : "failure", label: success ? "成功" : "失败",
          qualifier: hope > fear ? "带希望" : "带恐惧",
        };
        result({ action: title + " · 敏捷行动检定", phase: "resolved", verdict,
          metrics: [{ label: "总值", value: total }, { label: "难度", value: difficulty }],
          details: [{ label: "公式", value: hope + " + " + fear + " + " + modifier }],
          dice: [{ label: "希望骰", raw: hope, tone: "hope", sides: 12 },
                 { label: "恐惧骰", raw: fear, tone: "fear", sides: 12 }] },
        rollDaggerheart);
        if (controls.childElementCount > 1) desk.append(controls);
      };
      desk.append(description, button("试掷希望骰与恐惧骰", rollDaggerheart, true));
      const controls = el("div", "chat-check-actions");
      const notice = el("span", "chat-check-status");
      notice.setAttribute("role", "status");
      if (checks?.mode === "sandbox") {
        controls.append(button("启用匕首心测试桌", () =>
          mutate(sessionPath + "/systems/daggerheart/test-bind", {}, notice), true));
      } else if (checks?.mode === "daggerheart_test") {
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
      if (controls.childElementCount > 1) desk.append(controls);
    }

    return { render, mountedResources, mountChoices, mountControls, mountNarration, mountPreview };
  }

  function closeControls(conversationId, host, toggle) {
    expanded.delete(conversationId);
    host.hidden = true;
    toggle.setAttribute("aria-expanded", "false");
  }

  window.TrpgRollChat = { create, renderResources, closeControls, tray };
})();
