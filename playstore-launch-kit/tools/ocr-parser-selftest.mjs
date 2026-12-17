// 교대근무표 — 「📷 사진으로 근무표 채우기」 파서 자기검사 (개발용)
//
//   준비: node 18+ ,  npm i jsdom   (이 폴더에서)
//   실행: node tools/ocr-parser-selftest.mjs
//
// 검사하는 것
//   1) 표의 한 칸 글자(주·야·비·연/휴) 판별 — 흔한 오인식 보정 포함
//   2) 실제 근무표 사진과 같은 모양(날짜 1~31 한 줄, 이름 왼쪽 한 열, 기울어짐,
//      숫자 잡음, 일부 글자 못 읽음)에서 표 구조를 찾고 내 줄 좌표를 만드는지
//   3) 180° 누운 사진·표가 아닌 사진은 스스로 포기하는지(앱이 다른 각도로 재시도)
//
// ※ jsdom 만 쓰는 순수 계산 검사다. 사진 인식(ML Kit) 자체는 폰에서만 돈다.
import fs from 'fs';
import path from 'path';
import { fileURLToPath } from 'url';
import { JSDOM } from 'jsdom';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const INDEX = path.resolve(HERE, '../../shift-calendar/index.html');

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
ok(!!H, '앱이 예외 없이 뜨고 테스트 창구(__shiftOcr)가 열려 있다');
ok(pageErrors.length === 0, '첫 화면에서 JS 예외 0', pageErrors);

/* ---------- 1) 글자 판별 ---------- */
console.log('== 글자 판별');
for (const [raw, want] of [
  ['주', '주'], ['야', '야'], ['비', '비'], ['휴', '휴'],
  ['아', '야'], ['미', '비'], ['연', '휴'], ['유', '휴'], ['수', '주'], ['바', '비'],
  ['주간', '주'], ['야간', '야'], ['연차', '휴'], ['비번', '비'],
  ['', ''], ['2027', ''], ['?', ''], ['ㅇ', ''],
]) ok(H.classify(raw) === want, `'${raw}' → '${want}' (실제 '${H.classify(raw)}')`);

/* ---------- 2) 실제 사진과 같은 모양 ---------- */
const NAMES = ['정강우', '대리지명', '이동욱', '김대원', '박찬진', '김상민', '김대민', '최원빈', '지봉근',
  '박현준', '이대원', '성동준', '박윤재', '조민성', '정재빈', '김근현', '강빛찬'];
const CODES = ['주', '야', '비', '연'];

function buildTable(opts = {}) {
  const W = opts.W || 1780, HH = opts.H || 1300;
  const x1 = opts.x1 || 330, x31 = opts.x31 || 1660;
  const colW = (x31 - x1) / 30;
  const headerY = opts.headerY || 200;
  const rowTop = opts.rowTop || 260;
  const rowH = opts.rowH || 42;
  const slope = opts.slope || 0;
  const jitter = opts.jitter || 0;
  const missingDays = opts.missingDays || [];
  const missingNames = opts.missingNames || [];
  const flip = !!opts.flip;
  const tokens = [];

  const J = () => (Math.random() * 2 - 1) * jitter;
  const push = (t, cx, cy, w, h) => tokens.push({
    t, l: +(cx - w / 2 + J()).toFixed(1), tp: +(cy - h / 2 + J()).toFixed(1),
    r: +(cx + w / 2 + J()).toFixed(1), b: +(cy + h / 2 + J()).toFixed(1),
  });
  const xOf = (d) => (flip ? x31 - (d - 1) * colW : x1 + (d - 1) * colW);
  const yOf = (x) => headerY + slope * (x - (x1 + x31) / 2);

  let tx = 300;
  for (const piece of ['2027', '년', '1', '월', '통상근무자', '당직', '근무표', '(주말', '주중,', '야간', '4인당직)', '(20일근무)']) {
    push(piece, tx + piece.length * 11, 100, piece.length * 20, 30);
    tx += piece.length * 24 + 12;
  }
  const WD = ['금', '토', '일', '월', '화', '수', '목'];
  for (let d = 1; d <= 31; d++) push(WD[(d + 1) % 7], xOf(d), yOf(xOf(d)) - 26, 16, 18);
  for (let d = 1; d <= 31; d++) {
    if (missingDays.includes(d)) continue;
    push(String(d), xOf(d), yOf(xOf(d)), String(d).length * 11, 20);
  }
  NAMES.forEach((nm, i) => {
    const yAt = (x) => rowTop + i * rowH + slope * (x - 232);
    if (!missingNames.includes(nm)) push(nm, 232, yAt(232), nm.length * 20, 24);
    push(i === 6 ? '0' : '21', 292, yAt(292), 22, 20);
    for (let d = 1; d <= 31; d++) push(CODES[(i + d) % 4], xOf(d), yAt(xOf(d)), 18, 20);
  });
  const bottomY = rowTop + NAMES.length * rowH + 12;
  for (let d = 1; d <= 31; d++) push(String([5, 5, 5, 7, 7, 7, 7, 4][d % 8]), xOf(d), bottomY + slope * (xOf(d) - 232), 14, 18);
  for (let d = 1; d <= 31; d++) push('4', xOf(d), bottomY + rowH + slope * (xOf(d) - 232), 14, 18);
  ['16', '4', '20', '0', '11'].forEach((s2, i) => push(s2, 1730, 210 + i * 26, 22, 20));
  return { tokens, W, H: HH, xOf, colW, rowTop, rowH, slope, names: NAMES };
}

