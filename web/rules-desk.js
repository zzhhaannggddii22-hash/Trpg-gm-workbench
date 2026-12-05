import {guide, lessons} from './mothership-lessons.js';

const root = '/api/rules/mothership';
const progressKey = 'trpg-mothership-lesson-progress';
const desk = document.createElement('dialog');
desk.className = 'dialog rules-desk';
desk.setAttribute('aria-labelledby', 'ruleDeskTitle');
desk.innerHTML = `
  <header class="dialog-head">
    <div><h2 id="ruleDeskTitle">母舰 <small>1E</small></h2></div>
    <button class="ghost" type="button" data-close aria-label="关闭规则">✕</button>
  </header>
  <div class="rules-tabs" role="tablist" aria-label="规则功能">
    <button type="button" role="tab" id="rules-search-tab" aria-controls="rules-search" aria-selected="true">查找</button>
    <button type="button" role="tab" id="rules-ask-tab" aria-controls="rules-ask" aria-selected="false" tabindex="-1">询问</button>
    <button type="button" role="tab" id="rules-learn-tab" aria-controls="rules-learn" aria-selected="false" tabindex="-1">教学</button>
  </div>
  <div class="rules-panel" id="rules-search" role="tabpanel" aria-labelledby="rules-search-tab">
    <form class="rules-query" data-search>
      <label for="rules-keyword">查找母舰规则</label>
      <div><input id="rules-keyword" type="search" maxlength="300" placeholder="例如：优势、Panic、护甲" required>
      <button type="submit" class="primary">查找</button></div>
    </form>
    <div class="rules-chips" aria-label="常用主题">
      <button type="button" class="ghost">属性检定</button><button type="button" class="ghost">惊恐</button>
      <button type="button" class="ghost">护甲</button><button type="button" class="ghost">岸假</button>
    </div>
    <p data-search-status role="status"></p><div data-results></div>
  </div>
  <div class="rules-panel" id="rules-ask" role="tabpanel" aria-labelledby="rules-ask-tab" hidden>
    <details data-setup><summary>规则问答 API 配置</summary>
      <p>在服务端的 <code>.env</code> 填入独立的 API 地址、模型和密钥，然后重启服务。API 服务会收到你提交的问题和匹配到的规则片段。</p>
      <pre>RULES_BASE_URL=https://你的服务地址/v1
RULES_API_MODE=chat_completions
RULES_MODEL=你的快速模型
RULES_API_KEY=你的密钥</pre>
      <p>API 兼容模式可用 <code>chat_completions</code> 或 <code>responses</code>。</p>
    </details>
    <p data-config-status role="status"></p>
    <form class="rules-query" data-ask>
      <label for="rules-question">你想问什么？</label>
      <textarea id="rules-question" rows="3" maxlength="300" placeholder="例如：压力是 8，惊恐骰也掷出 8，算通过吗？" required></textarea>
      <button type="submit" class="primary" disabled>询问</button>
    </form>
    <p data-ask-status role="status"></p><div data-answer></div>
  </div>
  <div class="rules-panel" id="rules-learn" role="tabpanel" aria-labelledby="rules-learn-tab" hidden>
    <div class="rules-course">
      <label for="rules-lesson-picker">课程</label><select id="rules-lesson-picker"></select>
      <progress max="${lessons.length}" aria-label="已掌握课数"></progress><small data-progress></small>
    </div>
    <article data-lesson></article>
    <footer class="rules-course-nav">
      <button type="button" data-previous>上一课</button><button type="button" class="primary" data-next>下一课</button>
    </footer>
  </div>`;
document.body.append(desk);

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
  if (focus) tab.focus();
  if (tab.id === 'rules-ask-tab') refreshConfig();
}

for (const [index, tab] of tabs.entries()) {
  tab.addEventListener('click', () => showTab(tab));
  tab.addEventListener('keydown', event => {
    const offsets = {ArrowLeft: (index + 2) % 3, ArrowRight: (index + 1) % 3, Home: 0, End: 2};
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

function sourceCard(source, expand = false) {
  const result = make('details', '', 'rules-source');
  result.open = expand;
  const summary = make('summary', source.title);
  summary.append(make('small', source.path + ' · 第 ' + source.line + ' 行'));
  result.append(summary, make('div', source.excerpt, 'rules-excerpt'));
  return result;
}

const searchForm = find('[data-search]');
async function searchRules(event) {
  event.preventDefault();
  const query = find('#rules-keyword').value.trim();
  if (!query) return;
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
for (const button of desk.querySelectorAll('.rules-chips button')) {
  button.onclick = () => {
    find('#rules-keyword').value = button.textContent;
    searchForm.requestSubmit();
  };
}

const askForm = find('[data-ask]');
const askButton = askForm.querySelector('button');
let askConfigured = false;
let asking = false;
async function refreshConfig() {
  if (configRequest) return configRequest;
  const status = find('[data-config-status]');
  status.textContent = '正在检查规则问答配置…';
  configRequest = (async () => {
    try {
      const data = await request(root + '/status');
      askConfigured = data.configured;
      find('[data-setup]').open = !data.configured;
      status.textContent = data.configured ? '' : '配置独立的规则模型后即可询问。';
    } catch (error) {
      askConfigured = false;
      status.textContent = error.detail || error.message;
    } finally {
      configRequest = null;
      askButton.disabled = !askConfigured || asking;
    }
  })();
  return configRequest;
}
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
    return new Set(values.filter(value => Number.isInteger(value) && value >= 0 && value < lessons.length));
  } catch {
    return new Set();
  }
}

const completed = readProgress();
const picker = find('#rules-lesson-picker');
const destination = find('[data-lesson]');
let lessonIndex = 0;
lessons.forEach((lesson, index) => picker.add(new Option((index + 1) + '. ' + lesson.title, index)));

function progress() {
  find('progress').value = completed.size;
  find('[data-progress]').textContent = '已掌握 ' + completed.size + ' / ' + lessons.length + ' 课';
}

function quiz(lesson) {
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
        completed.add(lessonIndex);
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
  destination.replaceChildren(title, exchange, flow);
  if (lesson.lab) destination.append(renderLab(lesson.lab));
  destination.append(quiz(lesson), reference);
  find('[data-previous]').disabled = index === 0;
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
