import * as mothership from './mothership-lessons.js';
import * as triangle from './triangle-lessons.js';
import * as daggerheart from './daggerheart-lessons.js';
import * as blades from './blades-lessons.js';
import * as cairn from './cairn-lessons.js';
import {classes as daggerheartClasses, classSource, subclassNames} from './daggerheart-classes.js';
import {bindDomains} from './daggerheart-domains.js';

const systems = {
  mothership: {
    ...mothership, name: '母舰', version: '1E', book: '玩家生存指南',
    root: '/api/rules/mothership', topics: ['属性检定', '豁免', '优劣势', '压力', '惊恐', '护甲', '损伤', '休息'],
    prompt: '例如：压力是 8，惊恐骰也掷出 8，算通过吗？',
  },
  triangle_agency: {
    ...triangle, name: '三角机构', version: '中文 v22', book: '中文 v22 主规则书',
    root: '/api/workbench/rules/triangle_agency',
    topics: ['请求机构', '素质保证', '力竭', '混沌', '三重升华', '人寿保单', '松散端', '幕间'],
    prompt: '例如：花 QA 凑出三个 3，会触发三重升华吗？',
  },
  daggerheart: {
    ...daggerheart, classProfiles: daggerheartClasses, name: '匕首之心', version: '中文 1.3 · 核心', book: '匕首之心',
    root: '/api/workbench/rules/daggerheart',
    topics: ['二元骰', '希望与恐惧', '反应掷骰', '护甲', '休整', '领域卡', '升级', '死亡行动'],
    prompt: '例如：阈值是 8/16，受到 16 点伤害，花一格护甲后标几格生命？',
    referenceLinks: [['中文 HTML SRD', daggerheart.guide], ['英文 SRD 2.0', 'https://www.daggerheart.com/srd/']],
  },
  blades_in_the_dark: {
    ...blades, name: '暗夜刀锋', version: '中文 V1.3 · 核心', book: '暗夜刀锋',
    root: '/api/workbench/rules/blades_in_the_dark',
    topics: ['情势与效果', '行动骰', '抵抗与压力', '切入', '闪回', '休整', '盯迫', '团伙成长'],
    prompt: '例如：行动掷出 4/5，抵抗后果后，还能保留已经取得的成果吗？',
  },
  cairn: {
    ...cairn, name: 'Cairn', version: '第二版', book: 'Cairn 2e',
    root: '/api/workbench/rules/cairn',
    topics: ['属性豁免', '攻击与护甲', '伤疤', '库存与疲劳', '地城事件', '荒野旅行', '法术书', '休整'],
    prompt: '例如，3 HP 的角色受了 4 点伤害，去掉 1 点护甲后怎么结算？',
  },
};
let activeDesk;