console.log('== 표 찾기 (기울기 · 숫자 잡음 · 일부 못 읽음)');
{
  const t = buildTable({ jitter: 1.5, slope: 0.02, missingDays: [12, 23, 30], missingNames: ['김대민'] });
  const g = H.geometry(t.tokens, t.W, t.H);
  ok(!!g, '표 구조를 찾았다');
  if (g) {
    ok(g.title && g.title.y === 2027 && g.title.m === 1, '제목에서 2027년 1월을 읽었다', g.title);
    ok(g.dayCount >= 25, '날짜 열 ' + g.dayCount + '개 (28개 기대)');
    ok(Math.abs(g.colW - t.colW) < 1.5, '열 간격 ' + g.colW.toFixed(2) + ' (실제 ' + t.colW.toFixed(2) + ')');
    ok(g.names.length === 16, '이름 16개(한 줄 못 읽음) — 실제 ' + g.names.length);
    ok(g.names.some((n) => n.text === '박윤재'), '이름 목록에 박윤재가 있다');

    const rects = H.rects(t.tokens, t.W, t.H, '박윤재');
    ok(rects && rects.length === 31, '박윤재 줄 31칸 좌표', rects && rects.length);
    if (rects) {
      const rowIdx = t.names.indexOf('박윤재');
      const wantYAt = (x) => t.rowTop + rowIdx * t.rowH + t.slope * (x - 232);
      let worstX = 0, worstY = 0, inside = true;
      for (let d = 1; d <= 31; d++) {
        const r = rects[d - 1];
        const cx = r.x + r.w / 2, cy = r.y + r.h / 2;
        worstX = Math.max(worstX, Math.abs(cx - t.xOf(d)));
        worstY = Math.max(worstY, Math.abs(cy - wantYAt(cx)));
        if (r.x < 0 || r.y < 0 || r.x + r.w > t.W || r.y + r.h > t.H) inside = false;
      }
      ok(worstX < 6, '칸 중심 x 오차 최대 ' + worstX.toFixed(2) + 'px');
      ok(worstY < 6, '칸 중심 y 오차 최대 ' + worstY.toFixed(2) + 'px');
      ok(inside, '칸 좌표가 모두 사진 안');
    }
    ok(!!H.rects(t.tokens, t.W, t.H, '박윤제'), '한 글자 틀린 이름(박윤제)도 같은 줄로 찾는다');
  }
}

console.log('== 이름이 한 글자씩 쪼개져 읽힌 경우');
{
  const t = buildTable({});
  const split = t.tokens.map((tk) => tk).filter((tk) => !/^[가-힣]{2,4}$/.test(tk.t));
  for (const nm of t.names) {
    const row = t.rowTop + t.names.indexOf(nm) * t.rowH;
    [...nm].forEach((ch, k) => split.push({
      t: ch, l: 232 - nm.length * 10 + k * 20, tp: row - 12, r: 232 - nm.length * 10 + k * 20 + 18, b: row + 12,
    }));
  }
  const g = H.geometry(split, t.W, t.H);
  ok(g && g.names.some((n) => n.text === '박윤재'), '한 글자씩 읽혀도 이름을 이어 붙여 찾는다', g && g.names.slice(0, 3));
}

console.log('== 표가 아닌 사진 / 거꾸로 누운 사진');
ok(H.geometry([{ t: '안녕하세요', l: 100, tp: 100, r: 300, b: 140 }], 1200, 900) === null, '글자가 거의 없으면 null');
{
  const t = buildTable({ flip: true });
  const g = H.geometry(t.tokens, t.W, t.H);
  ok(!g, '숫자가 오른쪽→왼쪽인 표는 표로 보지 않는다(다른 각도로 재시도)');
}

console.log('\n=== ' + (fails ? '실패 ' + fails + '건' : '전부 통과') + ' ===');
process.exit(fails ? 1 : 0);
