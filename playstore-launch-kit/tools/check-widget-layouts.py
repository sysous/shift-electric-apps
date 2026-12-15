#!/usr/bin/env python3
"""위젯 레이아웃이 RemoteViews 로 정말 inflate 되는지 정적으로 검사한다.

왜 필요한가
  RemoteViews 는 자기 LayoutInflater 필터(RemoteViews.onLoadClass)로
  "@RemoteViews.RemoteView 가 붙은 클래스"만 inflate 한다.
  android.view.View 나 android.widget.Space 는 그 목록에 없어서
  레이아웃에 <View> 를 넣으면 런처에서

      android.view.InflateException: ... Class not allowed to be inflated android.view.View

  가 나고, 사용자 화면에는 "위젯을 로드할 수 없습니다" 가 뜬다.
  (v1.1.0 의 실제 원인. 컴파일은 통과하므로 빌드만으로는 못 잡는다.)

검사 항목
  1) res/layout/widget_*.xml 의 모든 태그가 RemoteViews 허용 클래스인지
  2) res/xml/widget_*_info.xml 의 initialLayout 이 존재하는 레이아웃이고
     그 레이아웃이 (1) 을 통과하는지 / previewLayout 도 같은지
  3) android:background="@drawable/..." 의 drawable 이 있고 <shape|color|bitmap|inset|selector> 인지
  4) 자바의 R.id/R.layout/R.drawable/R.color/R.string 참조가 실제 리소스에 있는지

사용법: python3 tools/check-widget-layouts.py [android-overlay/app/src/main]
종료 코드 0 = 통과, 1 = 문제 있음
"""
import os
import re
import sys
import glob
import xml.etree.ElementTree as ET

ANDROID = "{http://schemas.android.com/apk/res/android}"

# RemoteViews 가 inflate 할 수 있는 클래스 (AOSP @RemoteView 붙은 것들)
ALLOWED = {
    "LinearLayout", "FrameLayout", "RelativeLayout", "GridLayout",
    "TextView", "Button", "ImageView", "ImageButton",
    "ProgressBar", "AnalogClock", "TextClock", "Chronometer",
    "StackView", "ViewFlipper", "AdapterViewFlipper",
    "ListView", "GridView", "ViewStub",
}
# 절대 쓰면 안 되는 대표 (허용 목록에 없으면 어차피 실패하지만 메시지를 친절하게)
KNOWN_BAD = {
    "View": "android.view.View 는 @RemoteView 가 없다 → 빈 TextView 로 대체",
    "Space": "android.widget.Space 도 @RemoteView 가 없다 → 빈 TextView 로 대체",
    "ScrollView": "ScrollView 는 위젯에서 못 쓴다",
    "NestedScrollView": "NestedScrollView 는 위젯에서 못 쓴다",
    "ConstraintLayout": "ConstraintLayout 은 RemoteViews 에서 못 쓴다(LinearLayout/FrameLayout 사용)",
    "CardView": "CardView 는 RemoteViews 에서 못 쓴다(shape drawable 사용)",
    "Switch": "Switch 는 위젯에서 못 쓴다",
    "EditText": "EditText 는 위젯에서 못 쓴다",
}

errors = []
notes = []


def die(msg):
    errors.append(msg)


def localname(tag):
    return tag.split("}")[-1]


def find_res(root, folder, name, exts):
    """res/<folder>/{name}.ext 존재 여부"""
    for ext in exts:
        p = os.path.join(root, "res", folder, name + ext)
        if os.path.exists(p):
            return p
    return None


def collect_res_names(root):
    """res/* 아래 이름 집합"""
    names = {"id": set(), "color": set(), "string": set(), "drawable": set(), "layout": set()}
    for d in glob.glob(os.path.join(root, "res", "*")):
        base = os.path.basename(d)
        if not os.path.isdir(d):
            continue
        kind = base.split("-")[0]
        for f in os.listdir(d):
            stem, ext = os.path.splitext(f)
            if kind == "layout":
                names["layout"].add(stem)
                # 레이아웃에 정의된 @+id/... 를 모은다
                try:
                    raw = open(os.path.join(d, f), encoding="utf-8").read()
                except OSError:
                    raw = ""
                for m in re.findall(r"@\+id/([A-Za-z0-9_]+)", raw):
                    names["id"].add(m)
            elif kind == "drawable":
                names["drawable"].add(stem)
            elif kind in ("values", "xml", "mipmap", "anim", "menu"):
                if ext == ".xml":
                    try:
                        tree = ET.parse(os.path.join(d, f))
                    except ET.ParseError as e:
                        die("XML 파싱 실패 %s: %s" % (os.path.join(d, f), e))
                        continue
                    for el in tree.getroot():
                        t = localname(el.tag)
                        if t in names:
                            nm = el.get("name")
                            if nm:
                                names[t].add(nm)
            elif kind == "xml":
                pass
    # res/xml 에 있는 리소스(예: appwidget-provider)는 layout/count 와 무관
    return names


