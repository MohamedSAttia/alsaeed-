# -*- coding: utf-8 -*-
import json, sys, re
sys.path.insert(0,'/tmp/gen'); import banks

TPL = open('/home/claude/final/public/exam.html', encoding='utf-8').read()

def balanced(src, start_marker, open_ch, close_ch):
    """يعيد (بداية, نهاية-شاملة-الفاصلة) للكتلة المتوازنة بعد marker"""
    i = src.index(start_marker)
    j = src.index(open_ch, i)
    depth = 0; k = j
    while k < len(src):
        c = src[k]
        if c == open_ch: depth += 1
        elif c == close_ch:
            depth -= 1
            if depth == 0: break
        k += 1
    # ضم الفاصلة المنقوطة إن وجدت
    end = k + 1
    if end < len(src) and src[end] == ';': end += 1
    return i, end

def replace_block(src, marker, open_ch, close_ch, new_stmt):
    a, b = balanced(src, marker, open_ch, close_ch)
    return src[:a] + new_stmt + src[b:]

def gen(course):
    src = TPL
    # 1) البنك
    bank_js = 'const QB_EMBEDDED=' + json.dumps(course['bank'], ensure_ascii=False, separators=(',',':')) + ';'
    src = replace_block(src, 'const QB_EMBEDDED=', '[', ']', bank_js)
    # 2) المجالات
    domn_js = 'const DOMN=' + course['domn'] + ';'
    src = replace_block(src, 'const DOMN=', '{', '}', domn_js)
    # 3) STATIC_SET (العناوين)
    set_js = ("const STATIC_SET={site_ar:'"+course['site_ar']+"',site_en:'"+course['site_en']+"',"
      "footer_ar:'إعداد وتصميم وبرمجة © د. محمد عطية — جميع الحقوق محفوظة | Al Saeed ETC',"
      "footer_en:'Prepared, designed & developed by Dr. Mohamed Attia — All rights reserved | Al Saeed ETC',"
      "phone:'+20 122 173 2898',whatsapp:'966544375447',site_url:'https://al-ltc.com'};")
    src = replace_block(src, 'const STATIC_SET=', '{', '}', set_js)
    # 4) STATIC_COURSE
    src = replace_block(src, 'const STATIC_COURSE=', '{', '}', course['course_js'])
    # 5) BLUEPRINT + عينة المحاكاة الكاملة
    bp = 'const BLUEPRINT=' + (json.dumps(course['blueprint']) if course['blueprint'] else 'null') + ';\n'
    old_idx = "let idx=[];QB.forEach((q,i)=>{if(ch===0||q.s===ch)idx.push(i);});if(!idx.length){toast(tr('loadErr'));return;}"
    new_idx = ("let idx=[];\n"
      "  if(ch===0&&typeof BLUEPRINT!=='undefined'&&BLUEPRINT){\n"
      "    for(const bd in BLUEPRINT){const pool=[];QB.forEach((q,i)=>{if(q.d===bd)pool.push(i);});shuffle(pool);idx=idx.concat(pool.slice(0,Math.min(BLUEPRINT[bd],pool.length)));}\n"
      "  } else { QB.forEach((q,i)=>{if(ch===0||q.s===ch)idx.push(i);}); }\n"
      "  if(!idx.length){toast(tr('loadErr'));return;}")
    assert old_idx in src, 'idx anchor missing'
    src = src.replace(old_idx, new_idx, 1)
    src = src.replace('function startExam(ch){', bp + 'function startExam(ch){', 1)
    # 6) عنوان الكامل + بطاقة الكامل تحترم BLUEPRINT
    old_tot = "const tot=Object.values(COUNTS).reduce((a,b)=>a+b,0);"
    new_tot = "const tot=(typeof BLUEPRINT!=='undefined'&&BLUEPRINT)?Object.values(BLUEPRINT).reduce((a,b)=>a+b,0):Object.values(COUNTS).reduce((a,b)=>a+b,0);"
    assert src.count(old_tot) == 2, 'tot count=' + str(src.count(old_tot))
    src = src.replace(old_tot, new_tot)
    # 7) جدول المجالات في التقرير عامّ
    assert src.count("['P','W','B']") == 2
    src = src.replace("['P','W','B']", 'Object.keys(DOMN)')
    # 8) وسم <title>
    src = re.sub(r'<title>[^<]*</title>', '<title>'+course['title']+'</title>', src, count=1)
    # 9) تخصيصات إضافية (GRCP: تقرير قدرات مختلف)
    for old, new in course.get('extra', []):
        assert old in src, 'extra anchor missing: ' + old[:60]
        src = src.replace(old, new)
    open('/home/claude/final/public/'+course['file'], 'w', encoding='utf-8').write(src)
    print('✔', course['file'], round(len(src)/1024), 'KB | bank:', len(course['bank']))

