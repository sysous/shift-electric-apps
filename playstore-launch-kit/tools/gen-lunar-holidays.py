#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""v1.5.0 — 달력의 음력(초1·보름)과 공휴일 표를 생성해 shift-calendar/lunar-holidays.js 로 쓴다.

음력  : korean_lunar_calendar (KARI 한국천문연구원 기준) — 2019~2040
        달력 칸 오른쪽 위에 작은 글씨로 보여 줄 음력 날짜. 음력 1일과 15일(보름)만 담는다.
공휴일: android-overlay 의 Holidays.java 표(2025~2028)를 그대로 읽어 온다(위젯과 같은 표).
"""
import datetime
import os
import re
import sys

from korean_lunar_calendar import KoreanLunarCalendar

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
SHIFT = os.path.join(os.path.dirname(KIT), 'shift-calendar')
HOLIDAYS_JAVA = os.path.join(KIT, 'android-overlay', 'app', 'src', 'main', 'java',
                              'com', 'parkyunjae', 'shiftcalendar', 'Holidays.java')
OUT = os.path.join(SHIFT, 'lunar-holidays.js')

YEAR_FROM, YEAR_TO = 2019, 2040


def lunar_table():
    cal = KoreanLunarCalendar()
    table = {}
    d = datetime.date(YEAR_FROM, 1, 1)
    end = datetime.date(YEAR_TO, 12, 31)
    while d <= end:
        cal.setSolarDate(d.year, d.month, d.day)
        ld = cal.lunarDay
        if ld in (1, 15):
            ic = cal.isIntercalation() if callable(cal.isIntercalation) else cal.isIntercalation
            prefix = '윤' if ic else ''
            label = '%s%d.%d' % (prefix, cal.lunarMonth, ld)
            table.setdefault(d.year, {})[d.strftime('%m%d')] = label
        d += datetime.timedelta(days=1)
    return table


def holidays_table():
    with open(HOLIDAYS_JAVA, encoding='utf-8') as f:
        src = f.read()
    rows = re.findall(r'"(\d{4}-\d{2}-\d{2})\|([^"]+)"', src)
    return dict(rows)


def main():
    lunar = lunar_table()
    hols = holidays_table()
    out = []
    out.append('/* v1.5.0 자동 생성 — tools/gen-lunar-holidays.py 가 만든다(직접 고치지 말 것).')
    out.append('   · SHIFT_LUNAR : 음력 1일·15일 라벨.  키 = 그 해의 MMDD, 값 = "음력월.일" (예: 1209 → "11.1")')
    out.append('   · SHIFT_HOLIDAYS : 공휴일 이름(위젯 Holidays.java 와 같은 2025~2028 표)')
    out.append('   오프라인에서도 달력이 음력·공휴일을 그릴 수 있게 미리 계산해 둔 표입니다. */')
    out.append('window.SHIFT_LUNAR = {')
    years = sorted(lunar)
    for i, y in enumerate(years):
        items = ', '.join("'%s':'%s'" % (k, lunar[y][k]) for k in sorted(lunar[y]))
        out.append("  %d: {%s}%s" % (y, items, ',' if i < len(years) - 1 else ''))
    out.append('};')
    out.append('window.SHIFT_HOLIDAYS = {')
    keys = sorted(hols)
    for i, k in enumerate(keys):
        out.append("  '%s': '%s'%s" % (k, hols[k], ',' if i < len(keys) - 1 else ''))
    out.append('};')
    with open(OUT, 'w', encoding='utf-8') as f:
        f.write('\n'.join(out) + '\n')
    print('wrote', OUT, os.path.getsize(OUT), 'bytes ·', len(years), 'years ·',
          sum(len(v) for v in lunar.values()), 'lunar labels ·', len(hols), 'holidays')
    if YEAR_FROM <= 2026 <= YEAR_TO:
        print('  check 2026-12-09 =', lunar.get(2026, {}).get('1209'),
              '/ 2026-12-23 =', lunar.get(2026, {}).get('1223'))


if __name__ == '__main__':
    main()
