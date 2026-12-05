import {guide, playerAids, playerSheet, wardenScreen, lessons, coreLessonCount, ruleTables} from './mothership-lessons.js';

const root = '/api/rules/mothership';
const progressKey = 'trpg-mothership-lesson-progress';
const desk = document.createElement('dialog');
desk.className = 'dialog rules-desk';
desk.setAttribute('aria-labelledby', 'ruleDeskTitle');
desk.innerHTML = `
  <header class="dialog-head">
    <div><h2 id="ruleDeskTitle">母舰 <small>1E</small></h2></div>
    <div class="rules-header-actions">
      <button type="button" class="ghost danger" data-reset-progress aria-haspopup="dialog" hidden disabled>清空课程记录</button>
      <button class="ghost" type="button" data-close aria-label="关闭规则">✕</button>
    </div>
  </header>
  <div class="rules-tabs" role="tablist" aria-label="规则功能">
    <button type="button" role="tab" id="rules-search-tab" aria-controls="rules-search" aria-selected="true">查找</button>
    <button type="button" role="tab" id="rules-ask-tab" aria-controls="rules-ask" aria-selected="false" tabindex="-1">询问</button>
    <button type="button" role="tab" id="rules-learn-tab" aria-controls="rules-learn" aria-selected="false" tabindex="-1">教学</button>
    <button type="button" role="tab" id="rules-tables-tab" aria-controls="rules-tables" aria-selected="false" tabindex="-1">表格</button>
  </div>
  <div class="rules-panel" id="rules-search" role="tabpanel" aria-labelledby="rules-search-tab">
    <form class="rules-query" data-search>
      <label for="rules-keyword">查找母舰规则</label>
      <div><input id="rules-keyword" type="search" maxlength="300" placeholder="例如：优势、Panic、护甲" required>
      <button type="submit" class="primary">查找</button></div>
    </form>
    <div class="rules-chips" aria-label="常用主题">
      <button type="button" class="ghost" aria-pressed="false">属性检定</button>
      <button type="button" class="ghost" aria-pressed="false">豁免</button>
      <button type="button" class="ghost" aria-pressed="false">优劣势</button>
      <button type="button" class="ghost" aria-pressed="false">压力</button>
      <button type="button" class="ghost" aria-pressed="false">惊恐</button>
      <button type="button" class="ghost" aria-pressed="false">护甲</button>
      <button type="button" class="ghost" aria-pressed="false">损伤</button>
      <button type="button" class="ghost" aria-pressed="false">休息</button>
    </div>
    <p data-search-status role="status"></p><div data-results></div>
  </div>
  <div class="rules-panel" id="rules-ask" role="tabpanel" aria-labelledby="rules-ask-tab" hidden>
    <form class="rules-query" data-ask>
      <label for="rules-question">你想问什么？</label>
      <textarea id="rules-question" rows="3" maxlength="300" placeholder="例如：压力是 8，惊恐骰也掷出 8，算通过吗？" required></textarea>
      <div class="rules-ask-actions">
        <button type="submit" class="primary" disabled>询问</button>
        <button type="button" class="ghost" data-open-config aria-haspopup="dialog">API 配置</button>
      </div>
    </form>
    <p data-ask-status role="status"></p><div data-answer></div>
  </div>
  <div class="rules-panel" id="rules-learn" role="tabpanel" aria-labelledby="rules-learn-tab" hidden>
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
      <details class="rules-table-pdf">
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
  </div>`;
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
document.body.append(desk, configDialog, resetDialog);

const find = selector => desk.querySelector(selector);
const tabs = [...desk.querySelectorAll('[role=tab]')];
let request;
let generation = 0;
let configRequest;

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
  find('[data-reset-progress]').hidden = tab.id !== 'rules-learn-tab';
  if (focus) tab.focus();
  if (tab.id === 'rules-ask-tab') refreshConfig();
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
find('[data-close]').onclick = () => desk.close();
desk.addEventListener('close', () => {
  if (!desk.open) document.getElementById('moreBtn').focus();
});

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
    item.append(button, make('small', '《玩家生存指南》' + entry.pages + ' 页'));
    list.append(item);
  }
  const links = make('div', '', 'rules-lesson-sources');
  links.append(tableLink('官方《玩家生存指南》', guide), tableLink('官方玩家辅助资料', playerAids));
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
  const result = make('details', '', 'rules-source');
  result.open = expand;
  const summary = make('summary', source.title);
  summary.append(make('small', source.path + ' · 第 ' + source.line + ' 行'));
  result.append(summary, make('div', source.excerpt, 'rules-excerpt'));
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
    const data = await request(root + '/search?q=' + encodeURIComponent(query));
    if (token !== generation) return;
    status.textContent = data.results.length ? '显示 ' + data.results.length + ' 条相关片段' : '没有查到相关规则。可以试试短一点的关键词。';
    results.append(...data.results.map((source, index) => sourceCard(source, index === 0)));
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
      const data = await request(root + '/status');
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
  const status = find('[data-ask-status]');
  const answer = find('[data-answer]');
  status.textContent = '正在查阅资料并生成答案…';
  answer.replaceChildren();
  try {
    const data = await request(root + '/ask', {method: 'POST', body: JSON.stringify({question})});
    answer.append(make('p', data.answer, 'rules-excerpt'));
    answer.append(...data.sources.map(source => sourceCard(source)));
    status.textContent = '';
  } catch (error) {
    status.textContent = error.detail || error.message;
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
});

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
  const reference = make('a', '《玩家生存指南》' + lesson.pages + ' 页');
  Object.assign(reference, {href: guide, target: '_blank', rel: 'noopener noreferrer'});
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
  for (const id of lesson.tables || []) {
    const entry = ruleTables.find(table => table.id === id);
    const shortcut = make('button', entry.zh, 'ghost');
    shortcut.type = 'button';
    shortcut.onclick = () => showRulesTable(id);
    sources.append(shortcut);
  }
  details.append(sources);
  const opening = make('p', lesson.opening, 'rules-lesson-opening');
  destination.replaceChildren(title, opening, exchange, flow, teaching, details);
  if (lesson.lab) destination.append(renderLab(lesson.lab));
  destination.append(quiz(lesson, progressId(index)));
  find('[data-previous]').disabled = index === 0 || index === coreLessonCount;
  find('[data-next]').textContent = index === coreLessonCount - 1 ? '浏览选修课' : '下一课';
  find('[data-next]').disabled = index === lessons.length - 1;
  progress();
  if (focus) {
    find('#rules-learn').scrollTop = 0;
    title.focus({preventScroll: true});
  }
}
picker.onchange = () => renderLesson(Number(picker.value), true);
find('[data-previous]').onclick = () => renderLesson(lessonIndex - 1, true);
find('[data-next]').onclick = () => renderLesson(lessonIndex + 1, true);
renderLesson(0);

window.TRPGRules = {
  open(api) {
    request = api;
    desk.showModal();
    const selected = find('[role=tab][aria-selected=true]');
    selected.focus();
    if (selected.id === 'rules-ask-tab') refreshConfig();
  },
};
