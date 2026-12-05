(() => {
  const root = '/api/workbench';
  const workflows = [
    ['character_creation', '建卡', '建卡。请先核对这套规则的版本和建卡步骤，然后协助我逐项确认。'],
    ['module_selection', '找模组', '找模组。请先确认我这桌的需求和可用资料。'],
    ['design', '设计模组', '模组设计。请先明确这次设计的目标和约束。'],
    ['prep', '备团', '备团。请先核对规则、现有材料与交接要求，列出待确认的资料。'],
  ];
  let dependencies, generation = 0;
  const dialog = document.createElement('dialog');
  dialog.className = 'dialog campaign-manager workbench-library';
  dialog.setAttribute('aria-labelledby', 'libraryTitle');
  dialog.innerHTML = '<header class="dialog-head"><h2 id="libraryTitle"></h2><button type="button" class="ghost" data-close aria-label="关闭">✕</button></header><div class="dialog-body"><p class="library-status" role="status"></p><div class="library-content"></div></div>';
  document.body.append(dialog);
  const heading = dialog.querySelector('h2');
  const status = dialog.querySelector('[role=status]');
  const content = dialog.querySelector('.library-content');
  dialog.querySelector('[data-close]').onclick = () => dialog.close();
  dialog.addEventListener('close', () => { generation++; });
  const pathPart = encodeURIComponent;
  const rulePath = id => '/rules/' + pathPart(id);
  const campaignPath = id => '/campaigns/' + pathPart(id);
  const api = (path, method = 'GET', body) => dependencies.api(root + path, {
    method, ...(body === undefined ? {} : {body: JSON.stringify(body)}),
  });

  function element(tag, text, className) {
    const node = document.createElement(tag);
    if (text) node.textContent = text;
    if (className) node.className = className;
    return node;
  }

  function openPage(title) {
    const ticket = ++generation;
    heading.textContent = title;
    status.textContent = '';
    content.replaceChildren();
    dialog.querySelector('.dialog-body').scrollTop = 0;
    if (!dialog.open) dialog.showModal();
    heading.tabIndex = -1;
    heading.focus({preventScroll: true});
    return () => ticket === generation && dialog.open;
  }

  function action(label, callback, className) {
    const button = element('button', label, className);
    button.type = 'button';
    button.onclick = async () => {
      const ticket = generation;
      button.disabled = true;
      try {
        await callback();
      } catch (error) {
        if (ticket === generation) status.textContent = error.detail instanceof Array
          ? '请检查必填项和字数限制。' : error.message;
      } finally {
        button.disabled = false;
      }
    };
    return button;
  }

  async function load(title, read, render) {
    const current = openPage(title);
    status.textContent = '正在读取…';
    try {
      const result = await read();
      if (!current()) return;
      status.textContent = '';
      render(result);
    } catch (error) {
      if (current()) status.textContent = error.message;
    }
  }

  function toolbar(...children) {
    const row = element('div', '', 'library-actions');
    row.append(...children);
    return row;
  }

  function section(title, ...children) {
    const block = element('section', '', 'library-section');
    block.append(element('h3', title), ...children);
    return block;
  }

  function row(title, details, ...actions) {
    const line = element('div', '', 'library-row');
    const label = element('div');
    label.append(element('strong', title));
    if (details) label.append(element('small', details));
    line.append(label, toolbar(...actions));
    return line;
  }

  function select(options, selected) {
    const input = element('select');
    for (const [value, label] of options) input.add(new Option(label, value, false, value === selected));
    return input;
  }

  function label(text, input) {
    const field = element('label', '', 'library-field');
    field.append(element('span', text), input);
    return field;
  }

  function input(value = '', maxLength = 160, multiline = false) {
    const control = element(multiline ? 'textarea' : 'input');
    control.value = value;
    control.maxLength = maxLength;
    if (multiline) control.rows = 7;
    return control;
  }

  function form(fields, submit) {
    const node = element('form', '', 'library-form');
    const save = action('保存', submit, 'primary');
    save.type = 'submit';
    save.onclick = null;
    node.onsubmit = async event => {
      event.preventDefault();
      const ticket = generation;
      save.disabled = true;
      try {
        await submit();
      } catch (error) {
        if (ticket === generation) status.textContent = error.detail instanceof Array
          ? '请检查必填项和字数限制。' : error.message;
      } finally {
        save.disabled = false;
      }
    };
    node.append(...fields, toolbar(save));
    return node;
  }

  async function authoring(systemId, workflow, prompt, campaignId, cardId) {
    const conversation = await api('/authoring-conversations', 'POST', {
      system_id: systemId, workflow, campaign_id: campaignId, card_id: cardId,
    });
    dialog.close();
    await dependencies.openAuthoring(conversation.id, prompt);
  }

  function workflowButtons(systemId, campaignId, card) {
    return toolbar(...workflows.filter(([key]) => !card || key === 'character_creation')
      .map(([key, title, prompt]) => action(card ? '打开建卡对话' : title,
        () => authoring(systemId, key, prompt, campaignId))));
  }

  function rules() {
    return load('规则', () => api('/rules'), result => {
      if (!result.rules.length) content.append(element('p', '暂无已装载的规则。'));
      for (const rule of result.rules) {
        content.append(row(rule.name, '', action('打开', () => ruleDetails(rule.id))));
      }
    });
  }

  function ruleDetails(id) {
    return load('规则', () => api(rulePath(id)), rule => {
      heading.textContent = rule.name;
      const back = action('← 规则', rules, 'ghost');
      content.append(toolbar(back, action('人物卡池', () => pool(id, rule.name))));
      if (id === 'mothership') {
        content.append(toolbar(action('查找、询问与教学', () => window.TRPGRules.open(dependencies.api), 'primary')));
      } else {
        const search = input('', 300);
        search.type = 'search';
        search.required = true;
        const results = element('div', '', 'library-content');
        const searchForm = form([label('规则关键词', search)], async () => {
          const ticket = generation;
          const response = await api(rulePath(id) + '/search?q=' + pathPart(search.value.trim()));
          if (ticket !== generation) return;
          results.replaceChildren();
          for (const item of response.results) {
            const excerpt = element('div', '', 'library-document bubble');
            dependencies.renderMarkdown(excerpt, item.excerpt);
            results.append(section(item.title, element('small', item.path + ' · 第 ' + item.line + ' 行'), excerpt));
          }
          if (!response.results.length) results.append(element('p', '没有匹配的可检索规则。'));
        });
        searchForm.querySelector('button').textContent = '查找';
        content.append(section('查规则', searchForm, results));
        const question = input('', 300);
        question.required = true;
        const answer = element('div', '', 'library-content');
        const askForm = form([label('规则问题', question)], async () => {
          const ticket = generation;
          const reply = await api(rulePath(id) + '/ask', 'POST', {question: question.value});
          if (ticket !== generation) return;
          const body = element('div', '', 'library-document bubble');
          dependencies.renderMarkdown(body, reply.answer);
          answer.replaceChildren(body, ...reply.sources.map(source =>
            element('small', source.path + ' · 第 ' + source.line + ' 行')));
        });
        askForm.querySelector('button').textContent = '询问';
        content.append(section('问规则', askForm, answer));
      }
      content.append(section('准备工作', workflowButtons(id)));
      const documents = rule.documents.map(file => row(file.path, file.readable ? '' : 'PDF · 本地资料',
        ...(file.readable ? [action('阅读', () => readDocument(rule, file.path))] : [])));
      content.append(section('已装载资料', ...(documents.length ? documents : [element('p', '暂无可列出的规则资料。')])));
    });
  }

  function readDocument(rule, path) {
    return load(rule.name, () => api(rulePath(rule.id) + '/document?path=' + pathPart(path)), document => {
      const body = element('article', '', 'library-document bubble');
      dependencies.renderMarkdown(body, document.content);
      content.append(toolbar(action('← 规则详情', () => ruleDetails(rule.id), 'ghost')), section(path, body));
      if (document.truncated) content.append(element('p', '已显示前 200,000 个字符。'));
    });
  }

  function pool(systemId, name) {
    return load(name + ' · 人物卡池', () => api(rulePath(systemId) + '/cards'), ({cards}) => {
      const back = () => pool(systemId, name);
      content.append(toolbar(action('← 规则详情', () => ruleDetails(systemId), 'ghost'),
        action('新建人物卡', () => editCard(systemId, back), 'primary')),
      workflowButtons(systemId, null, true));
      if (!cards.length) content.append(element('p', '此规则的人物卡池为空。'));
      for (const card of cards) {
        const cardPath = rulePath(systemId) + '/cards/' + pathPart(card.id);
        content.append(row(card.name, card.kind === 'pc' ? '玩家角色' : 'NPC',
          action('查看', () => viewCard(card, back)), action('编辑', () => editCard(systemId, back, card)),
          action('删除', async () => {
            if (!window.confirm('从人物卡池删除「' + card.name + '」？')) return;
            await api(cardPath, 'DELETE');
            await back();
          }, 'danger')));
      }
    });
  }

  function viewCard(card, back) {
    openPage(card.name);
    const profile = element('article', '', 'library-document bubble');
    dependencies.renderMarkdown(profile, card.profile || '暂无资料。');
    content.append(toolbar(action('← 返回', back, 'ghost'), action('打开人物卡展示对话',
      () => authoring(card.system_id, 'character_card', '展示人物卡。请按照这套规则适用的人物卡展示规范，读取当前卡片已确认的静态资料。', undefined, card.id))),
      section(card.kind === 'pc' ? '玩家角色 · 静态资料' : 'NPC · 静态资料', profile));
  }

  function editCard(systemId, back, card, campaignId) {
    openPage(card ? '编辑人物卡' : '新建人物卡');
    const name = input(card?.name);
    name.required = true;
    const kind = select([['pc', '玩家角色'], ['npc', 'NPC']], card?.kind);
    const profile = input(card?.profile, 8000, true);
    profile.placeholder = '可粘贴建卡对话交付的卡片正文，保留规则版本、确认数据和待定项。';
    const cards = rulePath(systemId) + '/cards';
    const target = card ? cards + '/' + pathPart(card.id) : campaignId ? campaignPath(campaignId) + '/cards' : cards;
    content.append(toolbar(action('← 返回', back, 'ghost')), workflowButtons(systemId, campaignId, true),
      form([label('名称', name), label('类型', kind), label('人物资料（支持 Markdown）', profile)], async () => {
        await api(target, card ? 'PUT' : 'POST', {name: name.value, kind: kind.value, profile: profile.value});
        await back();
      }));
  }

  function campaigns() {
    return load('战役管理', () => api('/campaigns'), ({campaigns: items}) => {
      content.append(toolbar(action('新建战役', () => editCampaign(), 'primary'),
        action('战役档案库', dependencies.openArchives)));
      if (!items.length) content.append(element('p', '暂无战役。'));
      for (const item of items) {
        const state = {draft: '备团草稿', test: '测试战役'}[item.kind];
        content.append(row(item.title, [item.system_name || item.system_id || '规则未声明', state].filter(Boolean).join(' · '),
          action('打开', () => campaignDetails(item.id))));
      }
    });
  }

  function editCampaign(campaign) {
    return load(campaign ? '编辑战役' : '新建战役', () => api('/rules'), ({rules: items}) => {
      const name = input(campaign?.title);
      name.required = true;
      const summary = input(campaign?.summary, 8000, true);
      const editableRules = !campaign || campaign.kind === 'draft';
      const choices = editableRules ? [['', '选择规则系统'], ...items.map(rule => [rule.id, rule.name])]
        : [[campaign.system_id, campaign.system_name || campaign.system_id || '规则未声明']];
      if (editableRules && campaign?.system_id && !items.some(rule => rule.id === campaign.system_id)) {
        choices.push([campaign.system_id, campaign.system_id + '（未装载）']);
      }
      const system = select(choices, campaign?.system_id);
      system.required = editableRules;
      system.disabled = !editableRules;
      const back = campaign ? () => campaignDetails(campaign.id) : campaigns;
      content.append(toolbar(action('← 返回', back, 'ghost')),
        form([label('战役名称', name), label('规则系统', system), label('简介与备团记录', summary)], async () => {
          const saved = await api(campaign ? campaignPath(campaign.id) : '/campaigns', campaign ? 'PUT' : 'POST',
            {title: name.value, system_id: system.value, summary: summary.value});
          await campaignDetails(saved.id);
        }));
    });
  }

  function campaignDetails(id) {
    return load('战役管理', () => api(campaignPath(id)), campaign => {
      heading.textContent = campaign.title;
      const back = () => campaignDetails(id);
      const draft = campaign.kind === 'draft';
      const actions = [action('← 战役管理', campaigns, 'ghost'), action('编辑战役', () => editCampaign(campaign))];
      actions.push(draft ? action('删除战役', async () => {
        if (!window.confirm('删除「' + campaign.title + '」的备团草稿？人物卡仍可在规则的人物卡池使用。')) return;
        await api(campaignPath(id), 'DELETE');
        await campaigns();
      }, 'danger') : action('标记结束', async () => {
        if (!window.confirm('将「' + campaign.title + '」移入战役档案库？')) return;
        await dependencies.api('/api/gm/campaigns/' + pathPart(id) + '/archive',
          {method:'PATCH', body:JSON.stringify({ended:true})});
        await campaigns();
      }));
      content.append(toolbar(...actions), element('p',
        [campaign.system_name || campaign.system_id || '规则未声明', draft ? '备团草稿' : '已装载战役'].join(' · '),
        'library-meta'));
      if (campaign.summary) {
        const summary = element('div', '', 'library-document bubble');
        dependencies.renderMarkdown(summary, campaign.summary);
        content.append(summary);
      }
      if (campaign.system_id) content.append(section('准备工作', workflowButtons(campaign.system_id, id)));
      if (draft) content.append(element('p', '完成战役资料交接后，可通过已装载战役的预检流程开团。', 'library-meta'));

      const cards = section('战役人物卡');
      if (campaign.system_id) cards.append(toolbar(
        action('新建人物卡', () => editCard(campaign.system_id, back, null, id), 'primary'),
        action('从人物卡池添加', () => chooseCard(campaign)),
      ));
      for (const card of campaign.cards) {
        const localCard = campaignPath(id) + '/cards/' + pathPart(card.id);
        const cast = campaign.cast.find(actor => actor.id === card.cast_id);
        const controls = [action('查看', () => viewCard(card, back)),
          action('编辑', () => editCard(campaign.system_id, back, card))];
        if (card.kind === 'npc') {
          controls.push(card.l3 ? action('卸载 L3', async () => {
            await api(localCard + '/l3', 'PUT', {loaded:false});
            await back();
          }) : action('装载 L3', () => chooseL3(campaign, card)));
        }
        controls.push(action('移出战役', async () => {
          if (!window.confirm('将「' + card.name + '」移出此战役？')) return;
          await api(localCard, 'DELETE');
          await back();
        }, 'danger'));
        cards.append(row(card.name, card.l3 ? (cast ? 'L3 · ' + cast.name : 'L3 · 待接入现场')
          : card.kind === 'npc' ? 'NPC' : '玩家角色', ...controls));
      }
      if (!campaign.cards.length) cards.append(element('p', '此战役还没有加入人物卡。'));
      content.append(cards);
      if (campaign.cast.length) {
        const cast = campaign.cast.map(actor => row(actor.name, actor.builtin_l3 ? '清单已登记 L3' : '清单人物'));
        content.append(section('已登记的现场人物', ...cast));
      }
      if (campaign.conversations.length) {
        const conversations = campaign.conversations.map(chat => row(chat.title, '', action('打开', async () => {
          dialog.close();
          await dependencies.openConversation(chat.id);
        })));
        content.append(section('战役对话', ...conversations));
      }
      if (campaign.files?.length) {
        const files = element('details', '', 'library-files');
        files.append(element('summary', '战役资料（' + campaign.file_count + '）'));
        for (const file of campaign.files) files.append(element('p', file));
        content.append(files);
      }
    });
  }

  function chooseCard(campaign) {
    return load('从人物卡池添加', () => api(rulePath(campaign.system_id) + '/cards'), ({cards}) => {
      const back = () => campaignDetails(campaign.id);
      content.append(action('← 返回战役', back, 'ghost'));
      const inCampaign = new Set(campaign.cards.map(card => card.id));
      const candidates = cards.filter(card => !inCampaign.has(card.id));
      if (!candidates.length) content.append(element('p', '没有可添加的人物卡。'));
      for (const card of candidates) {
        content.append(row(card.name, card.kind === 'pc' ? '玩家角色' : 'NPC', action('添加', async () => {
          await api(campaignPath(campaign.id) + '/cards/' + pathPart(card.id), 'PUT');
          await back();
        })));
      }
    });
  }

  function chooseL3(campaign, card) {
    openPage('装载 L3 · ' + card.name);
    const back = () => campaignDetails(campaign.id);
    const used = new Set(campaign.cards.filter(item => item.id !== card.id).map(item => item.cast_id));
    const options = campaign.cast.filter(actor => !used.has(actor.id)).map(actor => [actor.id, actor.name]);
    const actor = select([['', '待接入现场'], ...options], card.cast_id);
    content.append(toolbar(action('← 返回战役', back, 'ghost')),
      element('p', '选择已登记人物后，人物卡可用于其在场时的 L3 演绎流程。', 'library-meta'));
    if (!campaign.l3_available) content.append(element('p', '现场调用需要可用的 L3 模型配置。', 'library-meta'));
    content.append(form([label('现场人物', actor)], async () => {
      await api(campaignPath(campaign.id) + '/cards/' + pathPart(card.id) + '/l3', 'PUT',
        {loaded:true, cast_id:actor.value || null});
      await back();
    }));
  }

  window.TRPGWorkbench = {
    open(view, callbacks) {
      dependencies = callbacks;
      return (view === 'rules' ? rules : campaigns)();
    },
  };
})();
