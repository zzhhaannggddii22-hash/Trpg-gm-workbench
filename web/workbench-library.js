(() => {
  const root = '/api/workbench';
  const workflows = [
    ['character_creation', '建卡', '建卡。请先核对这套规则的版本和建卡步骤，然后协助我逐项确认。'],
    ['module_selection', '找模组', '找模组。请先确认我这桌的需求和可用资料。'],
    ['design', '设计模组', '模组设计。请先明确这次设计的目标和约束。'],
    ['prep', '备团', '备团。请先核对规则、现有材料与交接要求，列出待确认的资料。'],
  ];
  let dependencies, generation = 0;
  const covers = {
    blades_in_the_dark: ['blades_in_the_dark.webp', 'Blades in the Dark'],
    cairn: ['cairn.webp', 'Second Edition'],
    daggerheart: ['daggerheart.webp', 'Daggerheart'],
    mothership: ['mothership.webp', 'Player’s Survival Guide'],
    triangle_agency: ['triangle_agency.webp', 'Triangle Agency'],
    wildsea: ['wildsea.webp', 'The Wildsea'],
  };
  const page = document.getElementById('workbenchLibrary');
  page.innerHTML = '<div class="library-inner"><div class="library-breadcrumbs"></div><header class="sheet-header library-heading"><h1 id="libraryTitle"></h1></header><p class="library-status" role="status"></p><div class="library-content"></div></div>';
  const breadcrumbs = page.querySelector('.library-breadcrumbs');
  const heading = page.querySelector('h1');
  const status = page.querySelector('[role=status]');
  const content = page.querySelector('.library-content');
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
    breadcrumbs.replaceChildren();
    status.textContent = '';
    content.replaceChildren();
    page.scrollTop = 0;
    heading.tabIndex = -1;
    if (!page.hidden) heading.focus({preventScroll: true});
    return () => ticket === generation && !page.hidden;
  }

  function breadcrumb(label, back) {
    breadcrumbs.replaceChildren(action('‹ ' + label, back, 'ghost'));
  }

  function tabs(target, label, entries, selected = entries[0][0], activate = () => {}) {
    const bar = element('nav', '', 'library-tabs sheet-choices');
    bar.setAttribute('aria-label', label);
    for (const [index, [title, panel, trailing]] of entries.entries()) {
      const button = action(title, () => {
        entries.forEach(([, item], position) => {
          item.hidden = position !== index;
          bar.children[position].setAttribute('aria-pressed', String(position === index));
        });
        activate(title);
      }, 'ghost');
      if (trailing) button.classList.add('library-trailing-tab');
      button.setAttribute('aria-pressed', String(title === selected));
      panel.hidden = title !== selected;
      bar.append(button);
    }
    target.append(bar, ...entries.map(([, panel]) => panel));
    activate(selected);
    return title => {
      const index = entries.findIndex(([name]) => name === title);
      if (index >= 0 && bar.children[index].getAttribute('aria-pressed') !== 'true') bar.children[index].click();
    };
  }

  function bookCover(id, label) {
    const cover = element('div', '', 'library-book-cover');
    cover.dataset.system = id;
    const fallback = element('span', label);
    fallback.setAttribute('aria-hidden', 'true');
    cover.append(fallback);
    if (covers[id]) {
      const img = element('img');
      img.alt = '';
      img.addEventListener('load', () => { fallback.hidden = true; }, {once:true});
      img.src = '/rule-covers/' + covers[id][0];
      img.addEventListener('error', () => img.remove(), {once:true});
      cover.append(img);
    }
    return cover;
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

  async function update(request, next) {
    const ticket = generation;
    const result = await request;
    if (ticket === generation) return next(result);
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
    line.append(label);
    if (actions.length) line.append(toolbar(...actions));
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
    const ticket = generation;
    const conversation = await api('/authoring-conversations', 'POST', {
      system_id: systemId, workflow, campaign_id: campaignId, card_id: cardId,
    });
    if (ticket !== generation) return;
    await dependencies.openAuthoring(conversation.id, prompt);
  }

  function workflowButtons(systemId, campaignId, card) {
    return toolbar(...workflows.filter(([key]) => !card || key === 'character_creation')
      .map(([key, title, prompt]) => action(card ? '打开建卡对话' : title,
        () => authoring(systemId, key, prompt, campaignId))));
  }

  function rules() {
    return load('规则书架', () => api('/rules'), ({rules: items}) => {
      if (!items.length) {
        content.append(element('p', '暂无已装载的规则。'));
        return;
      }
      const shelf = element('div', '', 'library-bookshelf');
      for (const rule of items) {
        const chapter = action('', () => dependencies.navigate('rules', rule.id), 'library-book');
        const caption = element('div', '', 'library-book-label');
        caption.append(element('strong', rule.name));
        if (covers[rule.id] && covers[rule.id][1] !== rule.name) caption.append(element('small', covers[rule.id][1]));
        chapter.append(bookCover(rule.id, rule.name), caption);
        shelf.append(chapter);
      }
      content.append(shelf);
    });
  }

  function ruleDetails(id, selected = '概览') {
    return load('规则', () => api(rulePath(id)), rule => {
      const items = rule.campaigns || [];
      heading.textContent = rule.name;
      breadcrumb('规则书架', () => dependencies.navigate('rules'));
      const overview = element('div', '', 'library-details');
      const lookup = element('div', '', 'library-content');
      const teaching = ['mothership', 'triangle_agency', 'daggerheart', 'blades_in_the_dark', 'cairn'].includes(id)
        ? element('div', '', 'library-content') : null;
      if (!teaching) {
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
        lookup.append(section('查规则', searchForm, results));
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
        lookup.append(section('问规则', askForm, answer));
      }
      const info = section('准备工作', workflowButtons(id),
        toolbar(action('人物卡池', () => pool(id, rule.name), 'primary')));
      overview.append(bookCover(id, rule.name), info);
      if (items.length) info.append(section('使用此规则的战役',
        ...items.map(item => row(item.title, '', action('查看战役', () => dependencies.navigate('campaigns', item.id))))));
      const documents = rule.documents.map(file => row(file.path, file.readable ? '' : 'PDF · 本地资料',
        ...(file.readable ? [action('阅读', () => readDocument(rule, file.path))] : [])));
      const references = section('已装载资料', ...(documents.length ? documents : [element('p', '暂无可列出的规则资料。')]));
      const entries = [['概览', overview], ['查阅规则', lookup], ['本地资料', references]];
      if (teaching) entries.push(['教学', teaching, true]);
      const activate = tabs(content, '规则详情', entries, selected, name => {
        const panel = name === '查阅规则' ? lookup : name === '教学' ? teaching : null;
        if (!teaching || !panel) return;
        if (window.TRPGRules) window.TRPGRules.mount(dependencies.api, panel, id,
          name === '教学' ? 'teaching' : 'lookup', () => activate('查阅规则'));
        else panel.replaceChildren(element('p', rule.name + '规则台暂时无法加载，请刷新页面。'));
      });
    });
  }

  function readDocument(rule, path) {
    return load(rule.name, () => api(rulePath(rule.id) + '/document?path=' + pathPart(path)), document => {
      const body = element('article', '', 'library-document bubble');
      dependencies.renderMarkdown(body, document.content);
      breadcrumb(rule.name, () => ruleDetails(rule.id));
      content.append(section(path, body));
      if (document.truncated) content.append(element('p', '已显示前 200,000 个字符。'));
    });
  }

  function pool(systemId, name) {
    return load(name + ' · 人物卡池', () => api(rulePath(systemId) + '/cards'), ({cards, registered_cards: registered = []}) => {
      const back = () => pool(systemId, name);
      breadcrumb(name, () => ruleDetails(systemId));
      content.append(toolbar(action('新建人物卡', () => editCard(systemId, back), 'primary')),
      workflowButtons(systemId, null, true));
      if (registered.length) content.append(section('战役人物卡', characterGrid(registered, back)));
      if (!cards.length && !registered.length) content.append(element('p', '此规则的人物卡池为空。'));
      for (const card of cards) {
        const cardPath = rulePath(systemId) + '/cards/' + pathPart(card.id);
        content.append(row(card.name, card.kind === 'pc' ? '玩家角色' : 'NPC',
          action('查看', () => viewCard(card, back)), action('编辑', () => editCard(systemId, back, card)),
          action('删除', async () => {
            if (!window.confirm('从人物卡池删除「' + card.name + '」？')) return;
            await update(api(cardPath, 'DELETE'), back);
          }, 'danger')));
      }
    });
  }

  function characterGrid(cards, back) {
    const grid = element('div', '', 'library-campaign-grid library-character-grid');
    for (const {sheet, system_id: systemId, campaign_title: campaignTitle, localCard} of cards) {
      const entry = action('', () => {
        if (localCard) {
          viewCard(localCard, back);
        } else {
          openPage(sheet.name);
          breadcrumb('返回人物列表', back);
          window.TRPGWorkspace.renderSheet(content, sheet, systemId, dependencies.markdown);
        }
      }, 'library-campaign-card library-character-card');
      const identity = sheet.identity || {};
      const label = sheet.is_l3 ? 'L3 NPC' : sheet.role === 'npc' ? 'NPC' : '玩家角色';
      const detail = [identity['职业'] || identity.Playbook || identity['职类'] || identity['ARC'],
        identity['等级'] && (/^\d+$/.test(identity['等级']) ? identity['等级'] + ' 级' : identity['等级'])].filter(Boolean).join(' · ');
      entry.append(element('small', label), element('strong', sheet.name));
      if (detail) entry.append(element('span', detail));
      if (campaignTitle) entry.append(element('span', campaignTitle));
      grid.append(entry);
    }
    return grid;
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
        await update(api(target, card ? 'PUT' : 'POST', {name: name.value, kind: kind.value, profile: profile.value}), back);
      }));
  }

  function campaigns() {
    return load('战役管理', () => api('/campaigns'), ({campaigns: items}) => {
      content.append(toolbar(action('新建战役', () => editCampaign(), 'primary'),
        action('战役档案库', archives)));
      if (!items.length) content.append(element('p', '暂无战役。'));
      const grid = element('div', '', 'library-campaign-grid');
      for (const item of items) {
        const state = {draft: '备团草稿', test: '测试战役'}[item.kind] || '已装载战役';
        const entry = action('', () => dependencies.navigate('campaigns', item.id), 'library-campaign-card');
        const title = element('strong', item.title);
        entry.append(element('small', state), title, element('span', item.system_name || item.system_id || '规则未声明'));
        grid.append(entry);
      }
      content.append(grid);
    });
  }

  function archives() {
    return load('战役档案库', () => dependencies.api('/api/gm/campaign-management'), ({archived}) => {
      breadcrumb('战役管理', campaigns);
      if (!archived.length) content.append(element('p', '暂无已结束的战役。'));
      const grid = element('div', '', 'library-campaign-grid');
      for (const item of archived) {
        const entry = action('', () => archiveDetails(item), 'library-campaign-card');
        entry.append(element('small', '已结束'), element('strong', item.title),
          element('span', [item.system_name, new Date(item.ended_at).toLocaleDateString()].filter(Boolean).join(' · ')));
        grid.append(entry);
      }
      content.append(grid);
    });
  }

  function archiveDetails(item) {
    const path = '/api/gm/campaigns/' + pathPart(item.id) + '/archive';
    return load(item.title, () => dependencies.api(path), ({files, conversations}) => {
      breadcrumb('战役档案库', archives);
      content.append(toolbar(action('恢复战役', async () => {
        await update(dependencies.api(path, {method:'PATCH', body:JSON.stringify({ended:false})}), campaigns);
      }), action('重命名', () => {
        openPage('重命名战役');
        breadcrumb('战役档案', () => archiveDetails(item));
        const name = input(item.title);
        name.required = true;
        content.append(form([label('战役名称', name)], async () => {
          await update(dependencies.api('/api/gm/campaigns/' + pathPart(item.id) + '/title',
            {method:'PATCH', body:JSON.stringify({title:name.value})}), result =>
            archiveDetails({...item, title:result.title}));
        }));
      })));
      const docs = files.map(file => row(file, '', action('阅读', () =>
        load(file, () => dependencies.api(path + '?path=' + pathPart(file)), result => {
          breadcrumb('战役档案', () => archiveDetails(item));
          const body = element('article', '', 'library-document bubble');
          dependencies.renderMarkdown(body, result.content);
          content.append(body);
          if (result.truncated) content.append(element('p', '已显示前 200,000 个字符。'));
        }))));
      const chats = conversations.map(chat => row(chat.title, '', action('打开', () => dependencies.openConversation(chat.id))));
      content.append(section('战役资料', ...(docs.length ? docs : [element('p', '暂无战役资料。')])),
        section('战役对话', ...(chats.length ? chats : [element('p', '暂无战役对话。')])));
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
      breadcrumb(campaign?.title || '战役管理', back);
      const fields = form([label('战役名称', name), label('规则系统', system), label('简介与备团记录', summary)], async () => {
        await update(api(campaign ? campaignPath(campaign.id) : '/campaigns', campaign ? 'PUT' : 'POST',
          {title: name.value, system_id: system.value, summary: summary.value}), saved => campaignDetails(saved.id));
      });
      const overview = element('div', '', 'library-content');
      overview.append(section('战役信息', fields));
      tabs(content, '战役详情', [['概览', overview]]);
    });
  }

  function campaignDetails(id, tab = '概览') {
    return load('战役管理', () => api(campaignPath(id)), campaign => {
      heading.textContent = campaign.title;
      const back = () => campaignDetails(id, '人物');
      const draft = campaign.kind === 'draft';
      breadcrumb('战役管理', () => dependencies.navigate('campaigns'));
      const actions = [action('编辑战役', () => editCampaign(campaign))];
      actions.push(draft ? action('删除战役', async () => {
        if (!window.confirm('删除「' + campaign.title + '」的备团草稿？人物卡仍可在规则的人物卡池使用。')) return;
        await update(api(campaignPath(id), 'DELETE'), campaigns);
      }, 'danger') : action('标记结束', async () => {
        if (!window.confirm('将「' + campaign.title + '」移入战役档案库？')) return;
        await update(dependencies.api('/api/gm/campaigns/' + pathPart(id) + '/archive',
          {method:'PATCH', body:JSON.stringify({ended:true})}), campaigns);
      }));
      content.append(toolbar(...actions), element('p',
        [campaign.system_name || campaign.system_id || '规则未声明', draft ? '备团草稿' : '已装载战役'].join(' · '),
        'library-meta'));
      const overview = element('div', '', 'library-content');
      const materials = element('div', '', 'library-content');
      const conversationPanel = element('div', '', 'library-content');
      if (campaign.summary) {
        const summary = element('div', '', 'library-document bubble');
        dependencies.renderMarkdown(summary, campaign.summary);
        overview.append(section('简介与备团记录', summary));
      }
      if (campaign.system_id) overview.append(section('准备工作', workflowButtons(campaign.system_id, id)));
      if (draft) overview.append(element('p', '完成战役资料交接后，可通过已装载战役的预检流程开团。', 'library-meta'));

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
            await update(api(localCard + '/l3', 'PUT', {loaded:false}), back);
          }) : action('装载 L3', () => chooseL3(campaign, card)));
        }
        controls.push(action('移出战役', async () => {
          if (!window.confirm('将「' + card.name + '」移出此战役？')) return;
          await update(api(localCard, 'DELETE'), back);
        }, 'danger'));
        cards.append(row(card.name, card.l3 ? (cast ? 'L3 · ' + cast.name : 'L3 · 待接入现场')
          : card.kind === 'npc' ? 'NPC' : '玩家角色', ...controls));
      }
      const people = element('div', '', 'library-content');
      const registered = campaign.registered_sheets || [];
      const entries = registered.map(sheet => ({sheet, system_id: campaign.system_id}));
      if (registered.length) people.append(section('已登记人物', characterGrid(entries, back)));
      if (!draft) {
        const names = new Set(registered.map(sheet => sheet.name));
        for (const card of campaign.cards) {
          if (names.has(card.name) || (card.kind !== 'pc' && !card.l3)) continue;
          entries.push({localCard: card, sheet: {
            name: card.name, role: card.kind, is_l3: Boolean(card.l3),
          }});
        }
        if (entries.length) overview.append(section('玩家角色与 L3 NPC', characterGrid(entries, back)));
      }
      if (!campaign.cards.length && !registered.length) cards.append(element('p', '此战役还没有加入人物卡。'));
      people.append(cards);
      const names = new Set(registered.map(sheet => sheet.name));
      const otherCast = campaign.cast.filter(actor => !names.has(actor.name));
      if (otherCast.length) {
        const cast = otherCast.map(actor => row(actor.name, actor.builtin_l3 ? '清单已登记 L3' : '清单人物'));
        people.append(section('其他现场人物', ...cast));
      }
      const conversations = campaign.conversations.map(chat => row(chat.title, chat.archived_at ? '已归档' : '',
        action('打开', () => dependencies.openConversation(chat.id))));
      conversationPanel.append(section('战役对话',
        ...(conversations.length ? conversations : [element('p', '暂无战役对话。')])));
      if (campaign.files?.length) {
        const files = element('details', '', 'library-files');
        files.open = true;
        files.append(element('summary', '战役资料（' + campaign.file_count + '）'));
        for (const file of campaign.files) files.append(element('p', file));
        materials.append(files);
      } else {
        materials.append(section('战役资料', element('p', '暂无战役资料。')));
      }
      if (!overview.children.length) overview.append(element('p', '暂无战役简介。'));
      const campaignTabs = [['概览', overview], ['人物', people]];
      if (campaign.system_id === 'blades_in_the_dark') {
        const crew = element('div', '', 'library-content');
        if (campaign.crew) {
          const article = element('article', '', 'workspace-sheet-copy library-crew-sheet');
          dependencies.renderMarkdown(article, campaign.crew.markdown);
          article.querySelector('h1')?.remove();
          const stats = element('dl', '', 'sheet-stat-grid');
          for (const table of article.querySelectorAll('table')) {
            for (const row of table.querySelectorAll('tbody tr')) {
              const [name, value] = row.cells;
              if (!name || !value ||
                  !/^(Tier|Hold|Rep|Heat|Wanted Level|Crew XP|Coin|Turf|Vault Capacity|Claims)$/.test(name.textContent.trim())) continue;
              const tile = element('div', '', 'sheet-stat');
              tile.append(element('dt', name.textContent), element('dd', value.textContent));
              stats.append(tile);
              row.remove();
            }
            if (!table.querySelector('tbody tr')) table.remove();
          }
          const heading = element('header', '', 'sheet-header');
          heading.append(element('h2', campaign.crew.title));
          const crewCard = section('团队卡', heading);
          if (stats.childElementCount) crewCard.append(stats);
          crewCard.append(article);
          crew.append(crewCard);
        } else {
          crew.append(section('团队卡', element('p', '暂无已登记的团队卡。')));
        }
        campaignTabs.push(['团队', crew]);
      }
      campaignTabs.push(['对话', conversationPanel], ['资料', materials, true]);
      tabs(content, '战役详情', campaignTabs, tab);
    });
  }

  function chooseCard(campaign) {
    return load('从人物卡池添加', () => api(rulePath(campaign.system_id) + '/cards'), ({cards}) => {
      const back = () => campaignDetails(campaign.id, '人物');
      content.append(action('← 返回战役', back, 'ghost'));
      const inCampaign = new Set(campaign.cards.map(card => card.id));
      const candidates = cards.filter(card => !inCampaign.has(card.id));
      if (!candidates.length) content.append(element('p', '没有可添加的人物卡。'));
      for (const card of candidates) {
        content.append(row(card.name, card.kind === 'pc' ? '玩家角色' : 'NPC', action('添加', async () => {
          await update(api(campaignPath(campaign.id) + '/cards/' + pathPart(card.id), 'PUT'), back);
        })));
      }
    });
  }

  function chooseL3(campaign, card) {
    openPage('装载 L3 · ' + card.name);
    const back = () => campaignDetails(campaign.id, '人物');
    const used = new Set(campaign.cards.filter(item => item.id !== card.id).map(item => item.cast_id));
    const options = campaign.cast.filter(actor => !used.has(actor.id)).map(actor => [actor.id, actor.name]);
    const actor = select([['', '待接入现场'], ...options], card.cast_id);
    content.append(toolbar(action('← 返回战役', back, 'ghost')),
      element('p', '选择已登记人物后，人物卡可用于其在场时的 L3 演绎流程。', 'library-meta'));
    if (!campaign.l3_available) content.append(element('p', '现场调用需要可用的 L3 模型配置。', 'library-meta'));
    content.append(form([label('现场人物', actor)], async () => {
      await update(api(campaignPath(campaign.id) + '/cards/' + pathPart(card.id) + '/l3', 'PUT',
        {loaded:true, cast_id:actor.value || null}), back);
    }));
  }

  window.TRPGWorkbench = {
    leave() {
      generation++;
    },
    open(view, callbacks, id, tab) {
      dependencies = callbacks;
      if (view === 'rules') return id ? ruleDetails(id, tab === 'lookup' ? '查阅规则' : '概览') : rules();
      return id ? campaignDetails(id) : campaigns();
    },
  };
})();
