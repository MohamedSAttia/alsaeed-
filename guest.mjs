/* اختبار دخاني لوضع الزائر (بدون قاعدة بيانات) — public/js/guest-mode.js + حارس api/app.js
   التشغيل: node test/guest.mjs  (لا يحتاج Postgres ولا DATABASE_URL) */
import { readFileSync } from 'node:fs';
import { join, dirname } from 'node:path';
import { fileURLToPath } from 'node:url';

const __dir = dirname(fileURLToPath(import.meta.url));
const ROOT = join(__dir, '..');

let PASS = 0, FAIL = 0;
function assert(cond, label) {
  if (cond) { PASS++; console.log('  ✔', label); }
  else { FAIL++; console.log('  ✘ FAILED:', label); }
}

/* ---------- بيئة متصفح مصغّرة ---------- */
const store = new Map();
const localStorage = {
  getItem: k => (store.has(k) ? store.get(k) : null),
  setItem: (k, v) => store.set(k, String(v)),
  removeItem: k => store.delete(k)
};
const location = { origin: 'https://guest.test' };
const questionsRaw = readFileSync(join(ROOT, 'public', 'data', 'questions.json'), 'utf8');
/* fetch «الحقيقي» داخل الاختبار: يخدم الملفات الثابتة من القرص */
const diskFetch = async (input) => {
  const u = new URL(typeof input === 'string' ? input : input.url, location.origin);
  if (u.pathname === '/data/questions.json') {
    return new Response(questionsRaw, { status: 200, headers: { 'Content-Type': 'application/json' } });
  }
  return new Response('passthrough:' + u.pathname, { status: 200 });
};
const window = { fetch: diskFetch, localStorage };

/* تنفيذ سكربت وضع الزائر داخل البيئة المصغّرة */
const src = readFileSync(join(ROOT, 'public', 'js', 'guest-mode.js'), 'utf8');
new Function('window', 'location', 'localStorage', 'Response', 'URL', 'Promise', src)
  (window, location, localStorage, Response, URL, Promise);

async function api(action, body) {
  const r = await window.fetch('/api/app?action=' + action,
    body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : {});
  return r.json();
}

console.log('— وضع الزائر: الواجهة —');

/* boot */
const b = await api('boot');
assert(b.ok === true, 'boot يعمل بدون قاعدة بيانات');
assert(b.guest_mode === true, 'boot يعلن guest_mode');
assert(Array.isArray(b.courses) && b.courses.length === 8, 'كتالوج 8 دورات كامل');
assert(b.courses[0].code === 'pmp' && b.courses[0].active === 1, 'دورة PMP متاحة');
assert(b.courses.filter(c => !c.active).length === 7, 'بقية الدورات «قريبًا»');
assert(b.me && b.me.status === 'active', 'الزائر يُعامل كمستخدم نشط (دخول مباشر)');
assert(b.canExam === true, 'الزائر يستطيع بدء الاختبار');
const totalCounts = Object.values(b.counts || {}).reduce((a, c) => a + c, 0);
assert(totalCounts === 198, 'عدّاد الأقسام = 198 سؤالًا');
assert(b.courses[0].qcount === 198, 'qcount لدورة PMP = 198');

/* questions */
const qs = await api('questions&course=pmp');
assert(qs.ok === true && qs.questions.length === 198, 'تحميل بنك أسئلة PMP كاملًا (198)');
assert(qs.questions[0].id === 1 && qs.questions[197].id === 198, 'ترقيم معرّفات الأسئلة');
assert(qs.course && qs.course.chapters.length === 4, 'فصول PMP الأربعة');
assert(qs.course.sec_per_q === 78 && qs.course.passing_score === 70, 'توقيت ودرجة الاجتياز');
const soon = await api('questions&course=rmp');
assert(soon.ok === false && soon.err === 'soon', 'الدورات غير المتاحة تُرفض بـ soon');

