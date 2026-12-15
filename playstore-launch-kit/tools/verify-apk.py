#!/usr/bin/env python3
"""APK 안에 실제로 들어간 것을 바이너리에서 직접 확인한다(안드로이드 SDK 없이).

왜 필요한가
  레이아웃이 컴파일은 통과해도 폰에서는 RemoteViews 가 못 읽는 뷰가 있으면
  "위젯을 로드할 수 없습니다" 가 된다(v1.1.0 사고). 그리고 위젯 리시버·리소스가
  실제 APK 에 들어갔는지는 소스만 봐서는 알 수 없다(Gradle 이 뺄 수도 있다).

  릴리스 빌드는 리소스 이름·파일 이름을 줄이기 때문에(res/layout/widget_month.xml →
  res/4z.xml) 이름으로 찾을 수 없다. 그래서 매니페스트 → 리소스 표(resources.arsc) →
  실제 파일 경로 순서로 따라가서 "폰에 설치되는 그 레이아웃"을 직접 연다.

검사 항목
  1) 패키지 · versionCode · versionName
  2) 위젯 리시버 12개 + 각 리시버의 android.appwidget.provider 메타데이터
  3) 그 메타데이터가 가리키는 provider XML → initialLayout / previewLayout 레이아웃까지 추적
  4) 위젯 레이아웃(바이너리 AXML)의 모든 태그가 RemoteViews 허용 클래스인지
  5) 서명 인증서(v1) SHA-256 지문, APK SHA-256

사용법: python3 tools/verify-apk.py <apk경로>
"""
import hashlib
import os
import struct
import subprocess
import sys
import tempfile
import zipfile

REMOTEVIEWS_ALLOWED = {
    "LinearLayout", "FrameLayout", "RelativeLayout", "GridLayout",
    "TextView", "Button", "ImageView", "ImageButton",
    "ProgressBar", "AnalogClock", "TextClock", "Chronometer",
    "StackView", "ViewFlipper", "AdapterViewFlipper",
    "ListView", "GridView", "ViewStub",
}

WIDGET_CLASSES = [
    "ShiftTodayWidgetProvider", "ShiftWeekWidgetProvider",
    "MonthWidgetProvider", "MonthSmallWidgetProvider", "WeekWidgetProvider",
    "FourDayWidgetProvider", "ThreeDayWidgetProvider", "TwoDayWidgetProvider",
    "OneDayWidgetProvider", "TeamWeekWidgetProvider", "TeamMonthWidgetProvider",
    "TeamFourDayWidgetProvider",
]

EMPTY_LAYOUT = "widget_shift_safe"     # initialLayout 으로 쓰는 안전 레이아웃(항상 1개)

problems = []
notes = []


def fail(msg):
    problems.append(msg)


# ---------------------------------------------------------------- AXML
class StringPool:
    def __init__(self, data, off):
        (self.type, self.hsize, self.size) = struct.unpack_from("<HHI", data, off)
        if self.type != 0x0001:
            raise ValueError("string pool 아님: 0x%04x" % self.type)
        (count, style_count, flags, strings_start, styles_start) = struct.unpack_from("<IIIII", data, off + 8)
        self.utf8 = bool(flags & 0x100)
        self.strings = []
        base = off + strings_start
        for i in range(count):
            so = struct.unpack_from("<I", data, off + self.hsize + i * 4)[0]
            p = base + so
            if self.utf8:
                n = data[p]
                p += 1
                if n & 0x80:
                    p += 1
                ln = data[p]
                p += 1
                if ln & 0x80:
                    ln = ((ln & 0x7F) << 8) | data[p]
                    p += 1
                self.strings.append(data[p:p + ln].decode("utf-8", "replace"))
            else:
                ln = struct.unpack_from("<H", data, p)[0]
                p += 2
                if ln & 0x8000:
                    ln = ((ln & 0x7FFF) << 16) | struct.unpack_from("<H", data, p)[0]
                    p += 2
                self.strings.append(data[p:p + ln * 2].decode("utf-16-le", "replace"))

    def get(self, i):
        return self.strings[i] if 0 <= i < len(self.strings) else ""


