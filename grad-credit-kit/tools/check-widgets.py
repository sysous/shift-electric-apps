#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""졸업까지 — 빌드 전 홈 위젯 검사.

실제 기기에서 "위젯을 로드할 수 없습니다" 가 뜨는 사고를 빌드 전에 막는다.
교대근무표 위젯에서 실제로 났던 원인은 RemoteViews 가 inflate 하지 못하는
<View>·<Space> 태그였다. 그 밖에 리소스 참조·클래스·리시버 등록도 함께 본다.

검사 항목
  1. res/layout/*.xml 에 <View>·<Space>·<include>·<merge> 가 없다
  2. 레이아웃 XML 이 well-formed 이다
  3. info XML 의 initialLayout·previewLayout·previewImage·description 이 실제로 있다
  4. Java 의 R.id / R.layout / R.string / R.color 참조가 리소스에 있다
  5. AndroidManifest(release·debug) 의 receiver 클래스·info XML 이 있다
  6. 각 위젯 클래스가 AppWidgetProvider 를 상속한다

실행: python3 grad-credit-kit/tools/check-widgets.py
"""
import glob
import os
import re
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
KIT = os.path.dirname(HERE)
OVERLAY = os.path.join(KIT, "android-overlay", "app", "src")
MAIN = os.path.join(OVERLAY, "main")
RES = os.path.join(MAIN, "res")
JAVA = os.path.join(MAIN, "java", "com", "parkyunjae", "gradtracker")

FAILS = []
NOTES = []

ANDROID_NS = "{http://schemas.android.com/apk/res/android}"


def fail(msg):
    FAILS.append(msg)


def parse(path):
    try:
        return ET.parse(path).getroot()
    except Exception as e:
        fail("XML 을 읽지 못함: %s (%s)" % (path, e))
        return None


def collect_resources():
    ids, layouts, strings, colors, drawables = set(), set(), set(), set(), set()

    for p in glob.glob(os.path.join(RES, "layout", "*.xml")):
        layouts.add(os.path.basename(p)[:-4])
        root = parse(p)
        if root is None:
            continue
        for el in root.iter():
            rid = el.get(ANDROID_NS + "id")
            if rid and rid.startswith("@+id/"):
                ids.add(rid[5:])

    for p in glob.glob(os.path.join(RES, "values*", "*.xml")):
        root = parse(p)
        if root is None:
            continue
        for el in root:
            name = el.get("name")
            if not name:
                continue
            if el.tag == "string":
                strings.add(name)
            elif el.tag == "color":
                colors.add(name)

    for p in glob.glob(os.path.join(RES, "drawable*", "*.xml")) + glob.glob(os.path.join(RES, "drawable*", "*.png")):
        drawables.add(os.path.basename(p).split(".")[0])

    return ids, layouts, strings, colors, drawables


def main():
    ids, layouts, strings, colors, drawables = collect_resources()

    # 1·2. 레이아웃 금지 태그
    forbidden = ("View", "Space", "include", "merge")
    for p in sorted(glob.glob(os.path.join(RES, "layout", "*.xml"))):
        with open(p, encoding="utf-8") as f:
            src = f.read()
        src = re.sub(r"<!--.*?-->", "", src, flags=re.S)  # 주석 안의 태그 이름은 무시
        for tag in forbidden:
            if re.search(r"<%s(\s|/|>)" % tag, src):
                fail("금지 태그 <%s> — %s (RemoteViews 가 inflate 하지 못한다)" % (tag, os.path.basename(p)))
        if "widget_grad" not in os.path.basename(p):
            continue
        root = parse(p)
        if root is None:
            continue
        # 위젯 카드 배경이 있어야 런처에서 카드로 보인다
        bg = root.get(ANDROID_NS + "background")
        if bg != "@drawable/widget_grad_card":
            NOTES.append("%s: 루트 배경이 widget_grad_card 가 아님(%s)" % (os.path.basename(p), bg))

    # 3. info XML
    info_files = sorted(glob.glob(os.path.join(RES, "xml", "widget_grad_*_info.xml")))
    if len(info_files) != 3:
        fail("위젯 info XML 이 3개가 아님: %d" % len(info_files))
    for p in info_files:
        root = parse(p)
        if root is None:
            continue
        name = os.path.basename(p)
        for attr in ("initialLayout", "previewLayout"):
            ref = root.get(ANDROID_NS + attr)
            if not ref or ref.split("/")[-1] not in layouts:
                fail("%s: %s 가 없는 레이아웃을 가리킴 (%s)" % (name, attr, ref))
        ref = root.get(ANDROID_NS + "previewImage")
        if not ref or ref.split("/")[-1] not in drawables:
            fail("%s: previewImage 가 없는 drawable 을 가리킴 (%s)" % (name, ref))
        ref = root.get(ANDROID_NS + "description")
        if not ref or ref.split("/")[-1] not in strings:
            fail("%s: description 문자열이 없음 (%s)" % (name, ref))
        if root.get(ANDROID_NS + "initialLayout") != "@layout/widget_grad_safe":
            fail("%s: initialLayout 은 widget_grad_safe 여야 한다" % name)

    # 4. Java 리소스 참조
    java_files = sorted(glob.glob(os.path.join(JAVA, "*.java")))
    if not java_files:
        fail("Java 파일이 없음: %s" % JAVA)
    for p in java_files:
        with open(p, encoding="utf-8") as f:
            src = f.read()
        for kind, table in (("id", ids), ("layout", layouts), ("string", strings), ("color", colors)):
            for ref in re.findall(r"R\.%s\.([A-Za-z0-9_]+)" % kind, src):
                if ref not in table:
                    fail("%s: R.%s.%s 가 리소스에 없음" % (os.path.basename(p), kind, ref))

    # 5·6. 매니페스트 · 프로바이더
    for variant in ("release", "debug"):
        p = os.path.join(OVERLAY, variant, "AndroidManifest.xml")
        if not os.path.isfile(p):
            fail("%s/AndroidManifest.xml 이 없음" % variant)
            continue
        root = parse(p)
        if root is None:
            continue
        receivers = root.iter("receiver")
        got = []
        for r in receivers:
            cls = r.get(ANDROID_NS + "name") or ""
            simple = cls.split(".")[-1]
            got.append(simple)
            java_path = os.path.join(JAVA, simple + ".java")
            if not os.path.isfile(java_path):
                fail("%s: receiver 클래스 파일이 없음 (%s)" % (variant, cls))
            else:
                with open(java_path, encoding="utf-8") as f:
                    jsrc = f.read()
                    if ("extends BaseGradWidgetProvider" not in jsrc
                            and "extends AppWidgetProvider" not in jsrc):
                        fail("%s: %s 가 AppWidgetProvider 를 상속하지 않음" % (variant, simple))
            meta = r.find("meta-data")
            if meta is None or meta.get(ANDROID_NS + "resource") is None:
                fail("%s: %s 에 appwidget-provider meta-data 가 없음" % (variant, simple))
        if len(got) != 3:
            fail("%s: 위젯 receiver 가 3개가 아님 (%d개: %s)" % (variant, len(got), ", ".join(got)))
        if root.get("package") is None:
            # manifest merge 용이라 package 는 없어도 된다
            pass

    # 패키지 경로
    if not os.path.isdir(JAVA):
        fail("Java 패키지 경로가 없음: %s" % JAVA)

    print("위젯 검사 — 레이아웃 %d · id %d · 문자열 %d · 색 %d · 드로어블 %d"
          % (len(layouts), len(ids), len(strings), len(colors), len(drawables)))
    for n in NOTES:
        print("  참고  " + n)
    if FAILS:
        print("실패 %d건:" % len(FAILS))
        for f in FAILS:
            print("  - " + f)
        return 1
    print("모두 통과 — RemoteViews 안전 · 리소스/리시버 연결 확인")
    return 0


if __name__ == "__main__":
    sys.exit(main())
