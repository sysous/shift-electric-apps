#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""교회 다이어리 — 빌드 전 홈 위젯 · 공유 브릿지 검사.

실제 기기에서 "위젯을 로드할 수 없습니다" 가 뜨는 사고를 빌드 전에 막는다.
RemoteViews 가 inflate 하지 못하는 <View>·<Space> 태그를 쓰지 않았는지,
허용 태그(LinearLayout·RelativeLayout·FrameLayout·TextView·ImageView·Button)만 썼는지,
리소스 참조·클래스·리시버 등록·공유 브릿지가 모두 연결됐는지 본다.

검사 항목
  1. res/layout/widget_church*.xml 에 허용되지 않은 태그 0건
     (<View>·<Space>·<include>·<merge>·<ProgressBar> 등 금지)
  2. 레이아웃 XML 이 well-formed 이다
  3. info XML 2종의 initialLayout(안전 레이아웃)·previewLayout·previewImage·description 이 실제로 있다
  4. Java 의 R.id / R.layout / R.string / R.color 참조가 리소스에 있다
  5. AndroidManifest(release·debug) 의 receiver 클래스·info XML 이 있다 (2개)
  6. 각 위젯 클래스가 AppWidgetProvider 를 상속한다
  7. 위젯 브릿지(ChurchDiaryBridgePlugin.syncWidget · DiaryWidgetUi.tap · MainActivity.__churchDiaryOpenTab)
     와 공유 브릿지(ChurchDiaryBridgePlugin.shareText · Intent.ACTION_SEND · text/plain),
     assets/widget-sync.js 가 있다

실행: python3 church-diary-kit/tools/check-widgets.py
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
JAVA = os.path.join(MAIN, "java", "com", "parkyunjae", "churchdiary")
ASSETS = os.path.join(MAIN, "assets")

ALLOWED_TAGS = {"LinearLayout", "RelativeLayout", "FrameLayout", "TextView", "ImageView", "Button"}
EXPLICIT_FORBIDDEN = ("View", "Space", "include", "merge", "ProgressBar")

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

    for p in (glob.glob(os.path.join(RES, "drawable*", "*.xml"))
              + glob.glob(os.path.join(RES, "drawable*", "*.png"))):
        drawables.add(os.path.basename(p).split(".")[0])

    return ids, layouts, strings, colors, drawables