def parse_axml(data):
    """바이너리 XML → (elements, strings) · elements = [[tag, {attr: value}, depth, children]]"""
    (typ, hsize, size) = struct.unpack_from("<HHI", data, 0)
    if typ != 0x0003:
        raise ValueError("AXML 아님: 0x%04x" % typ)
    off = hsize
    pool = None
    elems = []
    stack = []
    while off + 8 <= len(data):
        (ctype, chsize, csize) = struct.unpack_from("<HHI", data, off)
        if csize <= 0:
            break
        if ctype == 0x0001:
            pool = StringPool(data, off)
        elif ctype == 0x0102:                      # START_ELEMENT
            name_idx = struct.unpack_from("<I", data, off + 20)[0]
            attr_start = struct.unpack_from("<H", data, off + 24)[0]
            attr_size = struct.unpack_from("<H", data, off + 26)[0]
            attr_count = struct.unpack_from("<H", data, off + 28)[0]
            attrs = {}
            for i in range(attr_count):
                a = off + 16 + attr_start + i * attr_size
                ns_idx, aname_idx, raw_idx = struct.unpack_from("<III", data, a)
                vtype = data[a + 15]
                vdata = struct.unpack_from("<I", data, a + 16)[0]
                if vtype == 0x03:
                    val = pool.get(vdata) if pool else ""
                elif vtype == 0x01:
                    val = "@0x%08x" % vdata
                elif vtype == 0x12:
                    val = bool(vdata)
                else:
                    val = vdata
                attrs[pool.get(aname_idx)] = val
            node = [pool.get(name_idx), attrs, len(stack) + 1, []]
            if stack:
                stack[-1][3].append(node)
            elems.append(node)
            stack.append(node)
        elif ctype == 0x0103:                      # END_ELEMENT
            if stack:
                stack.pop()
        off += csize
    return elems, (pool.strings if pool else [])


# ---------------------------------------------------------------- ARSC
def parse_arsc(data):
    """resources.arsc → {resource_id: {"type": int, "name": 키이름, "value": 값문자열|None}}"""
    (typ, hsize, size) = struct.unpack_from("<HHI", data, 0)
    if typ != 0x0002:
        raise ValueError("ARSC 아님")
    off = hsize
    global_pool = None
    if off + 8 <= len(data) and struct.unpack_from("<H", data, off)[0] == 0x0001:
        global_pool = StringPool(data, off)
        off += global_pool.size
    out = {}
    while off + 8 <= len(data):
        (ctype, chsize, csize) = struct.unpack_from("<HHI", data, off)
        if csize <= 0:
            break
        if ctype == 0x0200:                        # PACKAGE
            pkg_id = struct.unpack_from("<I", data, off + 8)[0]
            type_strings_off = struct.unpack_from("<I", data, off + 8 + 4 + 256)[0]
            key_strings_off = struct.unpack_from("<I", data, off + 8 + 4 + 256 + 8)[0]
            type_pool = StringPool(data, off + type_strings_off)
            key_pool = StringPool(data, off + key_strings_off)
            p = off + chsize
            while p + 8 <= off + csize:
                (stype, shsize, ssize) = struct.unpack_from("<HHI", data, p)
                if ssize <= 0:
                    break
                if stype == 0x0201:                # TYPE
                    type_id = data[p + 8]
                    entry_count = struct.unpack_from("<I", data, p + 12)[0]
                    entries_start = struct.unpack_from("<I", data, p + 16)[0]
                    for i in range(entry_count):
                        o = struct.unpack_from("<I", data, p + shsize + i * 4)[0]
                        if o == 0xFFFFFFFF:
                            continue
                        ep = p + entries_start + o
                        key_idx = struct.unpack_from("<I", data, ep + 4)[0]
                        size_f = struct.unpack_from("<H", data, ep)[0]
                        # Res_value: size(2) res0(1) dataType(1) data(4)
                        vtype = data[ep + size_f + 3]
                        vdata = struct.unpack_from("<I", data, ep + size_f + 4)[0]
                        val = None
                        if vtype == 0x03 and global_pool:
                            val = global_pool.get(vdata)
                        rid = (pkg_id << 24) | (type_id << 16) | i
                        out[rid] = {"type": type_id, "name": key_pool.get(key_idx), "value": val}
                p += ssize
        off += csize
    return out


def ref_of(val):
    if isinstance(val, str) and val.startswith("@0x"):
        return int(val[3:], 16)
    return None



