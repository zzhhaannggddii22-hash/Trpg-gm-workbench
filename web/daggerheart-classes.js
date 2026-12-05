export const classSource = 'https://www.daggerheart.cn/SRD/core-resources/classes/';

export const subclassNames = {
  Troubadour: '游唱乐手', Wordsmith: '言文巧匠',
  'Warden of the Elements': '元素结社', 'Warden of Renewal': '复兴结社',
  Stalwart: '坚毅铁卫', Vengeance: '复仇战卫',
  Beastbound: '驯兽大师', Wayfinder: '寻路斥候',
  Nightwalker: '黑夜行者', Syndicate: '帮派豪杰',
  'Divine Wielder': '神兵驭者', 'Winged Sentinel': '翔翼哨兵',
  'Elemental Origin': '元素起源', 'Primal Origin': '原初起源',
  'Call of the Brave': '勇气呼唤', 'Call of the Slayer': '屠戮呼唤',
  'School of Knowledge': '知识学派', 'School of War': '战争学派',
};

export const classes = [
  {
    name: '吟游诗人', english: 'Bard', domains: '优雅 Grace／典籍 Codex', evasion: 10, hp: 5, trait: '风度',
    role: '用表演和言语建立队伍优势。适合喜欢协作、谈判，也愿意在关键时刻主动改变敌人难度的玩家。',
    feature: '鼓舞（Rally）每场可用一次，给你和每位盟友各一枚鼓舞骰。1 级用 d6，5 级升至 d8。使用者可将骰面加入自己的行动、反应或伤害掷骰，或清同等压力。场次结束清除未用的骰子。',
    hope: 'Make a Scene · 花 3 希望，使近距离内一个目标暂时分心，其难度降低 2。让队友先确认能否趁这个窗口进攻。',
    example: '关卡审问时先编一段能打动守卫的故事。对方仍不松口，再表演制造分心，让队友趁机穿过。',
    branches: [
      ['Troubadour', '乐曲分别用于近距离群体治伤、令目标暂时脆弱或为同伴提供希望。', 'Maestro 让收到鼓舞骰的盟友可以获得希望或清压力。', 'Virtuoso 增加每种乐曲在长休间的可用次数。'],
      ['Wordsmith', '每长休一次用演说清除远距离内盟友各 2 压力。为打动、说服或冒犯对方而掷骰后，可花 1 希望加 1d4。', 'Eloquent 每场一次，鼓励盟友时可让其找到普通工具、免费受到帮助，或在下次休息多做一次行动。', 'Epic Poetry 将鼓舞骰升到 d10。以纪事口吻描述帮助盟友时，也可用 d10 作优势骰。'],
    ],
  },
  {
    name: '德鲁伊', english: 'Druid', domains: '贤者 Sage／奥术 Arcana', evasion: 10, hp: 6, trait: '本能',
    role: '靠兽形和自然魔法解决地形难题，也能在控制战场与治疗中发挥。',
    feature: '兽形（Beastform）允许变成可用位阶的形态，通常标压力。先核对形态的属性、闪避修正、攻击和特性，以及变回原形的条件。Wildtouch 给角色一些轻微自然魔法。',
    hope: 'Evolution · 花 3 希望，以希望替代变形的压力成本，并在变形期间将一个属性提高 1。',
    example: '变身前先说目标是搜寻、赶路还是扑倒敌人。适合穿管线的小兽和负责守住坑道的猛兽，分别要查不同形态。',
    branches: [
      ['Warden of the Elements', 'Elemental Incarnation 用压力换取元素形态，按需要选择火、土、水或风。', 'Elemental Aura 将元素影响扩展到附近角色。', 'Elemental Dominion 解锁各元素更强的效果。'],
      ['Warden of Renewal', 'Clarity of Nature 和 Regeneration 提供恢复与治伤。', 'Regenerative Reach 和 Warden’s Protection 扩大援助范围与保护机会。', 'Defender 让队友在危机中得到额外防护。'],
    ],
  },
  {
    name: '守护者', english: 'Guardian', domains: '勇气 Valor／利刃 Blade', evasion: 9, hp: 7, trait: '无',
    role: '站在威胁和盟友之间，用护甲、位置和强韧撑起前线。',
    feature: '势不可挡（Unstoppable）使用一枚会随着造成伤害而增长的骰子。开启时先记初始骰面。期间物理伤害降档、伤害掷骰增加骰面值，并抵御束缚和脆弱。骰面增长超过上限时退出，5 级升级骰子。',
    hope: 'Frontline Tank · 花 3 希望清除 2 个护甲槽标记。',
    example: '退到楼梯口卡住追兵，让受伤队友撤退。考虑先承一次攻击还是等对手真正封住退路再开启势不可挡。',
    branches: [
      ['Stalwart', 'Unwavering 与 Iron Will 强调伤害阈值和用护甲抵御来袭。', 'Unrelenting 与 Partners-in-Arms 继续强化承伤，并帮助邻近盟友。', 'Undaunted 与 Loyal Protector 将自身硬度和替盟友挡险推到最高阶。'],
      ['Vengeance', 'At Ease 与 Revenge 关注压力余量和受伤后的反击。', 'Act of Reprisal 将反制机会延伸到同伴受伤时。', 'Nemesis 加强对持续威胁你或同伴的敌人的报复。'],
    ],
  },
  {
    name: '游侠', english: 'Ranger', domains: '骸骨 Bone／贤者 Sage', evasion: 12, hp: 6, trait: '敏捷',
    role: '追踪一个关键目标，或和训练有素的伴兽一起控场。',
    feature: '猎手专注（Ranger’s Focus）花 1 希望攻击，命中才标记专注目标。你知道它的方向，对它造成伤害会令它标压力，攻击失手时可以结束专注以重掷二元骰。',
    hope: 'Hold Them Off · 武器攻击成功时花 3 希望，将同一个攻击掷骰用于射程内另外两个敌人。',
    example: '敌方信使即将溜进巷子时先把他设为专注目标。追丢视线后，仍可用方向缩小搜索范围。',
    branches: [
      ['Beastbound', 'Companion 给你一名伴兽和独立伴兽卡，记下伴兽经历、指令和成长。', 'Expert Training 与 Battle-Bonded 强化伴兽能力及战斗联动。', 'Advanced Training 与 Loyal Friend 增强训练和双方在紧急状况中的互救。'],
      ['Wayfinder', 'Ruthless Predator 和 Path Forward 为攻击与追踪提供工具。', 'Elusive Predator 加强你在持续追猎中的自保。', 'Apex Predator 强化锁定猎物后的攻击表现。'],
    ],
  },
  {
    name: '游荡者', english: 'Rogue', domains: '午夜 Midnight／优雅 Grace', evasion: 12, hp: 6, trait: '灵巧',
    role: '利用遮蔽、队友的位置和人脉，在潜入、社交与突袭之间切换。',
    feature: '隐蔽（Cloaked）取代普通隐藏，敌人移动到通常能看到你的地方时，静止的你仍可保持隐蔽。攻击或移动结束时落在敌人视线内会结束隐蔽。偷袭命中时，处于隐蔽或目标有你的盟友在其近战范围内，就按位阶加等量 d6 伤害。',
    hope: 'Rogue’s Dodge · 花 3 希望获得 +2 闪避，直到下一次被成功攻击，或持续到下次休息。',
    example: '如果找不到藏身处，就和守护者分工。让守护者贴住敌人，你依然可从合适位置触发偷袭。',
    branches: [
      ['Nightwalker', 'Shadow Stepper 让你借阴影走位，按距离和光线条件使用。', 'Dark Cloud 与 Adrenaline 扩展遮蔽和行动机会。', 'Fleeting Shadow 与 Vanishing Act 让阴影机动与脱离更可靠。'],
      ['Syndicate', 'Well-Connected 在有足够人口的地方建立能帮忙的联系人。', 'Contacts Everywhere 扩大接触人脉时能找到的帮助。', 'Reliable Backup 加强危急情形中外援的可靠性。'],
    ],
  },
  {
    name: '神使', english: 'Seraph', domains: '辉耀 Splendor／勇气 Valor', evasion: 9, hp: 7, trait: '力量',
    role: '用祈祷骰支援关键掷骰、缓和来袭或补充希望，同时拥有治疗与前线能力。',
    feature: '每场开始按子职业施法属性掷对应数量的 d4 存为祈祷骰。依卡面分配给自己或远距离内的盟友，可减少来袭伤害、追加掷骰结果或提供希望。场次结束清除未花的骰子。',
    hope: 'Life Support · 花 3 希望，清除近距离内一名盟友的 1 格生命点。',
    example: '队友在试图阻止仪式时总值差一点。先确认触发的使用窗口，再用一枚祈祷骰补足缺口。',
    branches: [
      ['Divine Wielder', 'Spirit Weapon 与 Sparing Touch 提供神圣武器和接触治疗。', 'Devout 增强祈祷或治愈方面的能力。', 'Sacred Resonance 提升借神圣力量发动的行动。'],
      ['Winged Sentinel', 'Wings of Light 解锁有明确条件的飞行。', 'Ethereal Visage 扩展飞行形态的表现与影响。', 'Ascendant 与 Power of the Gods 加强空中机动和神圣打击。'],
    ],
  },
  {
    name: '术士', english: 'Sorcerer', domains: '奥术 Arcana／午夜 Midnight', evasion: 10, hp: 6, trait: '本能',
    role: '从自身魔力获取情报、欺骗视线或推动强力法术，善于临时调整手里的牌。',
    feature: 'Arcane Sense 感知近距离魔力存在。Minor Illusion 需施法掷骰，以小型视觉幻象影响场景。Channel Raw Power 每长休一次，把配置卡移进宝库换希望或强化一次伤害法术。',
    hope: 'Volatile Magic · 花 3 希望重掷一次魔法伤害攻击的任意数量伤害骰。',
    example: '可以先用幻象骗开巡逻，等队友找到靶心再倾注魔力。事先决定哪张领域卡能暂时舍弃。',
    branches: [
      ['Elemental Origin', 'Elementalist 选择并运用元素，以它改变场景或强化法术。', 'Natural Evasion 利用元素帮自己抵御来袭。', 'Transcendence 提供更强的元素表现。'],
      ['Primal Origin', 'Manipulate Magic 允许改造法术的部分参数，按牌面选择。', 'Enchanted Aid 强化帮助盟友时投入的魔力。', 'Arcane Charge 把高阶魔力转成额外爆发。'],
    ],
  },
  {
    name: '战士', english: 'Warrior', domains: '利刃 Blade／骸骨 Bone', evasion: 11, hp: 6, trait: '无',
    role: '靠武器和站位封住敌人的路线，同时保留灵活的兵器选择。',
    feature: '敌人在你的近战范围内试图离开时，可做借机攻击的反应，按成功或关键成功选阻止移动、武器伤害或跟上。Combat Training 让你装备武器时忽略负重限制，并让物理伤害掷骰加上等级。',
    hope: 'No Mercy · 花 3 希望，直到下次休息前，攻击掷骰获得 +1。',
    example: '站在撤离通道口，让敌人在绕过你时交出选择。别忘了借机攻击是指定反应，按反应规则处理。',
    branches: [
      ['Call of the Brave', 'Courage 与 Battle Ritual 把勇气和休整仪式变成资源。', 'Rise to the Challenge 强化险境中的表现。', 'Camaraderie 将勇气带来的帮助扩展到同伴。'],
      ['Call of the Slayer', 'Slayer 把战斗积累转成可用的额外骰。', 'Weapon Specialist 增加武器使用与额外骰的联动。', 'Martial Preparation 允许在准备阶段积累后续战斗的资源。'],
    ],
  },
  {
    name: '法师', english: 'Wizard', domains: '典籍 Codex／辉耀 Splendor', evasion: 11, hp: 5, trait: '知识',
    role: '用知识和持续研究处理复杂问题，能提前准备多样的法术工具。',
    feature: 'Prestidigitation 可以做细微且无害的便捷魔法。Strange Patterns 在 1–12 中选一个数，任一二元骰出现这个点数时可得希望或清压力，长休时可换所选数。',
    hope: 'Not This Time · 花 3 希望，迫使远距离内一名敌人重掷攻击或伤害掷骰。',
    example: '用知识确认古门的结构与符文，准备把资源用在真正危险的一步。敌人伤害高得会让队友倒下时，考虑强迫它重掷。',
    branches: [
      ['School of Knowledge', 'Prepared 与 Adept 扩充法术准备和学习资源。', 'Accomplished 与 Perfect Recall 强化知识与曾经准备过的内容。', 'Brilliant 与 Honed Expertise 强化熟练掌握的法术和经历。'],
      ['School of War', 'Battlemage 与 Face Your Fear 把战斗和恐惧遭遇变成可用机会。', 'Conjure Shield 与 Fueled by Fear 增加防守和恐惧联动。', 'Thrive in Chaos 与 Have No Fear 强化在混乱局势中的战斗施法。'],
    ],
  },
];