def check_layout(path, root, tag_cache):
    """레이아웃 하나를 검사하고, 위반 목록을 돌려준다."""
    try:
        tree = ET.parse(path)
    except ET.ParseError as e:
        die("XML 파싱 실패 %s: %s" % (path, e))
        return False
    ok = True
    rel = os.path.relpath(path, root)
    for el in tree.getroot().iter():
        tag = el.tag
        if not isinstance(tag, str):
            continue  # 주석
        name = localname(tag)
        cls = name.split(".")[-1]
        if cls not in ALLOWED:
            hint = KNOWN_BAD.get(cls, "")
            die("%s: <%s> 는 RemoteViews 가 inflate 할 수 없다. %s" % (rel, name, hint))
            ok = False
        bg = el.get(ANDROID + "background")
        if bg and bg.startswith("@drawable/"):
            dname = bg.split("/", 1)[1]
            dpath = find_res(root, "drawable", dname, [".xml", ".png", ".webp", ".jpg", ".9.png"])
            if not dpath:
                die("%s: background @drawable/%s 가 없다" % (rel, dname))
                ok = False
            elif dpath.endswith(".xml"):
                droot = localname(ET.parse(dpath).getroot().tag)
                if droot not in ("shape", "color", "bitmap", "inset", "selector", "ripple", "layer-list"):
                    die("%s: @drawable/%s 의 루트 <%s> 는 위젯 배경으로 부적절" % (rel, dname, droot))
                    ok = False
    tag_cache[path] = ok
    return ok


def check_provider_xml(path, root, names, tag_cache):
    try:
        tree = ET.parse(path)
    except ET.ParseError as e:
        die("XML 파싱 실패 %s: %s" % (path, e))
        return
    rel = os.path.relpath(path, root)
    el = tree.getroot()
    if localname(el.tag) != "appwidget-provider":
        die("%s: 루트가 <appwidget-provider> 가 아니다" % rel)
        return
    for attr in ("initialLayout", "minWidth", "minHeight", "targetCellWidth",
                 "targetCellHeight", "resizeMode", "updatePeriodMillis", "widgetCategory"):
        if el.get(ANDROID + attr) is None:
            notes.append("%s: android:%s 없음" % (rel, attr))
    for attr in ("initialLayout", "previewLayout"):
        val = el.get(ANDROID + attr)
        if not val:
            continue
        if not val.startswith("@layout/"):
            die("%s: android:%s 는 @layout/... 이어야 한다 (지금: %s)" % (rel, attr, val))
            continue
        lname = val.split("/", 1)[1]
        if lname not in names["layout"]:
            die("%s: android:%s=@layout/%s 레이아웃이 없다" % (rel, attr, lname))
            continue
        lpath = os.path.join(root, "res", "layout", lname + ".xml")
        if lpath not in tag_cache:
            check_layout(lpath, root, tag_cache)
        if not tag_cache.get(lpath, False):
            die("%s: android:%s=@layout/%s 가 RemoteViews 허용 규칙을 어긴다" % (rel, attr, lname))


def check_java_refs(root, names):
    jdir = os.path.join(root, "java")
    if not os.path.isdir(jdir):
        return
    pat = re.compile(r"R\.(id|layout|drawable|color|string|xml)\.([A-Za-z0-9_]+)")
    for path in glob.glob(os.path.join(jdir, "**", "*.java"), recursive=True):
        try:
            src = open(path, encoding="utf-8").read()
        except OSError:
            continue
        for kind, name in pat.findall(src):
            rel = os.path.relpath(path, root)
            if kind == "id":
                if name not in names["id"]:
                    die("%s: R.id.%s 가 어떤 레이아웃에도 없다" % (rel, name))
            elif kind == "layout":
                if name not in names["layout"]:
                    die("%s: R.layout.%s 가 없다" % (rel, name))
            elif kind == "drawable":
                if name not in names["drawable"]:
                    die("%s: R.drawable.%s 가 없다" % (rel, name))
            elif kind == "color":
                if name not in names["color"]:
                    die("%s: R.color.%s 가 없다" % (rel, name))
            elif kind == "string":
                if name not in names["string"]:
                    die("%s: R.string.%s 가 없다" % (rel, name))
            elif kind == "xml":
                p = find_res(root, "xml", name, [".xml"])
                if not p:
                    die("%s: R.xml.%s 가 없다" % (rel, name))


def main():
    root = sys.argv[1] if len(sys.argv) > 1 else "android-overlay/app/src/main"
    if not os.path.isdir(os.path.join(root, "res")):
        print("res 폴더가 없다: %s" % root, file=sys.stderr)
        return 2

    names = collect_res_names(root)
    tag_cache = {}

    layouts = sorted(glob.glob(os.path.join(root, "res", "layout", "widget_*.xml")))
    if not layouts:
        die("res/layout/widget_*.xml 이 하나도 없다")
    for p in layouts:
        check_layout(p, root, tag_cache)

    infos = sorted(glob.glob(os.path.join(root, "res", "xml", "widget_*_info.xml")))
    if not infos:
        die("res/xml/widget_*_info.xml 이 하나도 없다")
    for p in infos:
        check_provider_xml(p, root, names, tag_cache)

    check_java_refs(root, names)

    for n in notes:
        print("  참고: %s" % n)
    if errors:
        print("\n위젯 레이아웃 검사 실패 %d건:" % len(errors))
        for e in errors:
            print("  ✗ %s" % e)
        return 1
    print("위젯 레이아웃 검사 통과 — 레이아웃 %d개, provider %d개, RemoteViews 허용 클래스만 사용"
          % (len(layouts), len(infos)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