# ================= RMP =================
rmp_bank = json.load(open('/tmp/bank-rmp-engine.json'))
RMP = dict(file='exam-rmp.html', bank=rmp_bank,
 blueprint={'D1':25,'D2':27,'D3':26,'D4':15,'D5':22},
 title='محاكي اختبار PMI-RMP®‎ | منصة السعيد — Al Saeed RMP Simulator',
 site_ar='منصة السعيد لمحاكاة اختبار PMI-RMP®', site_en='Al-Saeed PMI-RMP® Exam Simulation Platform',
 domn=("{D1:{ar:'استراتيجية وتخطيط المخاطر',en:'Risk Strategy & Planning',c:'#2f6fb2'},"
  "D2:{ar:'تحديد المخاطر',en:'Risk Identification',c:'#1e8e4e'},"
  "D3:{ar:'تحليل المخاطر',en:'Risk Analysis',c:'#c9a13b'},"
  "D4:{ar:'الاستجابة للمخاطر',en:'Risk Response',c:'#b3261e'},"
  "D5:{ar:'المراقبة والإغلاق',en:'Monitor & Close Risks',c:'#6b4fa1'}}"),
 course_js=("const STATIC_COURSE={id:2,code:'rmp',name_ar:'محاكاة PMI-RMP® — إدارة مخاطر المشاريع',name_en:'PMI-RMP® Simulation — Project Risk Management',"
  "icon:'🛡️',color:'#1e8e4e',sec_per_q:78,passing_score:70,chapters:["
  "{s:1,ar:'إطار عمل إدارة المخاطر',en:'Risk Management Framework',sub_ar:'المفاهيم والمواقف وشهية المخاطر',sub_en:'Concepts, attitudes & risk appetite',icon:'📘'},"
  "{s:2,ar:'تخطيط إدارة المخاطر',en:'Plan Risk Management',sub_ar:'الخطة والأدوار والعتبات',sub_en:'Plan, roles & thresholds',icon:'🗺️'},"
  "{s:3,ar:'تحديد المخاطر',en:'Identify Risks',sub_ar:'الأدوات والسجل وصياغة المخاطر',sub_en:'Tools, register & risk statements',icon:'🔍'},"
  "{s:4,ar:'التحليل النوعي',en:'Qualitative Analysis',sub_ar:'الاحتمالية والأثر والأولويات',sub_en:'Probability, impact & priorities',icon:'🎯'},"
  "{s:5,ar:'التحليل الكمي',en:'Quantitative Analysis',sub_ar:'EMV ومونت كارلو والحساسية',sub_en:'EMV, Monte Carlo & sensitivity',icon:'📊'},"
  "{s:6,ar:'تخطيط الاستجابات',en:'Plan Risk Responses',sub_ar:'استراتيجيات التهديدات والفرص',sub_en:'Threat & opportunity strategies',icon:'🛠️'},"
  "{s:7,ar:'تنفيذ الاستجابات',en:'Implement Responses',sub_ar:'التنفيذ والمخاطر الثانوية',sub_en:'Execution & secondary risks',icon:'🚀'},"
  "{s:8,ar:'المراقبة والإغلاق',en:'Monitor & Close',sub_ar:'التدقيق وإعادة التقييم والإغلاق',sub_en:'Audits, reassessment & closure',icon:'🔒'}]};"))

