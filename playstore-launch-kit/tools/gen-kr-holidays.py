#!/usr/bin/env python3
"""대한민국 공휴일 표(2025~2028) → Holidays.java 생성기.

왜 표를 미리 만들어 두나
  위젯은 오프라인에서 그려진다. 설날·추석·부처님오신날은 음력이라 계산식이 필요하고,
  대체공휴일은 「관공서의 공휴일에 관한 규정」의 세 갈래 규칙을 따라야 한다.
  위젯(RemoteViews)이 매번 계산하면 느리고 틀리기 쉬우니, 여기서 한 번 계산해
  자바 상수 표로 박아 넣는다 → 폰에서는 날짜 문자열 조회 한 번이면 끝난다.

계산 근거
  · 양력 고정: 신정(1/1), 삼일절(3/1), 노동절(5/1, 2026년부터), 어린이날(5/5),
    현충일(6/6), 제헌절(7/17, 2026년부터), 광복절(8/15), 개천절(10/3),
    한글날(10/9), 기독탄신일(12/25)
  · 음력: 설날 연휴(음력 12월 말일·1/1·1/2), 부처님오신날(음력 4/8),
    추석 연휴(음력 8/14·15·16) — korean_lunar_calendar 로 양력 환산
  · 대체공휴일: 그 공휴일 다음의 첫 번째 비공휴일
      - 설날·추석 연휴: 일요일 또는 다른 공휴일과 겹칠 때 (토요일은 대체 없음)
      - 어린이날: 토·일요일 또는 다른 공휴일과 겹칠 때
      - 삼일절·제헌절·광복절·개천절·한글날·성탄절·부처님오신날·노동절: 토·일요일과 겹칠 때
      - 신정·현충일: 대체 없음
  · 규칙으로 정할 수 없는 날(선거일·임시공휴일)은 발표된 것만 EXTRA 에 적는다.

  python3 tools/gen-kr-holidays.py            # 생성
  python3 tools/gen-kr-holidays.py --check    # 현재 파일과 같은지 확인
"""
import datetime as dt
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
OUT = os.path.join(KIT, "android-overlay", "app", "src", "main", "java",
                   "com", "parkyunjae", "shiftcalendar", "Holidays.java")

FIRST_YEAR = 2025
LAST_YEAR = 2028

# datetime.date.weekday(): 월=0 … 일=6
MON, TUE, WED, THU, FRI, SAT, SUN = range(7)

# 규칙으로 정할 수 없는 날 — 발표된 것만 (선거일·임시공휴일)
EXTRA = {
    "2025-01-27": "임시공휴일",   # 설 연휴 임시공휴일(2025-01-27 국무회의 의결)
    "2026-06-03": "지방선거",     # 제9회 전국동시지방선거
}

# 대체공휴일 규칙 종류
NO_SUB = "no"          # 대체 없음 (신정·현충일)
WEEKEND = "weekend"    # 토·일요일과 겹칠 때
WEEKEND_OR_DUP = "weekend_or_dup"   # 토·일 + 다른 공휴일과 겹칠 때 (어린이날)
LUNAR3 = "lunar3"      # 설날·추석 연휴: 일요일 또는 다른 공휴일과 겹칠 때


def weekday_ok_sub(rule, d):
    wd = d.weekday()
    if rule == WEEKEND and wd in (SAT, SUN):
        return True
    if rule == WEEKEND_OR_DUP and wd in (SAT, SUN):
        return True
    if rule == LUNAR3 and wd == SUN:
        return True
    return False


def lunar_solar(y, m, d):
    from korean_lunar_calendar import KoreanLunarCalendar
    k = KoreanLunarCalendar()
    k.setLunarDate(y, m, d, False)
    s = k.SolarIsoFormat()
    return dt.date(*map(int, s.split("-")))


