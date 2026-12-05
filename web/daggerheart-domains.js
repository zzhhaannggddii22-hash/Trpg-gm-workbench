import {cardNames} from './daggerheart-domain-names.js';

const domains = [
  ['Arcana', '奥术', '本能魔法与元素'], ['Blade', '利刃', '武器与进攻'],
  ['Bone', '骸骨', '战术、身体与走位'], ['Codex', '典籍', '术典与魔法知识'],
  ['Grace', '优雅', '言语、魅力与欺瞒'], ['Midnight', '午夜', '隐匿、阴影与秘密'],
  ['Sage', '贤者', '自然与生灵'], ['Splendor', '辉耀', '生命与恢复'], ['Valor', '勇气', '防御与守护'],
];
const types = {Ability: '能力', Spell: '法术', Grimoire: '术典'};
const source = 'https://www.daggerheart.cn/SRD/domain-cards/';

export function bindDomains(panel, loadCards, {make, tableLink, profiles}) {
  const field = (caption, input) => {
    const label = make('label', caption);
    label.append(input);
    return label;
  };
  const domain = make('select');
  domain.append(new Option('全部核心领域', ''), ...domains.map(([id, zh]) => new Option(zh + ' [' + id + ']', id)));
  const level = make('select');
  level.append(new Option('全部等级', ''), ...Array.from({length: 10}, (_, i) => new Option((i + 1) + ' 级', i + 1)));
  const query = make('input');
  query.type = 'search';
  query.placeholder = '例如：符文护符、Rune Ward';
  const filters = make('div', '', 'rules-domain-filters');
  filters.append(field('领域', domain), field('等级', level), field('卡名', query));
  const status = make('p');
  status.setAttribute('role', 'status');
  const list = make('div', '', 'rules-class-list');
  const intro = make('p', '建卡从职业的两个领域中共选两张 1 级卡。配置最多五张领域卡，其他在宝库中。休整时可免费换牌，平时取出宝库卡需要标记其回想费用对应的压力。');
  const sources = make('div', '', 'rules-lesson-sources');
  sources.append(tableLink('中文领域卡原文', source), tableLink('英文 SRD 2.0', 'https://www.daggerheart.com/srd/'),
    tableLink('来源与授权', 'https://github.com/zzhhaannggddii22-hash/Trpg-gm-workbench/blob/main/knowledge/Trpg-gm-workbench/Systems/Daggerheart/Reference_Data/LICENSE_AND_ATTRIBUTION.md'));
  panel.append(make('h3', '核心领域'), intro, sources, filters, status, list);
  let cards, pending;

  function render() {
    if (!cards) return;
    const term = query.value.trim().toLowerCase();
    let count = 0;
    const groups = [];
    for (const [id, zh, description] of domains) {
      if (domain.value && domain.value !== id) continue;
      const rows = cards.filter(card => card.domain === id && (!level.value || String(card.level) === level.value) &&
        (card.name + ' ' + (cardNames[card.name]?.[0] ?? '')).toLowerCase().includes(term));
      if (!rows.length) continue;
      count += rows.length;
      const group = make('section', '', 'rules-domain-group');
      const available = profiles.filter(profile => profile.domains.split('／').some(label => label.endsWith(' ' + id)));
      group.append(make('h4', zh + ' [' + id + ']'), make('p', description + ' · ' + available.map(profile => profile.name).join('、')));
      for (const card of rows) {
        const [name, anchor] = cardNames[card.name] || [card.name, ''];
        const detail = make('details', '', 'rules-source rules-domain-card');
        const heading = make('summary', name === card.name ? name : name + ' [' + card.name + ']');
        heading.append(make('small', card.level + ' 级 · ' + (types[card.type] || card.type) + ' · 回想 ' + card.recall));
        detail.append(heading);
        detail.addEventListener('toggle', () => {
          if (!detail.open || detail.childElementCount > 1) return;
          detail.append(make('small', '英文 SRD 2.0 · Core Set'),
            make('p', card.text, 'rules-excerpt'),
            tableLink('查看中文卡面', source + (anchor ? '#' + anchor : '')));
        });
        group.append(detail);
      }
      groups.push(group);
    }
    list.replaceChildren(...groups);
    status.textContent = count ? count + ' 张核心领域卡' : '没有符合条件的领域卡。';
  }
  filters.addEventListener('input', render);

  async function open(selected) {
    if (selected && domains.some(([id]) => id === selected)) {
      domain.value = selected;
      level.value = query.value = '';
    }
    if (cards) return render();
    if (pending) return pending;
    status.textContent = '正在读取领域卡…';
    list.replaceChildren();
    pending = loadCards().then(data => {
      cards = data.cards;
      render();
    }).catch(error => {
      status.textContent = error.detail || error.message;
      const retry = make('button', '重试', 'ghost');
      retry.type = 'button';
      retry.onclick = () => open();
      list.append(retry);
    }).finally(() => { pending = null; });
    return pending;
  }
  return open;
}
