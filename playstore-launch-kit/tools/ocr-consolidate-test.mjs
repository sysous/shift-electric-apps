// 교대근무표 — 「사진으로 근무표 채우기」 v1.4.1 칸 다듬기(ocrConsolidate) 자기검사
//
//   준비: node 18+ , npm i jsdom   (playstore-launch-kit 폴더에서)
//   실행: node tools/ocr-consolidate-test.mjs
//
// 검사하는 것
//   1) 실제 근무표 사진(2026-12-17, 박윤재 줄 31칸)에서 v1.4.1 전처리가 만든
//      모양 서명·잉크색·칸별 OCR 결과를 그대로 넣었을 때,
//      못 읽은 칸(?·빈칸)과 '휴'로 잘못 읽힌 칸이 같은 모양 묶음으로 채워지는지
//   2) 연차(연)·휴무는 건드리지 않는지 (진짜 쉬는 날을 비로 바꾸면 안 된다)
//   3) 글자 오인식 표(OCR_CONFUSE)가 새로 늘어난 것도 그대로 판별하는지
//
// ※ 서명·OCR 결과는 미리 뽑아 둔 고정 자료(tools/ocr-fixture-2027-01-park.json)다.
//   사진 인식(ML Kit) 자체는 폰에서만 돈다.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { JSDOM } from 'jsdom';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const INDEX = path.resolve(HERE, '../../shift-calendar/index.html');
const FIXTURE = path.resolve(HERE, 'ocr-fixture-2027-01-park.json');

let fails = 0;
function ok(cond, msg, extra) {
  console.log((cond ? '  OK   ' : '  FAIL ') + msg + (cond || extra === undefined ? '' : ' → ' + JSON.stringify(extra)));
  if (!cond) fails++;
}

const html = fs.readFileSync(INDEX, 'utf8');
const dom = new JSDOM(html, { url: 'http://localhost/shift-calendar/', runScripts: 'dangerously', pretendToBeVisual: true });
const { window } = dom;
const pageErrors = [];
window.addEventListener('error', (e) => pageErrors.push(String(e.message)));
await new Promise((r) => window.addEventListener('load', r, { once: true }));

const H = window.__shiftOcr;
ok(!!H && typeof H.consolidate === 'function', '앱이 뜨고 테스트 창구(__shiftOcr.consolidate)가 열려 있다');
ok(pageErrors.length === 0, '첫 화면에서 JS 예외 0', pageErrors);

const fx = JSON.parse(fs.readFileSync(FIXTURE, 'utf8'));
const gt = fx.gt;
const asObj = (o) => {
  const out = {};
  for (const k of Object.keys(o)) out[k] = o[k];
  return out;
};

/* ---------- 1) 칸 다듬기 ---------- */
console.log('== 실제 사진(2027년 1월 · 박윤재 줄)으로 칸 다듬기');
const cells = asObj(fx.rawCells);
const inks = {};
for (const k of Object.keys(fx.inks)) inks[k] = { rb: fx.inks[k][0], gb: fx.inks[k][1] };
const raws = asObj(fx.rawText);

const before = Object.keys(cells).filter((k) => cells[k]).length;
const out = H.consolidate(cells, fx.sigs, inks, raws);
let hit = 0, hitBefore = 0;
const wrong = [];
for (let d = 1; d <= 31; d++) {
  if (cells[d] === gt[d - 1]) hit++;
  if (fx.rawCells[String(d)] === gt[d - 1]) hitBefore++;
  if (cells[d] !== gt[d - 1]) wrong.push([d, gt[d - 1], cells[d]]);
}
console.log(`  (참고) 다듬기 전 ${hitBefore}/31 → 다듬은 뒤 ${hit}/31, 읽힌 칸 ${before}`);
ok(hit >= 30, '31칸 중 30칸 이상 정답', wrong);

/* 주·야는 절대 틀리면 안 된다 (비/연 만 색·모양이 비슷해 마지막 한 칸이 남는다) */
const hard = wrong.filter(([d, want]) => want === '주' || want === '야');
ok(hard.length === 0, '주·야 근무는 모두 맞힌다', hard);

/* 진짜 연차(29일)는 비로 바뀌면 안 된다 — 모르면 빈칸으로 두는 것이 낫다 */
ok(out[29] !== '비', '연차(29일)를 비로 바꾸지 않는다 (모르면 빈칸)', out[29]);

/* 개수 요약이 그럴듯한지: 주13 · 야8 · 나머지(비·휴·빈칸) 10 */
const count = { 주: 0, 야: 0, 비: 0, 휴: 0, '': 0 };
for (let d = 1; d <= 31; d++) count[out[d] === undefined ? '' : out[d]]++;
ok(count['주'] === 13, '주간 13칸', count);
ok(count['야'] === 8, '야간 8칸', count);
ok(count['비'] + count['휴'] + count[''] === 10, '비·휴·빈칸 합 10칸', count);

/* ---------- 2) 아무것도 못 읽은 칸이 많아도 무너지지 않는지 ---------- */
console.log('== 절반을 못 읽은 경우');
const half = {};
for (let d = 1; d <= 31; d++) if (d % 2 === 0) half[d] = fx.rawCells[String(d)];
const out2 = H.consolidate(half, fx.sigs, inks, raws);
let filled = 0;
for (let d = 1; d <= 31; d++) if (out2[d]) filled++;
ok(filled >= 28, '빈칸이 절반이어도 28칸 이상 채운다 (' + filled + '칸)', filled);

/* ---------- 3) 글자 오인식 표 ---------- */
console.log('== 글자 오인식 표');
for (const [raw, want] of [
  ['주', '주'], ['야', '야'], ['비', '비'], ['휴', '휴'],
  ['뼈', '비'], ['때', '비'], ['빼', '비'], ['보', '비'], ['될', '비'],
  ['준', '주'], ['약', '야'], ['연', '휴'], ['연차', '휴'], ['비번', '비'],
  ['?', ''], ['2027', ''], ['', ''],
]) ok(H.classify(raw) === want, `'${raw}' → '${want}' (실제 '${H.classify(raw)}')`);

console.log('\n=== ' + (fails ? '실패 ' + fails + '건' : '전부 통과') + ' ===');
process.exit(fails ? 1 : 0);
