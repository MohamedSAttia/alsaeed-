# -*- coding: utf-8 -*-
"""دمج بنك PBA الكامل (569 سؤالًا) في exam-pba.html
الاستخدام: python3 merge-pba-xlsx.py questions.xlsx ../public/exam-pba.html
يتطلب: pip install openpyxl"""
import sys, json, re, html
import openpyxl

def clean(s):
    if not s: return ''
    s = html.unescape(str(s)); s = s.replace('\u00a0',' ')
    s = re.sub(r'<br\s*/?>','\n',s,flags=re.I)
    s = re.sub(r'</?(p|div|span|strong|em|b|i|u|ul|ol|li)[^>]*>',' ',s,flags=re.I)
    return re.sub(r'[ \t]+',' ',s).strip()

PCH = ["Chapter 1,2,3 (Business Analysis Framework)","Chapter 4 : Needs Assessment",
"Chapter 5 : Stakeholder Engagement","Chapter 6 : Elicitation","Chapter 7 : Analysis",
"Chapter 8: Traceability & Monitoring","Chapter 9: Solution Evaluation"]
SD = {1:'D1',2:'D1',3:'D2',4:'D3',5:'D3',6:'D4',7:'D5'}
# فصول المحاكي (5): الإطار+الاحتياجات→1، أصحاب المصلحة→2، الاستنباط والتحليل→3، التتبع→4، التقييم→5
S5 = {1:1,2:1,3:2,4:3,5:3,6:4,7:5}

xlsx, target = sys.argv[1], sys.argv[2]
rows = list(openpyxl.load_workbook(xlsx, read_only=True).active.iter_rows(values_only=True))
bank=[]
for r in rows[1:]:
    if not r or not r[0]: continue
    title,_,_,_,chap,_,_,fb,answers,correct = [r[i] if i<len(r) else None for i in range(10)]
    chap=str(chap).strip()
    if chap not in PCH: continue
    ci = PCH.index(chap)+1
    opts=[clean(x) for x in str(answers).split('|') if clean(x)]
    corr=[clean(x) for x in str(correct).split('|') if clean(x)]
    idxs=[]
    for ct in corr:
        for i,o in enumerate(opts):
            if o==ct or o.startswith(ct[:60]) or ct.startswith(o[:60]): idxs.append(i); break
    if not idxs or len(opts)<2: continue
    t='mr' if len(set(idxs))>1 else 'mc'
    item={'s':S5[ci],'d':SD[ci],'t':t,'q':{'a':clean(title)},'o':[{'a':o} for o in opts],'x':clean(fb)}
    if t=='mc': item['c']=idxs[0]
    else: item['c']=sorted(set(idxs)); item['n']=len(item['c'])
    bank.append(item)
print('converted:', len(bank))

src=open(target,encoding='utf-8').read()
i=src.index('const QB_EMBEDDED='); j=src.index('[',i); d=0; k=j
while k<len(src):
    c=src[k]
    if c=='[': d+=1
    elif c==']':
        d-=1
        if not d: break
    k+=1
end=k+1
if src[end]==';': end+=1
src=src[:i]+'const QB_EMBEDDED='+json.dumps(bank,ensure_ascii=False,separators=(',',':'))+';'+src[end:]
# مخطط المحاكاة الكاملة 175 سؤالًا بحصص المجالات
src=src.replace('const BLUEPRINT=null;','const BLUEPRINT={"D1":31,"D2":39,"D3":61,"D4":26,"D5":18};',1)
open(target,'w',encoding='utf-8').write(src)
print('✔ merged into', target)