# ================= PBA =================
PBA = dict(file='exam-pba.html', bank=banks.PBA, blueprint=None,
 title='محاكي اختبار PMI-PBA®‎ | منصة السعيد — Al Saeed PBA Simulator',
 site_ar='منصة السعيد لمحاكاة اختبار PMI-PBA®', site_en='Al-Saeed PMI-PBA® Exam Simulation Platform',
 domn=("{D1:{ar:'تقييم الاحتياجات',en:'Needs Assessment',c:'#2f6fb2'},"
  "D2:{ar:'التخطيط وأصحاب المصلحة',en:'Planning & Stakeholders',c:'#1e8e4e'},"
  "D3:{ar:'الاستنباط والتحليل',en:'Elicitation & Analysis',c:'#c9a13b'},"
  "D4:{ar:'التتبع والمراقبة',en:'Traceability & Monitoring',c:'#b3261e'},"
  "D5:{ar:'تقييم الحلول',en:'Solution Evaluation',c:'#6b4fa1'}}"),
 course_js=("const STATIC_COURSE={id:3,code:'pba',name_ar:'محاكاة PMI-PBA® — تحليل الأعمال',name_en:'PMI-PBA® Simulation — Business Analysis',"
  "icon:'📊',color:'#6b4fa1',sec_per_q:72,passing_score:70,chapters:["
  "{s:1,ar:'تقييم الاحتياجات',en:'Needs Assessment',sub_ar:'المشكلة وحالة العمل وتحليل الفجوات',sub_en:'Problem, business case & gap analysis',icon:'🧭'},"
  "{s:2,ar:'التخطيط وأصحاب المصلحة',en:'Planning & Stakeholders',sub_ar:'خطة التحليل والإشراك وضبط التغيير',sub_en:'BA plan, engagement & change control',icon:'🗺️'},"
  "{s:3,ar:'الاستنباط والتحليل',en:'Elicitation & Analysis',sub_ar:'الورش والنماذج وأنواع المتطلبات',sub_en:'Workshops, models & requirement types',icon:'🔬'},"
  "{s:4,ar:'التتبع والمراقبة',en:'Traceability & Monitoring',sub_ar:'مصفوفة RTM وتغييرات خط الأساس',sub_en:'RTM & baseline changes',icon:'🔗'},"
  "{s:5,ar:'تقييم الحلول',en:'Solution Evaluation',sub_ar:'معايير القبول وقياس القيمة',sub_en:'Acceptance criteria & value measurement',icon:'✅'}]};"))