function createDesk(id) {
const {guide, playerAids, playerSheet, wardenScreen, lessons, coreLessonCount, ruleTables,
  name, version, book, root, topics, prompt, archiveSource, onlineReference, classProfiles, referenceLinks, tableLinks} = systems[id];
const hasDomains = id === 'daggerheart';
const progressKey = 'trpg-' + id + '-lesson-progress';
const lifecycle = new AbortController();
const desk = document.createElement('section');
desk.className = 'rules-desk';
desk.setAttribute('aria-labelledby', 'ruleDeskTitle');
desk.innerHTML = `
  <header class="dialog-head">
    <div><h2 id="ruleDeskTitle">${name} <small>${version}</small></h2></div>
    <div class="rules-header-actions">
      <button type="button" class="ghost danger" data-reset-progress aria-haspopup="dialog" hidden disabled>清空课程记录</button>
    </div>
  </header>
  <div class="rules-tabs" role="tablist" aria-label="规则功能">
    <button type="button" role="tab" id="rules-search-tab" aria-controls="rules-search" aria-selected="true">查找</button>
    <button type="button" role="tab" id="rules-ask-tab" aria-controls="rules-ask" aria-selected="false" tabindex="-1">询问</button>

    <button type="button" role="tab" id="rules-tables-tab" aria-controls="rules-tables" aria-selected="false" tabindex="-1">表格</button>
    ${classProfiles ? '<button type="button" role="tab" id="rules-classes-tab" aria-controls="rules-classes" aria-selected="false" tabindex="-1">职业</button>' : ''}
    ${hasDomains ? '<button type="button" role="tab" id="rules-domains-tab" aria-controls="rules-domains" aria-selected="false" tabindex="-1">领域</button>' : ''}
    ${archiveSource ? '<button type="button" role="tab" id="rules-playwall-tab" aria-controls="rules-playwall" aria-selected="false" tabindex="-1">Playwall</button>' : ''}
  </div>
  ${archiveSource ? `<div class="rules-playwall-scope"><label>查阅范围 <select data-playwall-scope><option value="">独立查阅</option></select></label></div>` : ''}
  <div class="rules-panel" id="rules-search" role="tabpanel" aria-labelledby="rules-search-tab">
    <form class="rules-query" data-search>
      <label for="rules-keyword">查找${name}规则</label>
      <div><input id="rules-keyword" type="search" maxlength="300" placeholder="例如：${topics.slice(0, 3).join('、')}" required>
      <button type="submit" class="primary">查找</button></div>
    </form>
    <div class="rules-chips" aria-label="常用主题">
      ${topics.map(topic => `<button type="button" class="ghost" aria-pressed="false">${topic}</button>`).join('')}
    </div>
    <p data-search-status role="status"></p><div data-results></div>
  </div>
  <div class="rules-panel" id="rules-ask" role="tabpanel" aria-labelledby="rules-ask-tab" hidden>
    <form class="rules-query" data-ask>
      <label for="rules-question">你想问什么？</label>
      ${archiveSource ? '<small>涉及未解锁档案的回答会折叠。规则模型会收到问题与匹配的规则片段。</small>' : ''}
      <textarea id="rules-question" rows="3" maxlength="300" placeholder="${prompt}" required></textarea>
      <div class="rules-ask-actions">
        <button type="submit" class="primary" disabled>询问</button>
        <button type="button" class="ghost" data-open-config aria-haspopup="dialog">API 配置</button>
      </div>
    </form>
    <p data-ask-status role="status"></p><div data-answer></div>
  </div>
  <div class="rules-panel" id="rules-learn" aria-label="教学" hidden>
    <div class="rules-course">
      <label for="rules-lesson-picker">课程</label><select id="rules-lesson-picker"></select>
      <progress max="${coreLessonCount}" aria-label="核心课进度"></progress>
      <div class="rules-progress-row">
        <small data-progress role="status"></small>
      </div>
    </div>
    <article data-lesson></article>
    <footer class="rules-course-nav">
      <button type="button" data-previous>上一课</button><button type="button" class="primary" data-next>下一课</button>
    </footer>
  </div>
  <div class="rules-panel" id="rules-tables" role="tabpanel" aria-labelledby="rules-tables-tab" hidden>
    <nav class="rules-table-index" aria-labelledby="rules-table-index-title">
      <h3 id="rules-table-index-title">表格索引与来源</h3>
      <div data-table-index></div>
      <details class="rules-table-pdf" ${archiveSource || onlineReference ? 'hidden' : ''}>
        <summary>在本页查看自己的《玩家生存指南》PDF</summary>
        <p>选一次本机 PDF，就能在各表下查看对应的印刷页。文件由当前浏览器读取。</p>
        <label>本地 PDF <input type="file" data-table-pdf accept=".pdf,application/pdf"></label>
        <label>页码偏移 <input type="number" data-table-offset value="0" step="1" aria-describedby="rules-table-offset-tip"></label>
        <small id="rules-table-offset-tip">例如纸本第 7 页对应 PDF 第 8 页时填 1。</small>
      </details>
    </nav>
    <label class="rules-table-filter">查表名<input type="search" data-table-filter placeholder="中文、英文或拼音首字母"></label>
    <div id="rules-table-list" data-tables></div>
    <p role="status" data-table-empty hidden>没有找到匹配的表格。</p>
  </div>
  ${classProfiles ? '<section class="rules-panel rules-classes" id="rules-classes" role="tabpanel" aria-labelledby="rules-classes-tab" hidden></section>' : ''}
  ${hasDomains ? '<section class="rules-panel rules-classes" id="rules-domains" role="tabpanel" aria-labelledby="rules-domains-tab" hidden></section>' : ''}
  ${archiveSource ? `<section class="rules-panel rules-playwall-archive" id="rules-playwall" role="tabpanel" aria-labelledby="rules-playwall-tab" hidden>
    <header class="rules-playwall-intro">
      <h3>Playwall 档案</h3>
      <p>名称本身可能包含剧透。打开封存正文前，请核对角色取得的阅读权限。</p>
    </header>
    <div class="rules-playwall-controls">
      <label>查档案 <input type="search" data-playwall-filter placeholder="代码或名称"></label>
      <label>状态 <select data-playwall-state><option value="">全部</option><option value="unlocked">已解锁</option><option value="locked">已封存</option></select></label>
      <div><button type="button" data-playwall-all>全部解锁</button> <button type="button" class="ghost" data-playwall-clear>全部取消解锁</button></div>
    </div>
    <p role="status" data-playwall-status></p>
    <div class="rules-playwall-list" data-playwall-documents></div>
  </section>` : ''}`;
const configDialog = document.createElement('dialog');
configDialog.className = 'dialog rules-subdialog';
configDialog.setAttribute('aria-labelledby', 'rules-config-title');
configDialog.innerHTML = `
  <div class="dialog-head"><span id="rules-config-title">规则问答 API 配置</span></div>
  <div class="dialog-body">
    <p data-config-status role="status"></p>
    <dl data-config-checks></dl>
    <p>在运行工作台的电脑上编辑 <code>.env</code>，保存后重启工作台服务。API 服务会收到你的问题和匹配到的规则片段。</p>
    <pre>RULES_BASE_URL=https://你的服务地址/v1
RULES_API_MODE=chat_completions
RULES_MODEL=服务商提供的模型 ID
RULES_API_KEY=你的密钥</pre>
    <p>接口模式支持 <code>chat_completions</code> 和 <code>responses</code>。</p>
  </div>
  <form method="dialog" class="dialog-foot"><button autofocus>关闭</button></form>`;
const resetDialog = document.createElement('dialog');
resetDialog.className = 'dialog rules-subdialog';
resetDialog.setAttribute('aria-labelledby', 'rules-reset-title');
resetDialog.setAttribute('aria-describedby', 'rules-reset-message');
resetDialog.innerHTML = `
  <div class="dialog-head"><span id="rules-reset-title">清空课程记录？</span></div>
  <div class="dialog-body">
    <p id="rules-reset-message">清空后，本浏览器的核心课和选修课都会恢复为未完成。</p>
    <p data-reset-error role="alert" hidden></p>
  </div>
  <div class="dialog-foot">
    <form method="dialog"><button autofocus>取消</button></form>
    <button type="button" class="danger" data-confirm-reset>确认清空</button>
  </div>`;
document.body.append(configDialog, resetDialog);

const find = selector => desk.querySelector(selector);
const tabs = [...desk.querySelectorAll('[role=tab]')];
let request;
let generation = 0;
let configRequest;
let showLookup = () => {};

function make(tag, text, className) {
  const node = document.createElement(tag);
  if (text) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function showTab(tab, focus = false) {
  for (const item of tabs) {
    const active = item === tab;
    item.setAttribute('aria-selected', String(active));
    item.tabIndex = active ? 0 : -1;
    find('#' + item.getAttribute('aria-controls')).hidden = !active;
  }
  find('.rules-tabs').hidden = false;
  find('#rules-learn').hidden = true;
  find('[data-reset-progress]').hidden = true;
  showLookup();
  if (focus) tab.focus();
  if (tab.id === 'rules-ask-tab') refreshConfig();
  if (tab.id === 'rules-playwall-tab') playwall.refresh();
  if (tab.id === 'rules-domains-tab') openDomains();
}

for (const [index, tab] of tabs.entries()) {
  tab.addEventListener('click', () => showTab(tab));
  tab.addEventListener('keydown', event => {
    const offsets = {ArrowLeft: (index + tabs.length - 1) % tabs.length,
      ArrowRight: (index + 1) % tabs.length, Home: 0, End: tabs.length - 1};
    if (event.key in offsets) {
      event.preventDefault();
      showTab(tabs[offsets[event.key]], true);
    }
  });
}
const tableName = table => table.zh + '[' + table.en + ']';
const tableFilter = find('[data-table-filter]');
const tableContainer = find('[data-tables]');
const tableIndex = find('[data-table-index]');
const tableOffset = find('[data-table-offset]');
const pdfSettings = find('.rules-table-pdf');
const pinyin = new Intl.Collator('zh-CN-u-co-pinyin');
const sortedTables = [...ruleTables].sort((a, b) =>
  a.initial.localeCompare(b.initial) || pinyin.compare(a.zh, b.zh));
let rulePdfUrl;
let pendingPdfEntry;

function tableLink(text, href) {
  const link = make('a', text);
  Object.assign(link, {href, target: '_blank', rel: 'noopener noreferrer'});
  return link;
}

function renderTableRows(entry) {
  const table = make('table');
  const header = table.createTHead().insertRow();
  for (const column of entry.columns) {
    const cell = make('th', column);
    cell.scope = 'col';
    header.append(cell);
  }
  const body = table.createTBody();
  for (const values of entry.rows) {
    const row = body.insertRow();
    for (const value of values) row.insertCell().textContent = value;
  }
  const wrap = make('div', '', 'rules-table-data');
  table.setAttribute('aria-labelledby', 'rules-table-title-' + entry.id);
  wrap.append(table);
  return wrap;
}

function tablePdfSources(entry) {
  const page = parseInt(entry.pages, 10) + (Number(tableOffset.value) || 0);
  const options = [];
  if (rulePdfUrl && Number.isInteger(page) && page >= 1) {
    options.push(['本地原书', rulePdfUrl + '#page=' + page + '&view=FitH']);
  }
  if (entry.screen) options.push(['官方监守屏', wardenScreen + '#page=' + entry.screen + '&view=FitH']);
  if (entry.sheet) options.push(['官方角色卡', playerSheet + '#view=FitH']);
  return options;
}

function renderTableSource(entry) {
  const container = make('div', '', 'rules-table-original');
  if (entry.source) {
    container.append(tableLink('查看来源 · ' + entry.pages, entry.source));
    return container;
  }
  if (archiveSource) return container;
  const sources = tablePdfSources(entry);
  if (!sources.length) {
    const button = make('button', '载入本地 PDF 原表', 'ghost');
    button.type = 'button';
    button.onclick = () => {
      pendingPdfEntry = entry.id;
      pdfSettings.open = true;
      const file = find('[data-table-pdf]');
      file.focus();
      file.click();
    };
    container.append(button);
    return container;
  }
  const details = make('details');
  details.append(make('summary', '在本页查看完整原表'));
  const links = make('div', '', 'rules-lesson-sources');
  const preview = make('div');
  for (const [label, href] of sources) links.append(tableLink('在新页打开' + label, href));
  details.append(preview, links);
  details.addEventListener('toggle', () => {
    if (!details.open) {
      preview.replaceChildren();
      return;
    }
    if (preview.firstChild) return;
    // Keep only the open PDF preview in memory. Multiple PDF frames quickly fill a phone screen.
    for (const open of tableContainer.querySelectorAll('.rules-table-original details[open]')) {
      if (open !== details) {
        open.open = false;
        open.querySelector('iframe')?.remove();
      }
    }
    const frame = make('iframe');
    frame.title = tableName(entry) + ' PDF 原表';
    frame.src = sources[0][1];
    preview.append(frame);
  });
  container.append(details);
  return container;
}

function refreshTableSources() {
  for (const entry of sortedTables) {
    const card = find('#rules-table-' + entry.id);
    if (card) card.querySelector('.rules-table-original').replaceWith(renderTableSource(entry));
  }
}

function renderTableIndex() {
  const query = tableFilter.value.trim().toLowerCase();
  tableContainer.replaceChildren();
  let group;
  for (const entry of sortedTables) {
    if (!tableName(entry).toLowerCase().includes(query) && entry.initial.toLowerCase() !== query) continue;
    if (group?.dataset.initial !== entry.initial) {
      group = make('section', '', 'rules-table-group');
      group.dataset.initial = entry.initial;
      group.append(make('h3', entry.initial));
      tableContainer.append(group);
    }
    const card = make('article', '', 'rules-source rules-table-entry');
    card.id = 'rules-table-' + entry.id;
    const title = make('h4', tableName(entry));
    title.id = 'rules-table-title-' + entry.id;
    title.tabIndex = -1;
    card.append(title);
    if (entry.summary) card.append(make('p', entry.summary));
    if (entry.rows) card.append(renderTableRows(entry));
    if (entry.dice) {
      const row = {id: entry.id, columns: ['查表用骰', '结果范围'],
        rows: [[entry.dice, entry.dice === '1d10' ? '00–09' : '00–99']]};
      card.append(renderTableRows(row));
    }
    card.append(renderTableSource(entry));
    group.append(card);
  }
  find('[data-table-empty]').hidden = Boolean(group);
}

function renderTableSourcesIndex() {
  const list = make('ul');
  for (const entry of sortedTables) {
    const item = make('li');
    const button = make('button', tableName(entry), 'ghost');
    button.type = 'button';
    button.onclick = () => showRulesTable(entry.id);
    item.append(button, make('small', citation(entry.pages)));
    list.append(item);
  }
  const links = make('div', '', 'rules-lesson-sources');
  if (referenceLinks) links.append(...referenceLinks.map(([label, url]) => tableLink(label, url)));
  else if (archiveSource) links.append(make('span', '来源为中文 v22 主规则书。'));
  else links.append(tableLink('官方《玩家生存指南》', guide), tableLink('官方玩家辅助资料', playerAids));
  tableIndex.append(list, links);
}

tableFilter.addEventListener('input', renderTableIndex);
tableOffset.addEventListener('input', refreshTableSources);
find('[data-table-pdf]').addEventListener('change', event => {
  const file = event.target.files[0];
  if (rulePdfUrl) URL.revokeObjectURL(rulePdfUrl);
  rulePdfUrl = file ? URL.createObjectURL(file) : undefined;
  refreshTableSources();
  if (rulePdfUrl && pendingPdfEntry) {
    showRulesTable(pendingPdfEntry, true);
    pendingPdfEntry = undefined;
  }
});
renderTableIndex();
renderTableSourcesIndex();

function showRulesTable(id, openSource = false) {
  showTab(find('#rules-tables-tab'));
  if (tableFilter.value) {
    tableFilter.value = '';
    renderTableIndex();
  }
  const card = find('#rules-table-' + id);
  const source = card.querySelector('.rules-table-original details');
  if (source && (openSource || !ruleTables.find(entry => entry.id === id).rows)) source.open = true;
  card.querySelector('h4').focus({preventScroll: true});
  card.scrollIntoView({block: 'start'});
}

function sourceCard(source, expand = false) {
  const result = make('details', '', source.code ? 'rules-source rules-playwall-result' : 'rules-source');
  result.open = expand && !source.locked;
  const summary = make('summary', source.title);
  summary.append(make('small', source.locked ? 'Playwall · 未解锁 · 展开会剧透' :
    source.code ? 'Playwall · 已解锁' : source.path + ' · 第 ' + source.line + ' 行'));
  result.append(summary);
  if (source.code) {
    const excerpt = make('div', source.excerpt || '原文暂时不可用。', 'rules-excerpt');
    if (source.locked) {
      const sync = () => result.open ? result.append(excerpt) : excerpt.remove();
      result.addEventListener('toggle', sync);
      sync();
    } else result.append(excerpt);
    const action = make('button', '前往此档案', 'ghost');
    action.type = 'button';
    action.onclick = () => openPlaywall(source.code);
    result.append(action);
    return result;
  }
  result.append(make('div', source.excerpt, 'rules-excerpt'));
  if (archiveSource || onlineReference) {
    const links = make('div', '', 'rules-lesson-sources');
    const tableTests = tableLinks || (onlineReference ? [
      [/动作掷骰|二元骰|关键成功|DH-ACTION/i, ['roll']],
      [/希望|恐惧|聚焦|HOPE-FEAR/i, ['resources']],
      [/反应掷骰|协作|接力|GROUP|REACTION/i, ['cooperation']],
      [/护甲|阈值|DAMAGE/i, ['damage']], [/休整|短休|长休|REST/i, ['rest']],
      [/升级|位阶|LEVEL-UP/i, ['tier', 'advancement']], [/死亡|DEATH/i, ['death']],
      [/领域卡|DOMAIN/i, ['loadout']], [/职业|Class/i, ['classes']],
    ] : [
      [/请求机构|默认失败/, ['agency']], [/力竭|混沌|素质保证/, ['results', 'qa', 'triscendence']],
      [/人寿保单|伤害/, ['harm', 'loose']], [/工作生活|Playwall/i, ['time']],
      [/冲突/, ['conflict']], [/ARC|异常能力/, ['arc']],
    ]);
    for (const [test, ids] of tableTests) if (test.test(source.title)) addTableShortcuts(links, ids);
    if (links.childElementCount) result.append(links);
  }
  return result;
}

const searchForm = find('[data-search]');
const keyword = find('#rules-keyword');
const chips = [...desk.querySelectorAll('.rules-chips button')];
function updateChips() {
  for (const chip of chips) chip.setAttribute('aria-pressed', String(chip.textContent === keyword.value.trim()));
}
keyword.addEventListener('input', updateChips);
async function searchRules(event) {
  event.preventDefault();
  const query = keyword.value.trim();
  if (!query) return;
  updateChips();
  const token = ++generation;
  const status = find('[data-search-status]');
  const results = find('[data-results]');
  results.replaceChildren();
  status.textContent = '正在查找…';
  try {
    const data = await request(root + '/search?q=' + encodeURIComponent(query) + scopeParameter());
    if (token !== generation) return;
    status.textContent = data.results.length ? '显示 ' + data.results.length + ' 条相关片段' : '没有查到相关规则。可以试试短一点的关键词。';
    results.append(...data.results.map((source, index) => sourceCard(source, index === 0)));
    if (data.playwall_source_ready === false) status.textContent += ' 封存原文暂不可用，已按档案名和代码匹配。';
  } catch (error) {
    if (token === generation) status.textContent = error.detail || error.message;
  }
}
searchForm.addEventListener('submit', searchRules);
for (const button of chips) {
  button.onclick = () => {
    keyword.value = button.textContent;
    searchForm.requestSubmit();
  };
}

const askForm = find('[data-ask]');
const askButton = askForm.querySelector('[type=submit]');
const openConfig = find('[data-open-config]');
let askConfigured = false;
let asking = false;
async function refreshConfig() {
  if (configRequest) return configRequest;
  const status = configDialog.querySelector('[data-config-status]');
  const checks = configDialog.querySelector('[data-config-checks]');
  checks.replaceChildren();
  status.textContent = '正在检查规则问答配置…';
  configRequest = (async () => {
    try {
      const data = await request('/api/rules/status');
      askConfigured = data.configured;
      status.textContent = data.configured ? '已配置。可提交问题测试服务是否可用。' : '配置未完成。';
      if (data.checks) {
        const rows = [
          ['API 地址', data.checks.RULES_BASE_URL ? '已填写' : '未填写'],
          ['接口模式', data.mode || '需填写有效模式'],
          ['模型', data.model || '未填写'],
          ['密钥', data.checks.RULES_API_KEY ? '已填写' : '未填写'],
        ];
        for (const [label, value] of rows) checks.append(make('dt', label), make('dd', value));
      }
    } catch (error) {
      askConfigured = false;
      status.textContent = error.detail || error.message;
    } finally {
      configRequest = null;
      askButton.disabled = !askConfigured || asking;
      openConfig.textContent = askConfigured ? 'API 配置' : 'API 配置 · 待配置';
    }
  })();
  return configRequest;
}
openConfig.onclick = () => {
  configDialog.showModal();
  refreshConfig();
};
askForm.addEventListener('submit', async event => {
  event.preventDefault();
  const question = find('#rules-question').value.trim();
  if (!question || !askConfigured || asking) return;
  asking = askButton.disabled = true;
  const scope = scopeParameter();
  const ticket = playwall?.scopeVersion;
  const status = find('[data-ask-status]');
  const answer = find('[data-answer]');
  status.textContent = '正在查阅资料并生成答案…';
  answer.replaceChildren();
  try {
    const data = await request(root + '/ask' + (scope ? '?' + scope.slice(1) : ''), {method: 'POST', body: JSON.stringify({question})});
    if (ticket !== playwall?.scopeVersion) return;
    const paragraph = make('p', data.answer, 'rules-excerpt');
    if (data.spoiler_codes?.length) {
      const folded = make('details', '', 'rules-source rules-playwall-result');
      folded.append(make('summary', '此回答涉及未解锁的 Playwall · 展开会剧透'));
      folded.addEventListener('toggle', () => folded.open ? folded.append(paragraph) : paragraph.remove());
      answer.append(folded);
    } else answer.append(paragraph);
    answer.append(...data.sources.map(source => sourceCard(source)));
    status.textContent = data.playwall_source_ready === false ? '封存原文暂不可用，回答只使用读得到的来源。' : '';
  } catch (error) {
    if (ticket === playwall?.scopeVersion) status.textContent = error.detail || error.message;
  } finally {
    asking = false;
    askButton.disabled = !askConfigured;
  }
});

function readProgress() {
  try {
    const values = JSON.parse(localStorage.getItem(progressKey) || '[]');
    return new Set(values.filter(value => value === 'intro' ||
      (Number.isInteger(value) && value >= 0 && value < lessons.length - 1)));
  } catch {
    return new Set();
  }
}

const completed = readProgress();
const progressId = index => index === 0 ? 'intro' : index - 1;
const picker = find('#rules-lesson-picker');
const destination = find('[data-lesson]');
const resetButton = find('[data-reset-progress]');
const resetError = resetDialog.querySelector('[data-reset-error]');
let lessonIndex = 0;
const coreOptions = make('optgroup');
const optionalOptions = make('optgroup');
coreOptions.label = '核心课';
optionalOptions.label = '选修课';
lessons.forEach((lesson, index) => {
  const core = index < coreLessonCount;
  const number = core ? index + 1 : index + 1 - coreLessonCount;
  (core ? coreOptions : optionalOptions).append(new Option(number + '. ' + lesson.title, index));
});
picker.append(coreOptions, optionalOptions);

function progress() {
  const core = lessons.slice(0, coreLessonCount).filter((_, index) => completed.has(progressId(index))).length;
  find('progress').value = core;
  find('[data-progress]').textContent =
    '核心课 ' + core + ' / ' + coreLessonCount + ' · 选修课 ' + (completed.size - core) + ' / ' + (lessons.length - coreLessonCount);
  resetButton.disabled = completed.size === 0;
}

resetButton.onclick = () => {
  resetError.hidden = true;
  resetDialog.showModal();
};
resetDialog.querySelector('[data-confirm-reset]').onclick = () => {
  try {
    localStorage.removeItem(progressKey);
  } catch {
    resetError.textContent = '暂时无法清空浏览器中的记录，请重试。';
    resetError.hidden = false;
    return;
  }
  completed.clear();
  resetDialog.close();
  renderLesson(lessonIndex);
  picker.focus();
};
window.addEventListener('storage', event => {
  if (event.key !== progressKey) return;
  completed.clear();
  for (const index of readProgress()) completed.add(index);
  if (event.newValue === null) renderLesson(lessonIndex);
  else progress();
}, {signal: lifecycle.signal});

function quiz(lesson, lessonId) {
  const [question, options, correct, explanation] = lesson.quiz;
  const card = make('section', '', 'rules-quiz');
  card.append(make('h4', '随堂练习'), make('p', question));
  const feedback = make('p');
  feedback.setAttribute('role', 'status');
  for (const [index, option] of options.entries()) {
    const button = make('button', option, 'ghost');
    button.type = 'button';
    button.onclick = () => {
      for (const choice of card.querySelectorAll('button')) choice.removeAttribute('data-choice');
      const passed = index === correct;
      button.dataset.choice = passed ? 'correct' : 'retry';
      feedback.textContent = passed ? '答对了。' + explanation : '再试一次。想想这一课的判定条件。';
      if (passed) {
        completed.add(lessonId);
        try { localStorage.setItem(progressKey, JSON.stringify([...completed])); } catch {}
        progress();
      }
    };
    card.append(button);
  }
  card.append(feedback);
  return card;
}

const labs = {
  cairnDamage: {
    title: '从护甲到伤疤或重伤',
    fields: [['当前 HP', 0, 12, 3], ['当前 STR', 1, 18, 10], ['伤害骰', 1, 12, 4], ['护甲', 0, 3, 1]],
    result(hp, strength, roll, armor) {
      const damage = Math.max(0, roll - armor);
      const remaining = Math.max(0, hp - damage);
      const overflow = Math.max(0, damage - hp);
      let result = '没有伤疤或重伤豁免';
      if (overflow >= strength) result = 'STR 降至 0 · 死亡';
      else if (overflow) result = '以 STR ' + (strength - overflow) + ' 作重伤豁免';
      else if (damage && !remaining) result = '查伤疤表第 ' + damage + ' 条';
      return ['减甲后伤害 · ' + damage, '剩余 HP · ' + remaining, result];
    },
  },
  bladesAction: {
    title: '行动骰练习',
    fields: [['骰池', 0, 3, 2], ['第一骰', 1, 6, 5], ['第二骰', 1, 6, 3], ['第三骰', 1, 6, 6]],
    result(pool, ...dice) {
      const rolled = dice.slice(0, pool || 2);
      const value = pool ? Math.max(...rolled) : Math.min(...rolled);
      const outcome = pool && rolled.filter(die => die === 6).length >= 2 ? '关键成功，通常提高效果' :
        value === 6 ? '成功' : value >= 4 ? '达成目标并有后果' : '通常未达成，由情势决定后果';
      return [pool ? '取最高骰 · ' + value : '零骰取低 · ' + value, outcome];
    },
  },
  bladesResistance: {
    title: '抵抗压力练习',
    fields: [['骰池', 0, 3, 2], ['第一骰', 1, 6, 5], ['第二骰', 1, 6, 3], ['第三骰', 1, 6, 6]],
    result(pool, ...dice) {
      const rolled = dice.slice(0, pool || 2);
      const value = pool ? Math.max(...rolled) : Math.min(...rolled);
      const critical = pool && rolled.filter(die => die === 6).length >= 2;
      return ['后果减轻或避免', critical ? '清除 1 压力' : '承受压力 · ' + (6 - value)];
    },
  },
  duality: {
    title: '二元骰练习',
    fields: [['希望骰', 1, 12, 4], ['恐惧骰', 1, 12, 9], ['总修正', -3, 8, 2], ['难度', 5, 30, 15]],
    result(hope, fear, modifier, difficulty) {
      const total = hope + fear + modifier;
      const result = hope === fear ? '关键成功' : (hope > fear ? '希望' : '恐惧') + (total >= difficulty ? '成功' : '失败');
      return ['总值 · ' + total, result, hope >= fear ? '玩家获得 1 希望' : 'GM 获得 1 恐惧'];
    },
  },
  threshold: {
    title: '护甲与伤害阈值练习',
    fields: [['收到伤害', 0, 24, 16], ['使用护甲槽', 0, 1, 1]],
    result(damage, armor) {
      const levels = ['无', '轻度', '重度', '严重'];
      const hits = damage >= 16 ? 3 : damage >= 8 ? 2 : Number(damage > 0);
      const remaining = Math.max(0, hits - armor);
      return ['阈值 · 8 / 16', levels[hits] + ' → ' + levels[remaining], '标记生命 · ' + remaining];
    },
  },
  percentile: {
    title: 'd100 优势实验',
    fields: [['目标', 1, 120, 45], ['骰面 A', 0, 99, 18], ['骰面 B', 0, 99, 22]],
    result(target, first, second) {
      const order = ['关键失败', '失败', '成功', '关键成功'];
      const rank = roll => {
        const passes = roll === 0 || (roll < 90 && roll < target);
        const double = roll % 11 === 0;
        return passes ? (double ? 3 : 2) : (double ? 0 : 1);
      };
      const display = roll => String(roll).padStart(2, '0') + ' · ' + order[rank(roll)];
      const better = rank(second) > rank(first) ? second : first;
      const worse = rank(second) < rank(first) ? second : first;
      return ['A　' + display(first), 'B　' + display(second),
              '优势　' + display(better), '劣势　' + display(worse)];
    },
  },
  panic: {
    title: 'd20 惊恐刻度',
    fields: [['当前压力', 0, 20, 8], ['惊恐骰', 1, 20, 8]],
    result(stress, roll) {
      return ['失败区间　' + (stress ? '1–' + stress : '无'),
              roll > stress ? '通过 · 保持镇定' : '失败 · 用 ' + roll + ' 查惊恐表'];
    },
  },
  armor: {
    title: '护甲与生命伤害',
    fields: [['伤害', 0, 20, 7], ['减伤', 0, 10, 0], ['护甲', 0, 15, 5]],
    result(damage, reduction, armor) {
      const incoming = Math.max(0, damage - reduction);
      return ['减伤后　' + incoming, '护甲　' + (armor ? (incoming < armor ? '完好' : '损毁') : '无'),
              '生命伤害　' + Math.max(0, incoming - armor)];
    },
  },
};

function renderLab(id) {
  const lab = labs[id];
  const card = make('section', '', 'rules-lab');
  const controls = make('div', '', 'rules-lab-controls');
  const outputs = make('div', '', 'rules-readouts');
  outputs.setAttribute('aria-live', 'polite');
  const sliders = lab.fields.map(([name, min, max, value]) => {
    const label = make('label');
    const caption = make('span', name + ' · ' + value);
    const slider = make('input');
    Object.assign(slider, {type: 'range', min, max, value});
    label.append(caption, slider);
    controls.append(label);
    slider.addEventListener('input', () => {
      caption.textContent = name + ' · ' + slider.value;
      update();
    });
    return slider;
  });
  function update() {
    outputs.replaceChildren(...lab.result(...sliders.map(slider => Number(slider.value))).map(value => make('span', value)));
  }
  card.append(make('h4', lab.title), controls, outputs);
  update();
  return card;
}

function citation(pages) {
  if (onlineReference) return pages;
  return '《' + book + '》' + pages + (/^\d[\d–、]*$/.test(pages) ? ' 页' : '');
}

function addTableShortcuts(container, ids) {
  for (const id of ids) {
    const entry = ruleTables.find(table => table.id === id);
    const shortcut = make('button', entry.zh, 'ghost');
    shortcut.type = 'button';
    shortcut.onclick = () => showRulesTable(id);
    container.append(shortcut);
  }
}

function renderLesson(index, focus = false) {
  lessonIndex = index;
  picker.value = index;
  const lesson = lessons[index];
  const title = make('h3', lesson.title);
  title.tabIndex = -1;
  const exchange = make('div', '', 'rules-exchange');
  exchange.append(make('p', lesson.scene, 'rules-student'), make('p', lesson.answer, 'rules-instructor'));
  const flow = make('ol', '', 'rules-flow');
  for (const [name, detail] of lesson.flow) {
    const step = make('li');
    step.append(make('strong', name), make('small', detail));
    flow.append(step);
  }
  const reference = archiveSource ? make('span', citation(lesson.pages)) : tableLink(citation(lesson.pages), lesson.source || guide);
  const teaching = make('section', '', 'rules-teaching');
  teaching.append(make('h4', '怎么用这条规则'), ...lesson.teaching.map(paragraph => make('p', paragraph)));
  const details = make('details', '', 'rules-lesson-details');
  details.open = index === 0;
  details.append(make('summary', index === 0 ? '完整跑团示例' : '规则详情与例外'));
  for (const [heading, explanation] of lesson.details) {
    const block = make('section');
    block.append(make('h4', heading), make('p', explanation));
    details.append(block);
  }
  const sources = make('div', '', 'rules-lesson-sources');
  sources.append(reference);
  if (lesson.aid) {
    const aid = make('a', lesson.aid);
    Object.assign(aid, {href: playerAids, target: '_blank', rel: 'noopener noreferrer'});
    sources.append(aid);
  }
  addTableShortcuts(sources, lesson.tables || []);
  if (lesson.classLink) {
    const link = make('button', '比较职业与子职业', 'ghost');
    link.type = 'button';
    link.onclick = () => showTab(find('#rules-classes-tab'), true);
    sources.append(link);
  }
  if (lesson.domainLink) {
    const link = make('button', '查阅核心领域卡', 'ghost');
    link.type = 'button';
    link.onclick = () => showTab(find('#rules-domains-tab'), true);
    sources.append(link);
  }
  details.append(sources);
  const opening = make('p', lesson.opening, 'rules-lesson-opening');
  destination.replaceChildren(title, opening, exchange, flow, teaching, details);
  if (archiveSource && lesson.tables?.includes('time')) {
    const sealed = make('button', '查看 Playwall 封存档案', 'ghost');
    sealed.type = 'button';
    sealed.onclick = () => openPlaywall();
    details.append(sealed);
  }
  if (lesson.lab) destination.append(renderLab(lesson.lab));
  destination.append(quiz(lesson, progressId(index)));
  find('[data-previous]').disabled = index === 0 || index === coreLessonCount;
  find('[data-next]').textContent = index === coreLessonCount - 1 ? '浏览选修课' : '下一课';
  find('[data-next]').disabled = index === lessons.length - 1;
  progress();
  if (focus) {
    title.focus({preventScroll: true});
    title.scrollIntoView({block: 'start'});
  }
}
picker.onchange = () => renderLesson(Number(picker.value), true);
find('[data-previous]').onclick = () => renderLesson(lessonIndex - 1, true);
find('[data-next]').onclick = () => renderLesson(lessonIndex + 1, true);
renderLesson(0);

function renderClasses() {
  const panel = find('#rules-classes');
  const label = make('label', '查职业或领域', 'rules-table-filter');
  const filter = make('input');
  Object.assign(filter, {type: 'search', placeholder: '例如：游侠、贤者、Ranger'});
  label.append(filter);
  const list = make('div', '', 'rules-class-list');
  const reference = make('div', '', 'rules-lesson-sources');
  reference.append(tableLink('中文职业与子职业卡面', classSource));
  addTableShortcuts(reference, ['classes', 'domains']);
  panel.append(make('h3', '核心职业'), label, reference, list);

  for (const profile of classProfiles) {
    const card = make('details', '', 'rules-source rules-class');
    const name = profile.name + ' [' + profile.english + ']';
    const summary = make('summary', name);
    summary.append(make('small', profile.domains + ' · 闪避 ' + profile.evasion + ' · 生命 ' + profile.hp));
    const body = make('div', '', 'rules-class-body');
    body.append(make('p', profile.role), make('p', '施法属性 · ' + profile.trait),
      tableLink('职业卡面', classSource + '#section-' + profile.english.toLowerCase()));
    const domainLinks = make('div', '', 'rules-lesson-sources');
    for (const label of profile.domains.split('／')) {
      const link = make('button', label, 'ghost');
      link.type = 'button';
      link.onclick = () => {
        showTab(find('#rules-domains-tab'), true);
        openDomains(label.split(' ').at(-1));
      };
      domainLinks.append(link);
    }
    body.append(domainLinks);
    for (const [heading, value] of [['职业特性', profile.feature], ['希望特性', profile.hope], ['上桌示例', profile.example]]) {
      body.append(make('h4', heading), make('p', value));
    }
    const branches = make('div', '', 'rules-class-branches');
    for (const [title, foundation, specialization, mastery] of profile.branches) {
      const detail = make('details', '', 'rules-source');
      detail.append(make('summary', subclassNames[title] + ' [' + title + ']'));
      for (const [heading, value] of [['基础', foundation], ['进阶', specialization], ['精通', mastery]]) {
        detail.append(make('h4', heading), make('p', value));
      }
      detail.append(tableLink('子职业卡面与完整数值', classSource + '#section-' + title.toLowerCase().replaceAll(' ', '-')));
      branches.append(detail);
    }
    body.append(make('h4', '子职业'), branches);
    card.dataset.match = [name, profile.domains, ...profile.branches.flatMap(([title]) => [title, subclassNames[title]])].join(' ').toLowerCase();
    card.append(summary, body);
    list.append(card);
  }
  const empty = make('p', '没有找到匹配的职业。');
  empty.setAttribute('role', 'status');
  empty.hidden = true;
  panel.append(empty);
  filter.addEventListener('input', () => {
    const term = filter.value.trim().toLowerCase();
    for (const card of list.children) card.hidden = !card.dataset.match.includes(term);
    empty.hidden = [...list.children].some(card => !card.hidden);
  });
}

const openDomains = hasDomains ?
  bindDomains(find('#rules-domains'), () => request(root + '/domains'), {make, tableLink, profiles: classProfiles}) : null;
if (classProfiles) renderClasses();

function scopeParameter() {
  return playwall ? '&' + playwall.parameters() : '';
}

function openPlaywall(code) {
  playwall.filter.value = code || '';
  playwall.state.value = '';
  const tab = find('#rules-playwall-tab');
  showTab(tab, true);
  tab.scrollIntoView({block: 'start'});
}

function bindPlaywall() {
  const scopeSelect = find('[data-playwall-scope]');
  const filter = find('[data-playwall-filter]');
  const state = find('[data-playwall-state]');
  const list = find('[data-playwall-documents]');
  const status = find('[data-playwall-status]');
  const all = find('[data-playwall-all]');
  const clear = find('[data-playwall-clear]');
  const base = root + '/playwall';
  let scope = null;
  let conversationId = '';
  let entries = [];
  let manual = new Set();
  let earned = new Set();
  let busy = false;
  let scopeVersion = 0;
  let refreshTicket = 0;
  const confirm = document.createElement('dialog');
  confirm.className = 'dialog rules-subdialog';
  confirm.setAttribute('aria-labelledby', 'playwall-dialog-title');
  confirm.innerHTML = '<form method="dialog"><div class="dialog-head"><strong id="playwall-dialog-title"></strong></div><p class="dialog-body"></p><div class="dialog-foot"><button value="cancel" autofocus>取消</button><button value="commit" class="primary">确认</button></div></form>';
  document.body.append(confirm);
  let pending;
  confirm.querySelector('form').addEventListener('submit', event => {
    event.preventDefault();
    confirm.close();
    if (event.submitter.value === 'commit') pending?.();
  });

  function warn(title, description, action) {
    pending = action;
    confirm.querySelector('strong').textContent = title;
    confirm.querySelector('p').textContent = description;
    confirm.showModal();
  }

  function syncAccess(data) {
    manual = new Set(data.manual);
    earned = new Set(data.earned);
  }

  function clearResults() {
    generation++;
    scopeVersion++;
    for (const name of ['[data-results]', '[data-answer]']) find(name).replaceChildren();
    for (const name of ['[data-search-status]', '[data-ask-status]']) find(name).textContent = '';
  }

  function parameters() {
    if (scope !== null) return 'scope=' + encodeURIComponent(scope);
    return 'conversation_id=' + encodeURIComponent(conversationId);
  }

  function requestUrl(path = base) {
    return path + '?' + parameters();
  }

  async function update(unlocked, code) {
    if (busy) return;
    busy = true;
    refreshTicket++;
    scopeSelect.disabled = all.disabled = clear.disabled = true;
    try {
      syncAccess(await request(requestUrl(), {method: 'PATCH', body: JSON.stringify({unlocked, code})}));
      clearResults();
      render();
      const focus = code && list.querySelector('[data-code="' + code + '"] button');
      (focus || filter).focus({preventScroll: true});
    } catch (error) {
      status.textContent = error.detail || error.message;
    } finally {
      busy = false;
      scopeSelect.disabled = false;
      all.disabled = !entries.length || new Set([...manual, ...earned]).size === entries.length;
      clear.disabled = !manual.size;
    }
  }

  function render() {
    const phrase = filter.value.trim().toLowerCase();
    let visible = 0;
    const rows = [];
    for (const entry of entries) {
      const source = earned.has(entry.code) ? '战役解锁' : manual.has(entry.code) ? '手动解锁' : '已封存';
      const unlocked = source !== '已封存';
      if (phrase && !(entry.code + ' ' + entry.title).toLowerCase().includes(phrase)) continue;
      if ((state.value === 'unlocked' && !unlocked) || (state.value === 'locked' && unlocked)) continue;
      visible++;
      const row = make('article', '', 'rules-playwall-document');
      row.dataset.code = entry.code;
      row.dataset.unlocked = String(unlocked);
      const header = make('div', '', 'rules-playwall-row');
      const label = make('div');
      label.append(make('span', entry.code, 'rules-playwall-code'), make('h4', entry.title));
      header.append(label, make('span', source, 'rules-playwall-label'));
      row.append(header);
      const actions = make('div', '', 'rules-playwall-actions');
      if (unlocked) {
        const read = make('button', '阅读', 'ghost');
        read.type = 'button';
        read.setAttribute('aria-expanded', 'false');
        const body = make('pre');
        body.hidden = true;
        read.onclick = async () => {
          if (!body.hidden) {
            body.hidden = true;
            read.setAttribute('aria-expanded', 'false');
            return;
          }
          read.disabled = true;
          try {
            const data = await request(requestUrl(base + '/document/' + entry.code));
            body.textContent = data.content;
          } catch (error) {
            body.textContent = error.detail || error.message;
          } finally {
            read.disabled = false;
          }
          body.hidden = false;
          read.setAttribute('aria-expanded', 'true');
        };
        actions.append(read);
        if (manual.has(entry.code) && !earned.has(entry.code)) {
          const lock = make('button', '取消解锁', 'ghost');
          lock.type = 'button';
          lock.onclick = () => update(false, entry.code);
          actions.append(lock);
        }
        row.append(actions, body);
      } else {
        const unlock = make('button', '解锁', 'ghost');
        unlock.type = 'button';
        unlock.onclick = () => warn('解锁 ' + entry.code + '？', '该档案包含可能尚未在游戏中取得的规则。', () => update(true, entry.code));
        actions.append(unlock);
        row.append(actions);
      }
      rows.push(row);
    }
    list.replaceChildren(...rows);
    const count = new Set([...manual, ...earned]).size;
    status.textContent = visible + ' 份档案 · ' + count + ' / ' + entries.length + ' 已解锁';
    all.disabled = busy || !entries.length || count === entries.length;
    clear.disabled = busy || !manual.size;
  }

  async function refresh() {
    if (busy) return;
    const ticket = ++refreshTicket;
    try {
      let data;
      try { data = await request(requestUrl()); }
      catch (error) {
        if (!scope || error.status !== 404) throw error;
        if (ticket !== refreshTicket) return;
        scope = '';
        data = await request(requestUrl());
      }
      if (ticket !== refreshTicket) return;
      const accessChanged = entries.length && (
        [...manual].sort().join(',') !== data.manual.join(',') ||
        [...earned].sort().join(',') !== data.earned.join(','));
      entries = data.entries;
      syncAccess(data);
      if (accessChanged) clearResults();
      scopeSelect.replaceChildren(new Option('独立查阅', ''), ...data.campaigns.map(c => new Option(c.title, c.id)));
      scopeSelect.value = data.scope;
      render();
    } catch (error) {
      if (ticket === refreshTicket) status.textContent = error.detail || error.message;
    }
  }

  scopeSelect.onchange = () => {
    scope = scopeSelect.value;
    clearScope();
    refresh();
  };
  function clearScope() {
    clearResults();
    manual.clear();
    earned.clear();
    entries = [];
    list.replaceChildren();
    all.disabled = clear.disabled = true;
    status.textContent = '正在读取战役解锁记录…';
  }
  function bindConversation(id) {
    if (conversationId !== id) {
      conversationId = id;
      scope = null;
      clearScope();
    }
    refresh();
  }
  filter.addEventListener('input', render);
  state.addEventListener('change', render);
  all.onclick = () => warn('解锁全部 Playwall？', '全部档案都会可读，其中包含尚未在游戏中取得的规则。', () => update(true));
  clear.onclick = () => warn('取消全部手动解锁？', '战役中已经取得的档案继续可读。', () => update(false));
  return {filter, state, refresh, confirm, parameters, bindConversation, get scopeVersion() { return scopeVersion; }};
}

const playwall = archiveSource ? bindPlaywall() : null;

return {
  id,
  mount(api, container, mode, activateLookup) {
    request = api;
    showLookup = activateLookup;
    container.append(desk);
    playwall?.bindConversation(document.body.dataset.conversationId || '');
    if (mode === 'teaching') {
      find('.rules-tabs').hidden = true;
      for (const tab of tabs) find('#' + tab.getAttribute('aria-controls')).hidden = true;
      find('#rules-learn').hidden = false;
      find('[data-reset-progress]').hidden = false;
    } else {
      const active = tabs.find(tab => tab.getAttribute('aria-selected') === 'true') || tabs[0];
      find('.rules-tabs').hidden = false;
      for (const tab of tabs) find('#' + tab.getAttribute('aria-controls')).hidden = tab !== active;
      find('#rules-learn').hidden = true;
      find('[data-reset-progress]').hidden = true;
      if (active.id === 'rules-ask-tab') refreshConfig();
      if (active.id === 'rules-domains-tab') openDomains();
    }
  },
  dispose() {
    lifecycle.abort();
    if (rulePdfUrl) URL.revokeObjectURL(rulePdfUrl);
    desk.remove();
    configDialog.remove();
    resetDialog.remove();
    playwall?.confirm.remove();
  },
};
}

window.TRPGRules = {
  mount(api, container, id, mode, activateLookup) {
    if (!Object.hasOwn(systems, id)) return;
    if (activeDesk?.id !== id) {
      activeDesk?.dispose();
      activeDesk = createDesk(id);
    }
    activeDesk.mount(api, container, mode, activateLookup);
  },
};