def main():
    ids, layouts, strings, colors, drawables = collect_resources()

    # 1·2. 레이아웃 금지 태그
    for p in sorted(glob.glob(os.path.join(RES, "layout", "widget_church*.xml"))):
        with open(p, encoding="utf-8") as f:
            src = f.read()
        src_nc = re.sub(r"<!--.*?-->", "", src, flags=re.S)  # 주석 안의 태그 이름은 무시
        for tag in EXPLICIT_FORBIDDEN:
            if re.search(r"<%s(\s|/|>)" % tag, src_nc):
                fail("금지 태그 <%s> — %s (RemoteViews 가 inflate 하지 못한다)" % (tag, os.path.basename(p)))
        root = parse(p)
        if root is None:
            continue
        if root.tag not in ALLOWED_TAGS:
            fail("허용되지 않은 루트 태그 <%s> — %s" % (root.tag, os.path.basename(p)))
        for el in root.iter():
            if el.tag not in ALLOWED_TAGS:
                fail("허용되지 않은 태그 <%s> — %s" % (el.tag, os.path.basename(p)))
        bg = root.get(ANDROID_NS + "background")
        if bg != "@drawable/widget_church_card":
            NOTES.append("%s: 루트 배경이 widget_church_card 가 아님(%s)" % (os.path.basename(p), bg))

    # 3. info XML
    info_files = sorted(glob.glob(os.path.join(RES, "xml", "widget_church_*_info.xml")))
    if len(info_files) != 2:
        fail("위젯 info XML 이 2개가 아님: %d" % len(info_files))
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
        if root.get(ANDROID_NS + "initialLayout") != "@layout/widget_church_safe":
            fail("%s: initialLayout 은 widget_church_safe 여야 한다" % name)
        if root.get(ANDROID_NS + "updatePeriodMillis") in (None, "0"):
            fail("%s: updatePeriodMillis 가 0 (주기 갱신 없음)" % name)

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
        got = []
        for r in root.iter("receiver"):
            cls = r.get(ANDROID_NS + "name") or ""
            simple = cls.split(".")[-1]
            got.append(simple)
            java_path = os.path.join(JAVA, simple + ".java")
            if not os.path.isfile(java_path):
                fail("%s: receiver 클래스 파일이 없음 (%s)" % (variant, cls))
            else:
                with open(java_path, encoding="utf-8") as f:
                    jsrc = f.read()
                if ("extends BaseDiaryWidgetProvider" not in jsrc
                        and "extends AppWidgetProvider" not in jsrc):
                    fail("%s: %s 가 AppWidgetProvider 를 상속하지 않음" % (variant, simple))
            meta = r.find("meta-data")
            if meta is None or meta.get(ANDROID_NS + "resource") is None:
                fail("%s: %s 에 appwidget-provider meta-data 가 없음" % (variant, simple))
            else:
                res_name = meta.get(ANDROID_NS + "resource").split("/")[-1]
                if not os.path.isfile(os.path.join(RES, "xml", res_name + ".xml")):
                    fail("%s: %s 의 meta-data 리소스가 없음 (%s)" % (variant, simple, res_name))
        if len(got) != 2:
            fail("%s: 위젯 receiver 가 2개가 아님 (%d개: %s)" % (variant, len(got), ", ".join(got)))

    # 7. 브릿지 · 공유 · 위젯 여는 코드
    bridge = os.path.join(JAVA, "ChurchDiaryBridgePlugin.java")
    if not os.path.isfile(bridge):
        fail("ChurchDiaryBridgePlugin.java 가 없음")
    else:
        with open(bridge, encoding="utf-8") as f:
            b = f.read()
        for key in ("syncWidget", "shareText", "ACTION_SEND", "text/plain", "EXTRA_TEXT", "DiaryWidgetUi.updateAll"):
            if key not in b:
                fail("ChurchDiaryBridgePlugin.java 에 %s 가 없음" % key)
    main = os.path.join(JAVA, "MainActivity.java")
    if not os.path.isfile(main):
        fail("MainActivity.java 가 없음")
    else:
        with open(main, encoding="utf-8") as f:
            m = f.read()
        for key in ("registerPlugin(ChurchDiaryBridgePlugin.class)", "widget-sync.js", "__churchDiaryOpenTab", "EXTRA_SCREEN"):
            if key not in m:
                fail("MainActivity.java 에 %s 가 없음" % key)
    ui = os.path.join(JAVA, "DiaryWidgetUi.java")
    if os.path.isfile(ui):
        with open(ui, encoding="utf-8") as f:
            u = f.read()
        for key in ("setOnClickPendingIntent", "EXTRA_SCREEN", "\"todo\"", "\"qt\"", "\"read\"", "\"today\""):
            if key not in u:
                fail("DiaryWidgetUi.java 에 %s 가 없음" % key)
    if not os.path.isfile(os.path.join(ASSETS, "widget-sync.js")):
        fail("assets/widget-sync.js 가 없음")
    else:
        with open(os.path.join(ASSETS, "widget-sync.js"), encoding="utf-8") as f:
            ws = f.read()
        if "ChurchDiaryBridge" not in ws:
            fail("widget-sync.js 가 ChurchDiaryBridge 를 부르지 않음")

    print("위젯 검사 — 레이아웃 %d · id %d · 문자열 %d · 색 %d · 드로어블 %d"
          % (len(layouts), len(ids), len(strings), len(colors), len(drawables)))
    for n in NOTES:
        print("  참고  " + n)
    if FAILS:
        print("실패 %d건:" % len(FAILS))
        for f in FAILS:
            print("  - " + f)
        return 1
    print("모두 통과 — RemoteViews 안전 · 리소스/리시버/브릿지 연결 확인")
    return 0


if __name__ == "__main__":
    sys.exit(main())