# ================= GRCP — تقرير قدرات مختلف =================
GRCP_EXTRA = [
 # فئات مختلفة: مستويات قدرة OCEG
 ("const BANDS=ar?['يحتاج إلى تحسين','أقل من المستهدف','ضمن المستهدف','أعلى من المستهدف']:['Needs Improvement','Below Target','Target','Above Target'];",
  "const BANDS=ar?['أساسي Basic','نامٍ Developing','مُدار Managed','متقدم Advanced']:['Basic','Developing','Managed','Advanced'];"),
 ("+'<div class=\"pmih\">'+(ar?'أداؤك العام في الاختبار: ':'Your Overall Score Performance: ')",
  "+'<div class=\"pmih\">'+(ar?'مستوى قدرتك في منظومة GRC: ':'Your GRC Capability Level: ')"),
 ("(ar?'ماذا يعني هذا المخطط؟':'What does this diagram mean?')",
  "(ar?'ماذا يعني مقياس القدرة؟':'What does the capability scale mean?')"),
 ("(ar?'يستخدم المخطط أربع فئات لتقييم الأداء تُظهر مستواك العام في الاختبار؛ كل فئة تعكس عدد الأسئلة التي أجبت عنها إجابة صحيحة.':'The diagram uses four Performance Rating Categories to show your overall performance; each rating reflects how many questions you answered correctly.')",
  "(ar?'يعتمد هذا التقرير مقياس نضج رباعي المستويات مستوحى من نماذج قدرات OCEG: يعكس موقعك مدى تمكنك من مكونات منظومة الحوكمة والمخاطر والامتثال LAPR.':'This report uses a four-level maturity scale inspired by OCEG capability models: your position reflects your command of the LAPR components of the GRC system.')"),
 ("(ar?'فئات تقييم الأداء':'Performance Rating Categories')",
  "(ar?'مستويات القدرة Capability Levels':'Capability Levels')"),
 ("(ar?'أداؤك يتجاوز الحد الأدنى لمتطلبات هذا الاختبار.':'Your performance exceeds the minimum requirements for this exam.')",
  "(ar?'إتقان راسخ: تحلل وتصمم وتدافع عن قرارات GRC بثقة عبر المكونات الأربعة.':'Solid mastery: you analyze, design and defend GRC decisions confidently across all four components.')"),
 ("(ar?'أداؤك يلبي الحد الأدنى لمتطلبات هذا الاختبار.':'Your performance meets the minimum requirements for this exam.')",
  "(ar?'ممارسة منضبطة: تطبق منهج LAPR بصورة صحيحة مع فجوات محدودة.':'Disciplined practice: you apply LAPR correctly with limited gaps.')"),
 ("(ar?'أداؤك أقل قليلًا من المستهدف ولا يلبي الحد الأدنى — يُنصح بمزيد من الاستعداد قبل إعادة الاختبار.':'Your performance is slightly below target and fails to meet the minimum — additional preparation is recommended before reexamination.')",
  "(ar?'فهم متنامٍ: المفاهيم موجودة لكن الربط بين المكونات يحتاج ترسيخًا — راجع المكونات الأدنى أدناه.':'Growing understanding: concepts are present but linking the components needs consolidation — review the weakest components below.')"),
 ("(ar?'أداؤك أدنى بكثير من المستهدف — يُنصح بشدة بمزيد من الاستعداد قبل إعادة الاختبار.':'Your performance is far below target — additional preparation is strongly recommended before reexamination.')",
  "(ar?'مرحلة تأسيسية: ابدأ بإطار LAPR ومفهوم الأداء المبدئي قبل التقدم للتفاصيل.':'Foundational stage: start with the LAPR framework and Principled Performance before advancing.')"),
 ("(ar?'أداؤك حسب المجالات:':'Your Performance by Domain:')",
  "(ar?'قدرتك حسب مكونات LAPR:':'Your Capability by LAPR Component:')"),
]
GRCP = dict(file='exam-grcp.html', bank=banks.GRCP, blueprint=None,
 title='محاكي اختبار GRCP™‎ | منصة السعيد — Al Saeed GRCP Simulator',
 site_ar='منصة السعيد لمحاكاة اختبار GRCP™ — الحوكمة والمخاطر والامتثال', site_en='Al-Saeed GRCP™ Exam Simulation Platform',
 domn=("{L:{ar:'التعلم LEARN',en:'LEARN',c:'#2f6fb2'},"
  "A:{ar:'المواءمة ALIGN',en:'ALIGN',c:'#c9a13b'},"
  "P:{ar:'الأداء PERFORM',en:'PERFORM',c:'#1e8e4e'},"
  "R:{ar:'المراجعة REVIEW',en:'REVIEW',c:'#6b4fa1'}}"),
 course_js=("const STATIC_COURSE={id:4,code:'grcp',name_ar:'محاكاة GRCP™ — الحوكمة والمخاطر والامتثال',name_en:'GRCP™ Simulation — Governance, Risk & Compliance',"
  "icon:'⚖️',color:'#c9a13b',sec_per_q:90,passing_score:70,chapters:["
  "{s:1,ar:'التعلم LEARN',en:'LEARN',sub_ar:'السياق والثقافة وأصحاب المصلحة',sub_en:'Context, culture & stakeholders',icon:'🧭'},"
  "{s:2,ar:'المواءمة ALIGN',en:'ALIGN',sub_ar:'الأهداف وشهية المخاطر والقرار',sub_en:'Objectives, risk appetite & decisions',icon:'🎯'},"
  "{s:3,ar:'الأداء PERFORM',en:'PERFORM',sub_ar:'الضوابط والسياسات والبلاغات',sub_en:'Controls, policies & notifications',icon:'⚙️'},"
  "{s:4,ar:'المراجعة REVIEW',en:'REVIEW',sub_ar:'المراقبة والضمان والتحسين',sub_en:'Monitoring, assurance & improvement',icon:'🔄'}]};"),
 extra=GRCP_EXTRA)

for c in (RMP, PBA, GRCP): gen(c)
