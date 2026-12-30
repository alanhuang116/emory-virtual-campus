import type { Text } from './host.ts';

/**
 * Houses that have a name on the map and no page of their own, as they are called in Chinese. What is not listed follows a rule: the name as it stands on the wall, and in Chinese what kind of house it is,
 * the way students here mix both ("Tarbutton 楼"). Greek letters and bare numbers stay as they are.
 */
const CHINESE: Record<string, string> = {
  Anthropology: '人类学楼', 'Modern Languages': '现代语言楼', 'North Decatur Building': '北迪凯特楼', 'Visual Arts Building': '视觉艺术楼', 'South Parking Deck': '南停车楼', 'East Parking Deck': '东停车楼', "Emory Children's Center": 'Emory 儿童中心', 'Emory Presbyterian Church': '长老会教堂', 'Woodruff Residential Center': '伍德拉夫宿舍中心', 'McDonough Field Stage': '球场边的舞台',
  'Emory Conference Center Hotel': 'Emory 会议中心酒店', 'Woodruff Memorial Building': '伍德拉夫纪念楼', 'Whitehead Biomedical Research Building': 'Whitehead 生物医学研究楼', '1462 Clifton Road Building': '克利夫顿路 1462 号楼', 'The 1599 Building': '1599 号楼', 'Emory University Biochemistry Connector': '生物化学系连接楼', 'Quadrangle Energy Plant': '方庭能源站', Telecommunications: '电信楼',
  'The Emory Clinic': 'Emory 诊所', 'Emory Clinic Building A': 'Emory 诊所 A 楼', 'Clinic B': 'Emory 诊所 B 楼', 'Hospital Annex': '医院附楼', 'Emory University Center for Rehabilitation Medicine': '康复医学中心', 'CDC Arlen Specter Headquarters and Emergency Operations Center': '疾控中心（CDC）总部', 'Ronald McDonald House': '麦当劳叔叔之家',
  'Longstreet-Means Parking Deck': 'Longstreet-Means 停车楼', "Physician's Parking Deck": '医生停车楼', 'Peavine Parking Deck': '皮瓦恩停车楼', 'Peavine Facility': '皮瓦恩设施楼', 'Glenn Memorial Youth Activities Building': '格伦纪念教堂青年活动楼', 'Glenn Church School Building': '格伦纪念教堂主日学楼', 'Lullwater House': '勒尔沃特宅邸', 'Black Student Alliance House': '黑人学生联盟之家', 'Spanish House': '西班牙语之家', 'Campus Life Pavilion': '校园生活凉亭',
  'Campus Services Building A - Campus Services Administration': '校园服务部 A 楼（行政）', 'Campus Services Building B': '校园服务部 B 楼', 'Campus Services Building C': '校园服务部 C 楼', 'Campus Services Building D': '校园服务部 D 楼', 'Campus Services Building E': '校园服务部 E 楼', 'Campus Services Building F - North Shop': '校园服务部 F 楼（北车间）', 'Campus Services Building H - Steam Plant': '校园服务部 H 楼（蒸汽厂）', 'Campus Services Building I - Boiler 9': '校园服务部 I 楼（9 号锅炉）',
  'Emory University Hospital': '大学医院', 'Emory University Hospital Tower': '大学医院塔楼', 'Emory University School of Medicine': '医学院', 'Woodruff Health Sciences Administration Building': '伍德拉夫健康科学行政楼', 'Health Sciences Research Building I': '健康科学研究楼一号', 'Health Sciences Research Building II': '健康科学研究楼二号', 'Goizueta Business School Building': '商学院楼', 'Goizueta Foundation Building': 'Goizueta 基金会楼', 'Sorority Complex': '姐妹会楼群',
  'EHSO Warehouse': '环境健康与安全办公室仓库', 'Recycling Operations': '回收站', SunTrust: 'SunTrust 银行', 'Bank of America': '美国银行', 'DeKalb County Fire Rescue - Station 1': '迪卡尔布县消防局 1 号站', 'Kaminsky Park Field House': 'Kaminsky 公园场馆',
};
export const chinese = (n: string): string => CHINESE[n] ?? n.replace(/^Emory /, '').replace(/ (Hall|Building|House|Research Building|Complex)$/, ' 楼').replace(/ (Parking Deck)$/, ' 停车楼').replace(/ Center$/, ' 中心').replace(/ Church$/, ' 教堂').replace(/ Bridge$/, ' 桥').replace(/ Pavilion$/, ' 凉亭').replace(/ School$/, ' 学校');
export const called = (n: string | null | undefined): Text => ({ en: n ?? '', zh: n ? chinese(n) : '' });