def build():
    """{date: name} — 대체공휴일까지 포함한 최종 표."""
    base = []   # (date, name, rule, block_end)  block_end = 연휴 마지막 날
    for y in range(FIRST_YEAR, LAST_YEAR + 1):
        base.append((dt.date(y, 1, 1), "1월1일", NO_SUB, None))
        base.append((dt.date(y, 3, 1), "삼일절", WEEKEND, None))
        if y >= 2026:
            base.append((dt.date(y, 5, 1), "노동절", WEEKEND, None))
        base.append((dt.date(y, 5, 5), "어린이날", WEEKEND_OR_DUP, None))
        base.append((dt.date(y, 6, 6), "현충일", NO_SUB, None))
        if y >= 2026:
            base.append((dt.date(y, 7, 17), "제헌절", WEEKEND, None))
        base.append((dt.date(y, 8, 15), "광복절", WEEKEND, None))
        base.append((dt.date(y, 10, 3), "개천절", WEEKEND, None))
        base.append((dt.date(y, 10, 9), "한글날", WEEKEND, None))
        base.append((dt.date(y, 12, 25), "성탄절", WEEKEND, None))

        # 음력
        baddha = lunar_solar(y, 4, 8)
        base.append((baddha, "부처님날", WEEKEND, None))
        seol = lunar_solar(y, 1, 1)
        chuseok = lunar_solar(y, 8, 15)
        for i, nm in ((-1, "설연휴"), (0, "설날"), (1, "설연휴")):
            base.append((seol + dt.timedelta(days=i), nm, LUNAR3, seol + dt.timedelta(days=1)))
        for i, nm in ((-1, "추석연휴"), (0, "추석"), (1, "추석연휴")):
            base.append((chuseok + dt.timedelta(days=i), nm, LUNAR3,
                         chuseok + dt.timedelta(days=1)))

    for key, nm in EXTRA.items():
        y, m, d = map(int, key.split("-"))
        base.append((dt.date(y, m, d), nm, NO_SUB, None))

    base.sort(key=lambda x: (x[0], x[2] == LUNAR3))   # 같은 날이면 연휴를 뒤에

    out = {}
    for d, nm, rule, block_end in base:
        out.setdefault(d, nm)

    # 대체공휴일 — 날짜 순서대로 하나씩 (앞서 붙은 대체공휴일도 '이미 공휴일'로 본다)
    done = set()   # 연휴 한 묶음에는 대체공휴일이 하나만 붙는다
    for d, nm, rule, block_end in base:
        if rule == NO_SUB:
            continue
        block = block_end if block_end else d
        if block in done:
            continue
        need = weekday_ok_sub(rule, d)
        if not need and rule in (WEEKEND_OR_DUP, LUNAR3):
            # 다른 공휴일과 겹치는지 — 같은 날짜에 이미 다른 공휴일이 있는가
            same = [x for x in base if x[0] == d]
            if len(same) > 1:
                need = True
        if not need:
            continue
        cur = block + dt.timedelta(days=1)
        while cur in out or cur.weekday() == SUN:
            cur += dt.timedelta(days=1)
        out.setdefault(cur, "대체휴일")
        done.add(block)
    return out


def java(table):
    items = []
    for d in sorted(table):
        items.append('            "%s|%s",' % (d.isoformat(), table[d]))
    body = "\n".join(items)
    return '''package com.parkyunjae.shiftcalendar;

import java.util.Calendar;
import java.util.HashMap;
import java.util.Map;

/**
 * 대한민국 공휴일 표 (%d~%d) — tools/gen-kr-holidays.py 가 생성한다(직접 고치지 말 것).
 *
 * 위젯은 오프라인에서 그려지므로 음력(설날·추석·부처님오신날)과 대체공휴일을
 * 미리 계산해 표로 박아 둔다. 폰에서는 날짜 문자열(YYYY-MM-DD) 조회 한 번이면 끝난다.
 *
 * 표에 없는 해(예: 2029년)는 공휴일 이름을 표시하지 않는다(달력 자체는 정상).
 * 선거일·임시공휴일처럼 규칙으로 정할 수 없는 날은 발표된 것만 들어 있다.
 */
final class Holidays {

    static final int FIRST_YEAR = %d;
    static final int LAST_YEAR = %d;

    private Holidays() {
    }

    /** "YYYY-MM-DD|이름" — 이름은 달력 칸에 들어가도록 짧게 적었다. */
    private static final String[] TABLE = {
%s
    };

    private static Map<String, String> map;

    private static Map<String, String> map() {
        Map<String, String> m = map;
        if (m != null) return m;
        m = new HashMap<String, String>();
        for (int i = 0; i < TABLE.length; i++) {
            String row = TABLE[i];
            int bar = row.indexOf('|');
            if (bar > 0) m.put(row.substring(0, bar), row.substring(bar + 1));
        }
        map = m;
        return m;
    }

    /** 그 날의 공휴일 이름. 공휴일이 아니면 null. */
    static String nameOf(Calendar when) {
        if (when == null) return null;
        int year = when.get(Calendar.YEAR);
        if (year < FIRST_YEAR || year > LAST_YEAR) return null;
        try {
            return map().get(ShiftPlan.keyOf(when));
        } catch (Throwable t) {
            return null;
        }
    }

    static boolean isHoliday(Calendar when) {
        return nameOf(when) != null;
    }

    /** 표에 있는 해인가 — 없으면 공휴일 표시를 끈다. */
    static boolean hasYear(int year) {
        return year >= FIRST_YEAR && year <= LAST_YEAR;
    }
}
''' % (FIRST_YEAR, LAST_YEAR, FIRST_YEAR, LAST_YEAR, body)


def main():
    table = build()
    body = java(table)
    old = None
    if os.path.exists(OUT):
        with open(OUT, encoding="utf-8") as f:
            old = f.read()
    if "--check" in sys.argv:
        if old != body:
            print("Holidays.java 가 생성 결과와 다릅니다")
            return 1
        print("Holidays.java 최신 — %d일" % len(table))
        return 0
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(body)
    print("생성: %s — %d일" % (os.path.relpath(OUT, KIT), len(table)))
    for d in sorted(table):
        print("  %s %s %s" % (d, table[d], ["월", "화", "수", "목", "금", "토", "일"][d.weekday()]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
