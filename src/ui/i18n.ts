import type { Text } from './host.ts';

export type Lang = 'en' | 'zh';

/** Every string of the interface, English first, 中文 second. Facts about the campus are not here; they live in data/content with their sources. */
const S = {
  title: ['Emory Virtual Campus', '埃默里虚拟校园'],
  headline: ['Walk the *real* campus', '走进真实的校园'],
  tagline: ['Emory’s Atlanta campus, at any hour and in any season. Buildings, paths and trees stand where survey data puts them.', '埃默里大学亚特兰大校区，任你挑选时刻与季节。楼宇、道路和树木的位置，都来自实测数据。'],
  independent: ['An independent project. Not an official Emory University site unless Emory adopts it.', '本项目为独立制作。除非埃默里大学正式采用，否则并非校方网站。'],
  close: ['Close', '关闭'], language: ['Language', '语言'], newTab: ['opens in a new tab', '在新标签页打开'],

  'load.label': ['The map comes with the campus, which is still loading.', '校园仍在加载，地图随后就到。'], 'load.wait': ['Loading', '正在加载'], 'load.soon': ['Almost ready', '马上就好'], 'load.about': ['{a} of about {b} MB', '{a} MB，共约 {b} MB'], 'load.last': ['Setting up light and shadow', '正在布置光影'], 'load.open': ['The campus is ready.', '校园已经就绪。'], 'load.fact': ['Good to know', '你知道吗'],
  'load.f1': ['Every tree here grows where an airborne laser scan found one.', '这里的每一棵树，都长在机载激光雷达测到的位置上。'],
  'load.f2': ['The ground follows a survey with a height for every metre.', '地面的起伏来自实测高程，每隔一米就有一个数据。'],
  'load.f3': ['The sun rises and sets at the true times for Atlanta.', '太阳按照亚特兰大的真实时刻升起、落下。'],
  'load.f4': ['White, grey and pink Georgia marble covers many walls around the Quad.', '方院四周的许多外墙，用的是佐治亚州出产的白、灰、粉三色大理石。'],

  'start.choose': ['Choose who you walk as', '选择你的角色'], 'start.go': ['Explore the campus', '开始自由探索'], 'start.previous': ['Previous person', '上一位'], 'start.next': ['Next person', '下一位'],
  credits: ['Credits and sources', '制作与数据来源'], 'cr.files': ['Every file in detail', '逐项清单'], 'cr.note': ['Who made it, where it comes from, under which licence, and what we changed.', '每个文件的作者、出处、许可，以及我们做过的改动。清单以英文撰写。'],
  'cr.map': ['Map', '地图'], 'cr.map.by': ['Outlines of buildings, streets, walks and lawns © [OpenStreetMap contributors](https://www.openstreetmap.org/copyright), Open Database License (ODbL).', '© [OpenStreetMap 贡献者](https://www.openstreetmap.org/copyright)，采用开放数据库许可（ODbL）。楼宇、道路、步道和草坪的轮廓均来自这里。'],
  'cr.text': ['Texts', '文字'], 'cr.text.by': ['Written for this project. The facts come from public pages of [Emory University](https://www.emory.edu) and others, opened in December 2026; every place lists its own.', '由本项目撰写。事实依据[埃默里大学](https://www.emory.edu)等机构的公开网页，查阅于 2026 年 12 月；每个地点都列有自己的来源。'],
  'cr.land': ['Land and trees', '地形与树木'], 'cr.land.by': ['Laser survey of the [U.S. Geological Survey](https://www.usgs.gov/3d-elevation-program), 2018, and aerial photographs of the U.S. Department of Agriculture, October 2025. Public domain.', '[美国地质调查局](https://www.usgs.gov/3d-elevation-program) 2018 年激光雷达测量，以及美国农业部 2025 年 10 月航空影像。公有领域。'],
  'cr.surface': ['Stone, bark, soil', '石材、树皮与土壤'], 'cr.surface.by': ['Surface scans by [ambientCG](https://ambientcg.com) and [Poly Haven](https://polyhaven.com). CC0.', '材质扫描来自 [ambientCG](https://ambientcg.com) 与 [Poly Haven](https://polyhaven.com)。CC0。'],
  'cr.people': ['People', '人物'], 'cr.people.by': ['All invented; nobody shown is a real member of Emory. Bodies and movements from [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox) (MIT) and [Mesh2Motion](https://github.com/Mesh2Motion/mesh2motion-app) (CC0), a backpack from Google Scanned Objects ([CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)).', '全部为虚构人物，与埃默里的任何师生无关。人物模型与动作来自 [Microsoft Rocketbox](https://github.com/microsoft/Microsoft-Rocketbox)（MIT）和 [Mesh2Motion](https://github.com/Mesh2Motion/mesh2motion-app)（CC0），背包来自 Google Scanned Objects（[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)）。'],
  'cr.sound': ['Sounds', '声音'], 'cr.sound.by': ['Birds recorded by G. McGrane ([Wikimedia Commons](https://commons.wikimedia.org)); crickets, rain, thunder and water by the [U.S. National Park Service](https://www.nps.gov/subjects/sound/); footsteps and small things by Kenney, Fantozzi, TinyWorlds, Corsica_S and rubberduck ([OpenGameArt](https://opengameart.org)); squirrel and dove from [iNaturalist](https://www.inaturalist.org); voices from [LibriVox](https://librivox.org). Public domain and CC0.', '鸟鸣由 G. McGrane 录制（[维基共享资源](https://commons.wikimedia.org)）；蟋蟀、雨、雷与溪流来自[美国国家公园管理局](https://www.nps.gov/subjects/sound/)；脚步与各种小声响来自 Kenney、Fantozzi、TinyWorlds、Corsica_S 与 rubberduck（[OpenGameArt](https://opengameart.org)）；松鼠与鸽子来自 [iNaturalist](https://www.inaturalist.org)；人声来自 [LibriVox](https://librivox.org)。公有领域与 CC0。'],
  'cr.code': ['Software', '软件'], 'cr.code.by': ['[three.js](https://threejs.org) and other open libraries, listed under “Interface and maps” below.', '[three.js](https://threejs.org) 及其他开源库，详见下方“Interface and maps”一项。'],
  'cr.type': ['Typefaces', '字体'], 'cr.type.by': ['Crimson Pro, Open Sans and Noto Serif SC, SIL Open Font License.', 'Crimson Pro、Open Sans 与思源宋体（Noto Serif SC），SIL 开放字体许可。'],

  'key.move': ['Move', '移动'], 'key.sprint': ['Run', '奔跑'], 'key.walk': ['Walk slowly, or jog again', '切换慢走与慢跑'], 'key.jump': ['Jump', '跳跃'], 'key.look': ['Look around', '环顾四周'], 'key.near': ['Look closer', '拉近细看'],
  'key.zoom': ['Camera closer or farther', '拉近或拉远镜头'], 'key.view': ['Through your own eyes, or over the shoulder', '切换第一人称与第三人称'], 'key.use': ['Read, sit, ride, say hello', '阅读、坐下、骑车、打招呼'], 'key.map': ['Campus map', '校园地图'],
  'key.time': ['Time and weather', '时间与天气'], 'key.photo': ['Photo mode', '拍照模式'], 'key.guide': ['End the route or the ride', '结束导航或骑行'], 'key.help': ['Help', '帮助'], 'key.menu': ['Menu', '菜单'], 'key.names': ['Hold: what are these buildings?', '按住：查看楼宇名称'], 'key.range': ['Range of the round map', '切换小地图范围'], 'key.gesture': ['Gestures', '动作'], 'key.answer': ['Answer', '选择回答'], 'key.bell': ['Ring the bell', '按车铃'], 
  'key.mouse': ['Mouse', '鼠标'], 'key.right': ['Right button', '右键'], 'key.wheel': ['Wheel', '滚轮'], 'key.space': ['Space', '空格'], 'key.shift': ['Shift', 'Shift'],

  'hud.read': ['Read about {name}', '了解{name}'], 'hud.sit': ['Sit', '坐下'], 'hud.stand': ['Stand up', '起身'], 'hud.talk': ['Say hello', '打个招呼'], 'hud.use': ['Use', '使用'], 'hud.click': ['Click the picture to look around', '点击画面即可环顾四周'],
  'hud.map': ['Map', '地图'], 'hud.time': ['Time and weather', '时间与天气'], 'hud.photo': ['Photo', '拍照'], 'hud.menu': ['Menu', '菜单'], 'hud.names': ['Names', '楼名'], 'hud.gesture': ['Gestures', '动作'], 'hud.goon': ['Go on', '继续'], 'hud.range': ['{dist} around you', '周围 {dist}'], 'hint.walk': ['walk', '行走'], 'hint.look': ['look around', '环顾'], 'hint.run': ['run', '奔跑'], 'hint.jump': ['jump', '跳跃'], 'hint.map': ['map', '地图'], 'hint.help': ['help', '帮助'],
  'where.at': ['At {name}', '{name}旁'], 'where.near': ['Near {name}', '{name}附近'],
  'dir.n': ['N', '北'], 'dir.ne': ['NE', '东北'], 'dir.e': ['E', '东'], 'dir.se': ['SE', '东南'], 'dir.s': ['S', '南'], 'dir.sw': ['SW', '西南'], 'dir.w': ['W', '西'], 'dir.nw': ['NW', '西北'],

  'guide.in': ['in {dist}', '{dist} 后'], 'guide.now': ['now', '就在这里'], 'guide.stop': ['Stop', '结束'], 'guide.menu': ['End the route', '结束导航'],
  min: ['{n} min', '{n} 分钟'], minUnder: ['under a minute', '不到 1 分钟'],

  'map.title': ['Map', '地图'], 'map.list': ['All places', '全部地点'], 'map.begin': ['Start here', '从这里开始'], 'map.search': ['Search places', '搜索地点'], 'map.clear': ['Clear search', '清除搜索'], 'map.all': ['All', '全部'], 'map.more': ['More', '更多'], 'map.places': ['{n} places', '{n} 个地点'], 'map.tabPlaces': ['Places', '地点'], 'map.tabWalks': ['Suggested walks', '推荐路线'], 'map.show': ['Also show on the map', '地图上同时显示'], 'map.been': ['You have been here', '你去过这里'],
  'map.none': ['Nothing matches “{q}”. Try a building, a street, or a word such as “library”.', '没有找到“{q}”。可以试试楼名、路名，或“图书馆”这样的词。'],
  'map.guide': ['Show me the way', '带我去'], 'map.go': ['Go there now', '直接到达'], 'map.walk': ['Walk me there', '自动步行前往'], 'map.read': ['Read more', '详细介绍'], 'map.bikes': ['Bicycles', '自行车'], 'map.bike': ['Bicycle to ride', '可以骑的自行车'], 'map.shuttles': ['Shuttle stops', '校车站'], 'map.stop': ['Shuttle stop', '校车站'], 'map.disc': ['Frisbee', '飞盘'], 'map.art': ['Outdoor art', '户外艺术'], 'map.free': ['Step-free ways', '无台阶路线'], 'map.freeNote': ['Green ways have no steps, red marks are steps, as recorded in OpenStreetMap. If your visit depends on it, please confirm with Emory first.', '绿色为无台阶路线，红色为台阶，数据来自 OpenStreetMap。如果行程有赖于此，请先向埃默里确认。'], 'map.byArtist': ['{artist}, {year}', '{artist}，{year}'],
  'map.stepfree': ['Avoid steps', '避开台阶'], 'map.nostep': ['No step-free way is recorded, so this route includes steps.', '数据中没有全程无台阶的走法，当前路线包含台阶。'], 'map.steps': ['Steps on the way: {n}', '途中台阶：{n} 处'], 'map.nosteps': ['No steps on this route', '全程没有台阶'],
  'map.noroute': ['No walking route is recorded to this place.', '数据中没有通往此处的步行路线。'], 'map.climb': ['{up} up, {down} down', '上升 {up}，下降 {down}'], 'map.in': ['Zoom in', '放大'], 'map.out': ['Zoom out', '缩小'], 'map.me': ['Centre on me', '回到我的位置'],
  'map.unknown': ['No description yet. Name and outline come from OpenStreetMap.', '暂无介绍。名称与轮廓来自 OpenStreetMap。'], 'map.osm': ['© OpenStreetMap contributors', '© OpenStreetMap 贡献者'], 'map.data': ['Trees and heights from USGS lidar', '树木与高度来自 USGS 激光雷达'], 'map.label': ['Campus map. Drag to move, scroll to zoom.', '校园地图。拖动可移动，滚动可缩放。'],

  'place.tip': ['Visitor tip', '参观提示'], 'place.facts': ['At a glance', '基本信息'], 'place.door': ['Going in', '能进去吗'], 'place.access': ['Step-free access', '无障碍通行'], 'place.official': ['Official page', '官方网页'], 'place.sources': ['Sources', '资料来源'], 'place.show': ['Show on map', '在地图上查看'],
  'talk.with': ['Talking to {name}', '与{name}交谈'],
  'visit.title': ['Visiting', '参观指南'], 'visit.lead': ['What to know before you come in person', '实地参观之前，先了解这些'], 'visit.checked': ['Checked on {date}. Confirm on the official page before you travel.', '核对于 {date}。出行前请以官方网页为准。'], 'visit.empty': ['Visitor information is not available in this version.', '此版本暂无参观信息。'],

  'walks.all': ['All walks', '全部路线'], 'walks.lead': ['Stops along real walkways. Leave a walk whenever you like.', '沿真实步道串起若干地点，随时可以离开。'], 'walks.stops': ['{n} stops', '{n} 站'], 'walks.start': ['Go to the first stop', '直接到第一站'], 'walks.stop': ['Stop {i} of {n}', '第 {i} 站，共 {n} 站'],
  'walks.done': ['This is the last stop of the walk.', '这是这条路线的最后一站。'],
  'sky.title': ['Time and weather', '时间与天气'], 'sky.season': ['Season', '季节'], 'sky.weather': ['Weather', '天气'], 'sky.pace': ['Pace of time', '时间流速'], 'sky.hour': ['Time of day', '时刻'], 'sky.now': ['Now in Atlanta', '亚特兰大此刻'],
  'sky.still': ['Still', '静止'], 'sky.real': ['Real time', '实时'], 'sky.fast': ['1 min = 1 h', '1 分钟 = 1 小时'], 'sky.rise': ['Sunrise', '日出'], 'sky.set': ['Sunset', '日落'],
  spring: ['Spring', '春'], summer: ['Summer', '夏'], autumn: ['Fall', '秋'], winter: ['Winter', '冬'],
  clear: ['Clear', '晴'], partly: ['Partly cloudy', '多云'], overcast: ['Overcast', '阴'], rain: ['Rain', '雨'], storm: ['Storm', '雷雨'], fog: ['Fog', '雾'], snow: ['Snow', '雪'],
  'part.night': ['Night', '夜晚'], 'part.dawn': ['Dawn', '黎明'], 'part.morning': ['Morning', '上午'], 'part.midday': ['Midday', '正午'], 'part.afternoon': ['Afternoon', '下午'], 'part.golden': ['Golden hour', '黄金时刻'], 'part.dusk': ['Dusk', '黄昏'],

  'photo.title': ['Photo mode', '拍照模式'], 'photo.take': ['Take photo', '拍照'], 'photo.saved': ['Photo saved to your downloads', '照片已保存到下载文件夹'], 'photo.failed': ['The photo could not be saved. Please try again.', '照片未能保存，请重试。'], 'photo.zoom': ['Zoom', '变焦'], 'photo.frame': ['Frame', '画幅'], 'photo.grid': ['Thirds', '三分线'], 'photo.full': ['Full', '全幅'],
  'photo.hint.touch': ['Drag the picture to look around.', '拖动画面，环顾四周。'], 'photo.hint': ['Drag to look. W A S D to move, Q and E for lower and higher.', '拖动画面环顾，W A S D 移动，Q / E 降低或升高。'], 'photo.leave': ['Leave photo mode', '退出拍照'], 'photo.with': ['In the picture: {names}', '照片中有：{names}'],

  'set.title': ['Settings', '设置'], 'set.picture': ['Picture', '画面'], 'set.controls': ['Controls', '操作'], 'set.sound': ['Sound', '声音'], 'set.reading': ['Reading', '阅读'],
  'set.quality': ['Quality', '画质'], 'set.auto': ['Automatic', '自动'], 'set.autoNow': ['Automatic, now {tier}', '自动，当前为{tier}'], 'set.low': ['Low', '低'], 'set.medium': ['Medium', '中'], 'set.high': ['High', '高'], 'set.ultra': ['Ultra', '极高'],
  'set.fov': ['Field of view', '视野'], 'set.sens': ['Mouse sensitivity', '鼠标灵敏度'], 'set.invert': ['Invert vertical look', '反转垂直视角'], 'set.master': ['Overall', '总音量'], 'set.music': ['Music', '音乐'], 'set.nature': ['Nature and weather', '自然与天气'], 'set.people': ['People and traffic', '人声与车流'], 'set.steps': ['Footsteps', '脚步声'], 'set.ui': ['Interface', '界面'],
  'set.motion': ['Reduced motion', '减少动态效果'], 'set.motionAuto': ['As in system', '跟随系统'], on: ['On', '开'], off: ['Off', '关'], 'set.text': ['Text size', '文字大小'], 'set.units': ['Distances', '距离单位'], 'set.metres': ['Metres', '米'], 'set.feet': ['Feet and miles', '英尺和英里'],
  'set.hud': ['On-screen help', '画面提示'], 'set.hudFull': ['Full', '完整'], 'set.hudQuiet': ['Quiet', '精简'], 'set.hudHelp': ['Quiet fades out while nothing happens. Off leaves only prompts and conversations.', '“精简”会在无事时淡出；“关”只保留操作提示和对话。'], 'set.names': ['Names of buildings', '楼宇名称'], 'set.namesHold': ['While N is held', '按住 N 时显示'], 'set.namesTouch': ['On a long press', '长按时显示'], 'set.namesAlways': ['Always', '始终显示'], 'set.qualityHelp': ['Automatic lowers detail when the picture stutters.', '画面不流畅时，自动模式会降低细节。'], 'set.full': ['Full screen', '全屏'],

  'help.title': ['Help', '帮助'], 'help.lead': ['Keys and controls', '按键与操作'], 'help.now': ['Right now', '当前活动'], 'help.walk': ['On foot', '行走'], 'help.do': ['Along the way', '沿途'], 'help.see': ['Find your way', '认路'], 'help.touch': ['Left thumb walks, right thumb looks. Push the stick past its rim to run. Press and hold the picture to see what the buildings are called. Tap the sign at the top to end a route.', '左手拇指移动，右手拇指环顾。把摇杆推过边缘即可奔跑。长按画面可查看楼宇名称，点按顶部的路牌可结束导航。'], 'help.pad': ['A game controller works too: left stick walks, right stick looks, right trigger runs, A jumps, X uses, Y changes the view, LB shows names, RB opens gestures, the cross answers. Back is the map, Start the menu.', '也可以使用游戏手柄：左摇杆移动，右摇杆环顾，右扳机奔跑，A 跳跃，X 互动，Y 切换视角，LB 显示楼名，RB 打开动作，方向键选择回答。Back 打开地图，Start 打开菜单。'],

  'pause.continue': ['Continue', '继续'], 'pause.music': ['Music', '音乐'], 'pause.character': ['Change character', '更换角色'],
  'touch.jump': ['Jump', '跳'], 'touch.move': ['Walk', '行走'], 'touch.look': ['Look around', '环顾'], 'touch.bell': ['Bell', '车铃'], 'touch.off': ['Get off', '下车'],
  'gpu.soft': ['This browser draws without your graphics card: switch on hardware acceleration in its settings, start it again, and the walk will be smooth.', '浏览器目前没有使用显卡：请在浏览器设置中开启“硬件加速”并重新启动浏览器，漫步就会流畅。'],
  'gpu.lost': ['Your browser has reset the graphics system. Reload the page to continue.', '浏览器重置了图形系统，请重新加载页面继续。'], 'gpu.reload': ['Reload', '重新加载'],
  'fail.webgl': ['To walk the campus, please open this page in a current Chrome, Edge, Firefox or Safari and switch on hardware acceleration in the browser’s settings; the 3D view needs WebGL 2.', '想在校园里漫步，请用新版 Chrome、Edge、Firefox 或 Safari 打开本页，并在浏览器设置中开启“硬件加速”；三维画面需要 WebGL 2。'],
  'fail.net': ['Part of the campus could not be loaded. Check your connection, then reload the page.', '部分校园数据未能加载。请检查网络连接，然后重新加载页面。'],

  'cat.landmark': ['Landmarks', '地标'], 'cat.academic': ['Academic', '教学楼'], 'cat.library': ['Libraries', '图书馆'], 'cat.museum': ['Museum', '博物馆'], 'cat.arts': ['Arts', '艺术'], 'cat.student': ['Student life', '学生生活'], 'cat.dining': ['Food', '餐饮'], 'cat.housing': ['Housing', '宿舍'],
  'cat.athletics': ['Athletics', '体育'], 'cat.worship': ['Spiritual life', '宗教'], 'cat.nature': ['Nature', '自然'], 'cat.health': ['Health', '医疗'], 'cat.transport': ['Getting around', '交通'], 'cat.visitor': ['Visitors', '访客'], 'cat.outdoor': ['Outdoors', '户外'], 'cat.research': ['Research', '科研'], 'cat.admin': ['Administration', '行政'], 'cat.other': ['Other', '其他'],
} as const satisfies Record<string, readonly [string, string]>;