/* حفظ النتيجة واسترجاعها من LocalStorage */
const sv = await api('save_result', { name: 'متدرب تجريبي', ch: 0, mode: 'e', score: 150, total: 198, pct: 76, detail: { P: 80 }, course_id: 1 });
assert(sv.ok === true, 'save_result يحفظ في LocalStorage');
assert(JSON.parse(store.get('saeed_guest_results')).length === 1, 'النتيجة مخزّنة فعليًا في LocalStorage');
const mr = await api('my_results');
assert(mr.ok && mr.results.length === 1 && mr.results[0].pct === 76, 'my_results يعيد النتيجة المحفوظة');
assert(mr.results[0].course_code === 'pmp' && mr.results[0].passing_score === 70, 'ربط النتيجة ببيانات الدورة');

/* الملف الشخصي */
const up = await api('update_profile', { name: 'د. متدرب', phone: '05xxxxxxxx' });
assert(up.ok === true, 'update_profile يحفظ محليًا');
const me = await api('me');
assert(me.me.name === 'د. متدرب', 'me يعكس الاسم المحفوظ');
const badName = await api('update_profile', { name: 'ab' });
assert(badName.ok === false && badName.err === 'name', 'التحقق من طول الاسم');

/* Login/Register/Admin — معطَّلة وليست محذوفة */
for (const a of ['login', 'register', 'change_password', 'enroll', 'submit_payment', 'users', 'stats', 'save_question', 'payments_list', 'save_settings']) {
  const r = await api(a, { email: 'x@y.z', pass: '12345678' });
  assert(r.ok === false && String(r.err).includes('guest_mode'), 'إجراء «' + a + '» معطَّل في وضع الزائر');
}
const lo = await api('logout');
assert(lo.ok === true, 'logout يستجيب بلا أخطاء');
const mp = await api('my_payments');
assert(mp.ok === true && mp.payments.length === 0, 'my_payments يعيد قائمة فارغة');

/* المرور الشفاف لأي طلب خارج /api/app */
const pass1 = await (await window.fetch('/data/questions.json')).json();
assert(Array.isArray(pass1) && pass1.length === 198, 'الطلبات الثابتة تمرّ للـ fetch الأصلي');
const pass2 = await (await window.fetch('https://alsaeed-etc.com/x.png')).text();
assert(pass2 === 'passthrough:/x.png', 'الطلبات الخارجية تمرّ كما هي');

/* ---------- حارس api/app.js بدون DATABASE_URL ---------- */
console.log('— وضع الزائر: حارس الخادم —');
delete process.env.DATABASE_URL;
delete process.env.POSTGRES_URL;
delete process.env.POSTGRES_PRISMA_URL;
const { default: handler } = await import('../api/app.js');
let status = 0, data = null;
await handler(
  { method: 'GET', query: { action: 'boot' }, headers: {} },
  { setHeader() {}, set statusCode(c) { status = c; }, get statusCode() { return status; }, end(s) { data = JSON.parse(s); } }
);
assert(status === 200, 'الخادم يعيد 200 (لا 500) بدون DATABASE_URL');
assert(data && data.err === 'guest_mode' && data.guest_mode === true, 'الخادم يعلن وضع الزائر بوضوح');

/* التأكد من حقن السكربت في الصفحات الخمس قبل سكربت الصفحة */
console.log('— حقن السكربت في الصفحات —');
for (const f of ['index.html', 'auth.html', 'dashboard.html', 'exam.html', 'admin.html']) {
  const html = readFileSync(join(ROOT, 'public', f), 'utf8');
  const iShim = html.indexOf('/js/guest-mode.js');
  const iMain = html.indexOf('<script>');
  assert(iShim > -1 && iShim < iMain, f + ' تحمّل guest-mode.js قبل سكربت الصفحة');
}

console.log('\nالنتيجة: ✔ ' + PASS + '  ✘ ' + FAIL);
process.exit(FAIL ? 1 : 0);