def apk_signing_cert(raw):
    """APK Signature Scheme v2/v3 블록에서 첫 인증서(DER)를 꺼낸다.
    (안드로이드 7+ 는 v1 META-INF 서명을 넣지 않을 수 있어서 블록을 직접 읽는다)"""
    # ZIP 끝에서 EOCD 찾기
    i = raw.rfind(b"PK\x05\x06")
    if i < 0:
        return None
    cd_size, cd_off = struct.unpack_from("<II", raw, i + 12)
    if raw[cd_off - 16:cd_off] != b"APK Sig Block 42":
        return None
    size = struct.unpack_from("<Q", raw, cd_off - 24)[0]
    start = cd_off - size - 8
    p = start + 8
    end = cd_off - 24
    while p + 12 <= end:
        pair_len = struct.unpack_from("<Q", raw, p)[0]
        pid = struct.unpack_from("<I", raw, p + 8)[0]
        val = raw[p + 12:p + 8 + pair_len]
        if pid in (0x7109871a, 0xf05368c0):       # v2 / v3
            try:
                q = 0
                _signers_len = struct.unpack_from("<I", val, q)[0]
                q += 4
                _signer_len = struct.unpack_from("<I", val, q)[0]
                q += 4
                signed_len = struct.unpack_from("<I", val, q)[0]
                q += 4
                signed = val[q:q + signed_len]
                r = 0
                _digests_len = struct.unpack_from("<I", signed, r)[0]
                r += 4 + _digests_len
                certs_len = struct.unpack_from("<I", signed, r)[0]
                r += 4
                cert_len = struct.unpack_from("<I", signed, r)[0]
                r += 4
                return signed[r:r + cert_len]
            except struct.error:
                return None
        p += 8 + pair_len
    return None


# ---------------------------------------------------------------- main
EXPECT_VERSION = "1.3.1"
EXPECT_MIN_CODE = 10