export type Key = keyof typeof S;
let lang: Lang = 'en';
export const getLang = (): Lang => lang;
export function setLang(l: Lang): void { lang = l; }
export function t(k: Key, v?: Record<string, string | number>): string {
  let s: string = S[k][lang === 'zh' ? 1 : 0]; if (v) for (const n in v) s = s.replace(`{${n}}`, String(v[n])); return s;
}
export const has = (k: string): k is Key => k in S;
/** One word between asterisks is set in italics, the only place where italics occur. */
export function rich(s: string): (string | HTMLElement)[] { return s.split('*').map((x, i) => { if (!(i % 2)) return x; const e = document.createElement('em'); e.textContent = x; return e; }); }
/** No line begins with the dot of a foreign name; it may end with one. */
const dots = (s: string): string => (s.includes('·') ? s.replace(/·/g, '\u2060·') : s);
/** Content text in the current language; falls back to the other one rather than showing nothing. */
export function pick(x: Text | string | null | undefined): string {
  if (!x) return ''; if (typeof x === 'string') return x; return lang === 'zh' ? dots(x.zh || x.en || '') : x.en || x.zh || '';
}

let units: 'm' | 'ft' = 'm';
/** A name set as a heading. Chinese has no spaces, so this marks where a long name may turn: after a middle dot, and before the word that says what the thing is. */
export function heading(x: Text | string | null | undefined): string {
  const s = pick(x); return lang === 'zh' ? s.replace(/·/g, '·\u200B').replace(/(.{3})(图书馆|博物馆|礼拜堂|教堂|停车楼|体育馆|球场|中心|大楼|学院|医院|书店|剧院|广场|花园|保护区)$/, '$1\u200B$2') : s;
}
export function setUnits(u: 'm' | 'ft'): void { units = u; }
/** Walking distance, rounded the way a person would say it. */
export function dist(m: number): string {
  if (units === 'ft') {
    const f = m * 3.28084; if (f < 1000) return `${Math.max(10, Math.round(f / (f < 200 ? 10 : 50)) * (f < 200 ? 10 : 50))} ${lang === 'zh' ? '英尺' : 'ft'}`;
    return `${(m / 1609.344).toFixed(m < 1609 ? 2 : 1).replace(/0$/, '')} ${lang === 'zh' ? '英里' : 'mi'}`;
  }
  if (m < 995) return `${Math.max(5, Math.round(m / (m < 100 ? 5 : 10)) * (m < 100 ? 5 : 10))} ${lang === 'zh' ? '米' : 'm'}`;
  return `${(m / 1000).toFixed(1)} ${lang === 'zh' ? '公里' : 'km'}`;
}
/** Heights and climbs. */
export const height = (m: number): string => (units === 'ft' ? `${Math.round(m * 3.28084)} ${lang === 'zh' ? '英尺' : 'ft'}` : `${Math.round(m)} ${lang === 'zh' ? '米' : 'm'}`);
export const WALK_SPEED = 1.35;
export function duration(s: number): string { return s < 45 ? t('minUnder') : t('min', { n: Math.max(1, Math.round(s / 60)) }); }
export function clock(h: number): string {
  let m = Math.round((((h % 24) + 24) % 24) * 60) % 1440; const hh = Math.floor(m / 60); m %= 60; const mm = String(m).padStart(2, '0');
  return lang === 'zh' ? `${hh}:${mm}` : `${hh % 12 || 12}:${mm} ${hh < 12 ? 'am' : 'pm'}`;
}
export function date(iso: string): string {
  const d = new Date(/^\d{4}-\d\d-\d\d$/.test(iso) ? iso + 'T12:00:00' : iso); if (Number.isNaN(+d)) return iso;
  return d.toLocaleDateString(lang === 'zh' ? 'zh-CN' : 'en-US', { year: 'numeric', month: 'long', day: 'numeric' });
}