def main():
    path = sys.argv[1]
    raw = open(path, "rb").read()
    zf = zipfile.ZipFile(path)

    print("== APK: %s (%.2f MB)" % (os.path.basename(path), len(raw) / 1048576.0))
    print("   SHA-256: %s" % hashlib.sha256(raw).hexdigest())

    # 1) 매니페스트
    elems, _ = parse_axml(zf.read("AndroidManifest.xml"))
    manifest = elems[0]
    pkg = manifest[1].get("package", "?")
    version_name = manifest[1].get("versionName")
    version_code = manifest[1].get("versionCode")
    print("== 패키지: %s · versionName=%s · versionCode=%s" % (pkg, version_name, version_code))
    if not str(version_name) == EXPECT_VERSION:
        fail("versionName 이 %s 이 아니다: %s" % (EXPECT_VERSION, version_name))
    if int(version_code or 0) < EXPECT_MIN_CODE:
        fail("versionCode 가 %d 미만이다: %s" % (EXPECT_MIN_CODE, version_code))

    # 2) 리소스 표 + 파일 경로
    arsc = parse_arsc(zf.read("resources.arsc"))

    def path_of(rid):
        e = arsc.get(rid)
        return e["value"] if e and e.get("value") else None

    # 3) 리시버 → provider XML → 레이아웃
    app = None
    for tag, attrs, depth, kids in elems:
        if tag == "application":
            app = (attrs, kids)
    if app is None:
        fail("<application> 을 찾지 못했다")
        return 1
    receivers = [k for k in app[1] if k[0] == "receiver"]
    print("== 리시버 %d개 (위젯 %d개 기대)" % (len(receivers), len(WIDGET_CLASSES)))

    found = {}
    safe_layouts = set()
    preview_layouts = set()
    for r in receivers:
        name = r[1].get("name", "")
        if not name.startswith("com.parkyunjae.shiftcalendar."):
            notes.append("다른 리시버: %s" % name)
            continue
        cls = name.rsplit(".", 1)[-1]
        meta = [k for k in r[3] if k[0] == "meta-data" and k[1].get("name") == "android.appwidget.provider"]
        if not meta:
            fail("%s 에 android.appwidget.provider 메타데이터가 없다" % cls)
            continue
        info_rid = ref_of(meta[0][1].get("resource"))
        info_path = path_of(info_rid) if info_rid else None
        if not info_path or info_path not in zf.namelist():
            fail("%s 의 provider XML 을 찾지 못했다 (rid=%s path=%s)" % (cls, info_rid, info_path))
            continue
        info_elems, _ = parse_axml(zf.read(info_path))
        info = info_elems[0][1]
        initial = ref_of(info.get("initialLayout"))
        preview = ref_of(info.get("previewLayout"))
        found[cls] = {
            "info": info_path,
            "initialLayout": path_of(initial) if initial else None,
            "previewLayout": path_of(preview) if preview else None,
            "targetCellWidth": info.get("targetCellWidth"),
            "targetCellHeight": info.get("targetCellHeight"),
        }
        if found[cls]["initialLayout"]:
            safe_layouts.add(found[cls]["initialLayout"])
        if found[cls]["previewLayout"]:
            preview_layouts.add(found[cls]["previewLayout"])

    for cls in WIDGET_CLASSES:
        if cls not in found:
            fail("위젯 리시버/리소스 연결 실패: %s" % cls)
    print("== 위젯 연결: %d/%d · initialLayout %d종 · previewLayout %d종" % (
        len(found), len(WIDGET_CLASSES), len(safe_layouts), len(preview_layouts)))
    if len(safe_layouts) != 1:
        notes.append("initialLayout 이 여러 종류다: %s" % safe_layouts)

    # 4) 실제 배포되는 위젯 레이아웃의 태그 검사
    bad = {}
    all_layouts = safe_layouts | preview_layouts
    for lay in sorted(all_layouts):
        if lay not in zf.namelist():
            fail("레이아웃 파일이 APK 안에 없다: %s" % lay)
            continue
        tags = set()
        for e in parse_axml(zf.read(lay))[0]:
            tags.add(e[0])
        for t in tags:
            if t not in REMOTEVIEWS_ALLOWED:
                bad.setdefault(t, set()).add(lay)
    if bad:
        for t, files in bad.items():
            fail("RemoteViews 가 못 읽는 태그 <%s>: %s" % (t, ", ".join(sorted(files))))
    print("== 위젯 레이아웃 %d개 검사 — 태그 %s" % (len(all_layouts), "OK" if not bad else "위반 있음"))

    # 5) 위젯별 크기(칸) — 눈으로 확인할 수 있게 표로
    print("   %-28s %-6s %-26s %s" % ("위젯", "칸", "previewLayout", "initialLayout"))
    for cls in WIDGET_CLASSES:
        f = found.get(cls, {})
        print("   %-28s %-6s %-26s %s" % (
            cls.replace("WidgetProvider", ""),
            "%sx%s" % (f.get("targetCellWidth", "?"), f.get("targetCellHeight", "?")),
            os.path.basename(f.get("previewLayout") or "-"),
            os.path.basename(f.get("initialLayout") or "-")))

    # 6) 서명
    der = apk_signing_cert(raw)
    if der:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".der") as f:
            f.write(der)
            tmpd = f.name
        try:
            fp = subprocess.run(["openssl", "x509", "-inform", "DER", "-in", tmpd,
                                 "-noout", "-fingerprint", "-sha256"],
                                capture_output=True, text=True).stdout.strip()
            subj = subprocess.run(["openssl", "x509", "-inform", "DER", "-in", tmpd,
                                   "-noout", "-subject"],
                                  capture_output=True, text=True).stdout.strip()
            print("== 서명(v2/v3): %s" % fp)
            print("   주체: %s" % subj)
        finally:
            os.unlink(tmpd)
    certs = [n for n in zf.namelist() if n.startswith("META-INF/") and n.upper().endswith((".RSA", ".DSA", ".EC"))]
    if certs:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".p7") as f:
            f.write(zf.read(certs[0]))
            tmp = f.name
        try:
            out = subprocess.run(["openssl", "pkcs7", "-inform", "DER", "-in", tmp,
                                  "-print_certs", "-noout"], capture_output=True, text=True).stdout
            if "BEGIN CERTIFICATE" in out:
                pem = out[out.index("-----BEGIN CERTIFICATE-----"):]
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pem", mode="w") as f2:
                    f2.write(pem)
                    tmp2 = f2.name
                fp = subprocess.run(["openssl", "x509", "-in", tmp2, "-noout", "-fingerprint", "-sha256"],
                                    capture_output=True, text=True).stdout.strip()
                subj = subprocess.run(["openssl", "x509", "-in", tmp2, "-noout", "-subject"],
                                      capture_output=True, text=True).stdout.strip()
                print("== 서명(v1): %s" % fp)
                print("   주체: %s" % subj)
                os.unlink(tmp2)
            else:
                notes.append("v1 서명 인증서를 읽지 못했다(v2/v3 단독 서명일 수 있음)")
        finally:
            os.unlink(tmp)
    else:
        notes.append("META-INF 서명 파일 없음 — v2/v3 서명 단독")

    for n in notes:
        print("   참고: %s" % n)
    if problems:
        print("\n검증 실패 %d건:" % len(problems))
        for p in problems:
            print("  ✗ %s" % p)
        return 1
    print("\n검증 통과 — 위젯 12종 리시버·provider·레이아웃이 APK 안에 있고, RemoteViews 태그 위반 0건")
    return 0


if __name__ == "__main__":
    sys.exit(main())
