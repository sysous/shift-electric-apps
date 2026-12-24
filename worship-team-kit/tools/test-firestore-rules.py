#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""찬양팀 다이어리 v1.2.0 — Firestore 보안 규칙 실제 검증 (배포된 규칙 대상).

Firebase Auth(익명) + Firestore REST 로 세 명(리더·팀원·외부인)을 만들어
  · 외부인 차단(읽기/쓰기/목록)
  · 초대코드 조회 → 합류(올바른 코드만)
  · 팀원 누구나 콘티 생성·수정·삭제
  · 작성자·발신자 위조 차단
  · 팀 설정(이름·초대코드·해산)·팀원 내보내기는 리더만
을 실제 요청의 HTTP 상태로 확인한다. 끝나면 만든 문서는 모두 지운다.

실행: python3 apps/worship-team-kit/tools/test-firestore-rules.py
"""
import json
import os
import random
import string
import sys
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))          # apps/
WS = os.path.dirname(ROOT)                             # /workspace
CFG = os.path.join(ROOT, "worship-team", "firebase-config.js")
DOCS = os.path.join(WS, "documents", "app-upgrades", "conti-diary-v2.0.1", "evidence")
os.makedirs(DOCS, exist_ok=True)

API_KEY = None
PROJECT = None
for line in open(CFG, encoding="utf-8"):
    if "apiKey:" in line:
        API_KEY = line.split("'")[1]
    if "projectId:" in line:
        PROJECT = line.split("'")[1]
assert API_KEY and PROJECT, "firebase-config.js 에서 apiKey/projectId 를 읽지 못했습니다"

FS = "https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents" % PROJECT
RESULTS = []


def check(cond, msg):
    ok = bool(cond)
    RESULTS.append((ok, msg))
    print(("PASS  " if ok else "FAIL  ") + msg)
    return ok


def post_json(url, payload, token=None):
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method="POST")
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return r.status, json.loads(r.read().decode("utf-8") or "{}")
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, {"raw": body[:200]}


def anon_signup():
    st, j = post_json("https://identitytoolkit.googleapis.com/v1/accounts:signUp?key=%s" % API_KEY, {"returnSecureToken": True})
    assert st == 200, (st, j)
    return j["idToken"], j["localId"]


def fs_req(method, path, token=None, payload=None):
    url = FS + path
    data = None
    if payload is not None:
        data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Content-Type", "application/json")
    if token:
        req.add_header("Authorization", "Bearer " + token)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            body = r.read().decode("utf-8")
            return r.status, (json.loads(body) if body else {})
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "ignore")
        try:
            return e.code, json.loads(body)
        except Exception:
            return e.code, {"raw": body[:200]}


def S(v):
    return {"stringValue": v}


def N(v):
    return {"integerValue": str(int(v))}


def L(a):
    return {"arrayValue": {"values": a}}


def m(fields):
    return {"mapValue": {"fields": fields}}


def doc(fields):
    return {"fields": fields}


def code6():
    return "".join(random.choice("ABCDEFGHJKMNPQRSTUVWXYZ23456789") for _ in range(6))


def main():
    tag = "".join(random.choice(string.ascii_lowercase + string.digits) for _ in range(8))
    team_id = "rules-" + tag
    code = code6()
    code2 = code6()
    svc_id = "svc-" + tag
    now = 1797900000000

    tokL, uidL = anon_signup()
    tokM, uidM = anon_signup()
    tokO, uidO = anon_signup()
    print("leader=%s member=%s outsider=%s team=%s code=%s" % (uidL[:6], uidM[:6], uidO[:6], team_id, code))

    try:
        # ── 리더: 팀 문서 생성 → (아직 멤버 문서 없음)
        team_doc = doc({"app": S("worship-team"), "v": N(1), "name": S("규칙 검증팀"), "ownerUid": S(uidL), "code": S(code), "createdAt": N(now), "updatedAt": N(now)})
        st, j = fs_req("POST", "/teams?documentId=" + team_id, tokL, team_doc)
        check(st == 200, "리더 · 팀 문서 생성 허용 (%s)" % st)

        # 외부인: 팀 문서 읽기/목록 → 거부
        st, j = fs_req("GET", "/teams/" + team_id, tokO)
        check(st == 403, "외부인 · 팀 문서 읽기 차단 (%s)" % st)
        st, j = fs_req("GET", "/teams", tokO)
        check(st in (403, 400), "외부인 · 팀 목록 조회 차단 (%s)" % st)
        st, j = fs_req("GET", "/teams/" + team_id + "/members", tokO)
        check(st == 403, "외부인 · 팀원 목록 차단 (%s)" % st)

        # 리더: 멤버(owner) 문서 + 초대코드
        st, j = fs_req("POST", "/teams/%s/members?documentId=%s" % (team_id, uidL), tokL, doc({"uid": S(uidL), "name": S("지훈"), "role": S("owner"), "joinedAt": N(now), "viaCode": S(code)}))
        check(st == 200, "리더 · 본인 owner 멤버 문서 생성 (%s)" % st)
        st, j = fs_req("POST", "/inviteCodes?documentId=" + code, tokL, doc({"teamId": S(team_id), "name": S("규칙 검증팀"), "ownerUid": S(uidL), "createdAt": N(now)}))
        check(st == 200, "리더 · 초대코드 문서 생성 (%s)" % st)

        # 외부인: 초대코드 단건 조회는 가능(합류 안내용), 목록은 불가
        st, j = fs_req("GET", "/inviteCodes/" + code, tokO)
        check(st == 200, "로그인 사용자 · 초대코드 단건 조회 허용 (%s)" % st)
        st, j = fs_req("GET", "/inviteCodes", tokO)
        check(st == 403, "초대코드 목록 조회 차단 (%s)" % st)

        # 외부인: 잘못된 코드로 합류 시도 → 거부 / owner 사칭 → 거부
        st, j = fs_req("POST", "/teams/%s/members?documentId=%s" % (team_id, uidO), tokO, doc({"uid": S(uidO), "name": S("침입자"), "role": S("member"), "joinedAt": N(now), "viaCode": S("ZZZZZZ")}))
        check(st == 403, "외부인 · 틀린 초대코드로 합류 차단 (%s)" % st)
        st, j = fs_req("POST", "/teams/%s/members?documentId=%s" % (team_id, uidO), tokO, doc({"uid": S(uidO), "name": S("침입자"), "role": S("owner"), "joinedAt": N(now), "viaCode": S(code)}))
        check(st == 403, "외부인 · owner 역할 사칭 차단 (%s)" % st)

        # 팀원: 올바른 초대코드로 합류
        st, j = fs_req("POST", "/teams/%s/members?documentId=%s" % (team_id, uidM), tokM, doc({"uid": S(uidM), "name": S("수빈"), "role": S("member"), "joinedAt": N(now), "viaCode": S(code)}))
        check(st == 200, "팀원 · 올바른 초대코드로 합류 허용 (%s)" % st)
        st, j = fs_req("GET", "/teams/" + team_id, tokM)
        check(st == 200, "팀원 · 팀 문서 읽기 허용 (%s)" % st)

        # 팀원: 콘티 생성/수정 허용
        svc_doc = doc({
            "id": S(svc_id), "date": S("2026-12-27"), "time": S("11:00"), "kind": S("주일 2부"), "title": S("성탄 감사예배"), "leader": S(""), "notes": S(""),
            "items": L([m({"id": S("it1"), "type": S("찬양"), "songId": S(""), "title": S("빛으로 비추시네"), "key": S("D"), "bpm": N(72), "minutes": N(5), "note": S("")})]),
            "rehearsal": m({"at": S(""), "memo": S(""), "checks": m({}), "good": S(""), "improve": S("")}),
            "createdAt": N(now), "updatedAt": N(now),
            "createdBy": S(uidM), "createdByName": S("수빈"), "updatedBy": S(uidM), "updatedByName": S("수빈")
        })
        st, j = fs_req("POST", "/teams/%s/services?documentId=%s" % (team_id, svc_id), tokM, svc_doc)
        check(st == 200, "팀원 · 콘티 생성 허용 (%s)" % st)

        svc_edit = json.loads(json.dumps(svc_doc))
        svc_edit["fields"]["title"] = S("성탄 감사예배 (수정)")
        svc_edit["fields"]["updatedAt"] = N(now + 1000)
        st, j = fs_req("PATCH", "/teams/%s/services/%s" % (team_id, svc_id), tokM, svc_edit)
        check(st == 200, "팀원 · 콘티 수정 허용 (%s)" % st)

        # 외부인: 콘티 읽기/수정/삭제 차단
        st, j = fs_req("GET", "/teams/%s/services/%s" % (team_id, svc_id), tokO)
        check(st == 403, "외부인 · 콘티 읽기 차단 (%s)" % st)
        st, j = fs_req("PATCH", "/teams/%s/services/%s" % (team_id, svc_id), tokO, svc_edit)
        check(st == 403, "외부인 · 콘티 수정 차단 (%s)" % st)
        st, j = fs_req("DELETE", "/teams/%s/services/%s" % (team_id, svc_id), tokO)
        check(st == 403, "외부인 · 콘티 삭제 차단 (%s)" % st)

        # 위조 차단: createdBy / updatedBy 를 남의 uid 로
        forged = json.loads(json.dumps(svc_doc))
        forged["fields"]["id"] = S("svc-forged1")
        forged["fields"]["createdBy"] = S(uidO)
        st, j = fs_req("POST", "/teams/%s/services?documentId=svc-forged1" % team_id, tokM, forged)
        check(st == 403, "팀원 · 작성자(createdBy) 위조 콘티 생성 차단 (%s)" % st)
        forged2 = json.loads(json.dumps(svc_edit))
        forged2["fields"]["updatedBy"] = S(uidO)
        st, j = fs_req("PATCH", "/teams/%s/services/%s" % (team_id, svc_id), tokM, forged2)
        check(st == 403, "팀원 · 수정자(updatedBy) 위조 차단 (%s)" % st)
        changed_creator = json.loads(json.dumps(svc_edit))
        changed_creator["fields"]["createdBy"] = S(uidL)
        st, j = fs_req("PATCH", "/teams/%s/services/%s" % (team_id, svc_id), tokM, changed_creator)
        check(st == 403, "팀원 · 작성자(createdBy) 변경 위조 차단 (%s)" % st)

        # 팀 설정은 리더만
        st, j = fs_req("PATCH", "/teams/" + team_id, tokM, doc({"app": S("worship-team"), "v": N(1), "name": S("이름 바꿈"), "ownerUid": S(uidL), "code": S(code), "createdAt": N(now), "updatedAt": N(now + 2000)}))
        check(st == 403, "팀원 · 팀 이름/설정 수정 차단 (%s)" % st)
        st, j = fs_req("DELETE", "/teams/" + team_id, tokM)
        check(st == 403, "팀원 · 팀 해산 차단 (%s)" % st)
        st, j = fs_req("POST", "/inviteCodes?documentId=" + code2, tokM, doc({"teamId": S(team_id), "name": S("규칙 검증팀"), "ownerUid": S(uidM), "createdAt": N(now)}))
        check(st == 403, "팀원 · 초대코드 만들기/재발급 차단 (%s)" % st)

        # 리더: 초대코드 재발급(팀 코드 먼저 바꾸고 새 코드 문서) + 팀 이름 변경 허용
        st, j = fs_req("PATCH", "/teams/" + team_id, tokL, doc({"app": S("worship-team"), "v": N(1), "name": S("규칙 검증팀2"), "ownerUid": S(uidL), "code": S(code2), "createdAt": N(now), "updatedAt": N(now + 3000)}))
        check(st == 200, "리더 · 팀 코드 변경 허용 (%s)" % st)
        st, j = fs_req("POST", "/inviteCodes?documentId=" + code2, tokL, doc({"teamId": S(team_id), "name": S("규칙 검증팀2"), "ownerUid": S(uidL), "createdAt": N(now + 3000)}))
        check(st == 200, "리더 · 새 초대코드 생성 허용 (%s)" % st)
        st, j = fs_req("DELETE", "/inviteCodes/" + code, tokL)
        check(st == 200, "리더 · 옛 초대코드 삭제 허용 (%s)" % st)
        # 옛 코드로는 합류 불가
        tokN, uidN = anon_signup()
        st, j = fs_req("GET", "/inviteCodes/" + code, tokN)
        check(st == 404, "재발급 후 옛 초대코드 조회 불가 (%s)" % st)

        # 팀원: 삭제 허용(누구나)
        st, j = fs_req("DELETE", "/teams/%s/services/%s" % (team_id, svc_id), tokM)
        check(st == 200, "팀원 · 콘티 삭제 허용 (%s)" % st)

        # ══════════ v1.2.0 · 팀 공유 악보(scoreSheets) · 수정 알림(notifications) ══════════
        sheet_id = "sg-" + tag
        big_b64 = "data:image/jpeg;base64," + ("A" * 900050)
        base_img = "data:image/jpeg;base64,/9j/4AAQSkZJRgABAQAAAQABAAD/2wBDAP//////////////////////////////////////////////////////////////////////////////////////wgALCAABAAEBAREA/8QAFBABAAAAAAAAAAAAAAAAAAAAAP/aAAgBAQABPxA="
        sheet_doc = doc({"songId": S(sheet_id), "title": S("빛으로 비추시네"), "dataUrl": S(base_img), "mime": S("image/jpeg"), "width": N(1080), "height": N(1400), "version": N(1), "updatedBy": S(uidM), "updatedByName": S("수빈"), "updatedAt": N(now), "createdBy": S(uidM), "createdByName": S("수빈"), "createdAt": N(now)})
        # 팀원: 첫 악보 업로드(v1) 허용
        st, j = fs_req("POST", "/teams/%s/scoreSheets?documentId=%s" % (team_id, sheet_id), tokM, sheet_doc)
        check(st == 200, "팀원 · 악보 v1 업로드 허용 (%s)" % st)
        # 외부인: 악보 읽기/쓰기/삭제 차단
        st, j = fs_req("GET", "/teams/%s/scoreSheets/%s" % (team_id, sheet_id), tokO)
        check(st == 403, "외부인 · 공유 악보 읽기 차단 (%s)" % st)
        st, j = fs_req("POST", "/teams/%s/scoreSheets?documentId=%s" % (team_id, "sg-out-" + tag), tokO, sheet_doc)
        check(st == 403, "외부인 · 공유 악보 쓰기 차단 (%s)" % st)
        st, j = fs_req("DELETE", "/teams/%s/scoreSheets/%s" % (team_id, sheet_id), tokO)
        check(st == 403, "외부인 · 공유 악보 삭제 차단 (%s)" % st)
        # 리더: 읽기 허용
        st, j = fs_req("GET", "/teams/%s/scoreSheets/%s" % (team_id, sheet_id), tokL)
        check(st == 200, "리더 · 팀원이 올린 공유 악보 읽기 허용 (%s)" % st)
        # 리더: 수정본 v2 로 교체 허용 (createdBy 는 원래 작성자 유지)
        sheet_v2 = json.loads(json.dumps(sheet_doc))
        sheet_v2["fields"]["version"] = N(2)
        sheet_v2["fields"]["updatedBy"] = S(uidL)
        sheet_v2["fields"]["updatedByName"] = S("지훈")
        sheet_v2["fields"]["updatedAt"] = N(now + 5000)
        sheet_v2["fields"]["createdBy"] = S(uidM)
        sheet_v2["fields"]["createdByName"] = S("수빈")
        st, j = fs_req("PATCH", "/teams/%s/scoreSheets/%s" % (team_id, sheet_id), tokL, sheet_v2)
        check(st == 200, "리더 · 악보 수정본 v2 교체 허용 (%s)" % st)
        # 버전 건너뛰기(v2→v4) 차단
        sheet_badver = json.loads(json.dumps(sheet_v2)); sheet_badver["fields"]["version"] = N(4); sheet_badver["fields"]["updatedBy"] = S(uidM); sheet_badver["fields"]["updatedByName"] = S("수빈")
        st, j = fs_req("PATCH", "/teams/%s/scoreSheets/%s" % (team_id, sheet_id), tokM, sheet_badver)
        check(st == 403, "팀원 · 악보 버전 건너뛰기(v2→v4) 차단 (%s)" % st)
        # 발신자 위조(updatedBy=uidO) 차단
        sheet_forged = json.loads(json.dumps(sheet_v2)); sheet_forged["fields"]["version"] = N(3); sheet_forged["fields"]["updatedBy"] = S(uidO)
        st, j = fs_req("PATCH", "/teams/%s/scoreSheets/%s" % (team_id, sheet_id), tokM, sheet_forged)
        check(st == 403, "팀원 · 악보 updatedBy 위조 차단 (%s)" % st)
        # 900,000자 초과 이미지 차단
        sheet_big = json.loads(json.dumps(sheet_v2)); sheet_big["fields"]["version"] = N(3); sheet_big["fields"]["updatedBy"] = S(uidM); sheet_big["fields"]["updatedByName"] = S("수빈"); sheet_big["fields"]["dataUrl"] = S(big_b64)
        st, j = fs_req("PATCH", "/teams/%s/scoreSheets/%s" % (team_id, sheet_id), tokM, sheet_big)
        check(st == 403, "팀원 · 악보 900,000자 초과 업로드 차단 (%s)" % st)
        # 팀원: 자기 수정본 v3 교체 허용
        sheet_v3 = json.loads(json.dumps(sheet_v2)); sheet_v3["fields"]["version"] = N(3); sheet_v3["fields"]["updatedBy"] = S(uidM); sheet_v3["fields"]["updatedByName"] = S("수빈"); sheet_v3["fields"]["updatedAt"] = N(now + 6000)
        st, j = fs_req("PATCH", "/teams/%s/scoreSheets/%s" % (team_id, sheet_id), tokM, sheet_v3)
        check(st == 200, "팀원 · 악보 수정본 v3 교체 허용 (%s)" % st)
        # 알림 문서: 팀원 생성 허용 · 리더 읽기 허용 · 외부인 차단 · actorUid 위조 차단
        notif_id = "nt-" + tag
        notif_doc = doc({"id": S(notif_id), "kind": S("sheet"), "songId": S(sheet_id), "songTitle": S("빛으로 비추시네"), "version": N(3), "actorUid": S(uidM), "actorName": S("수빈"), "createdAt": N(now + 6000)})
        st, j = fs_req("POST", "/teams/%s/notifications?documentId=%s" % (team_id, notif_id), tokM, notif_doc)
        check(st == 200, "팀원 · 악보 수정 알림 생성 허용 (%s)" % st)
        st, j = fs_req("GET", "/teams/%s/notifications/%s" % (team_id, notif_id), tokL)
        check(st == 200, "리더 · 팀원의 악보 수정 알림 읽기 허용 (%s)" % st)
        st, j = fs_req("GET", "/teams/%s/notifications" % team_id, tokO)
        check(st == 403, "외부인 · 알림 목록 차단 (%s)" % st)
        notif_forged = json.loads(json.dumps(notif_doc)); notif_forged["fields"]["actorUid"] = S(uidO)
        st, j = fs_req("POST", "/teams/%s/notifications?documentId=nt-forged-%s" % (team_id, tag), tokM, notif_forged)
        check(st == 403, "팀원 · 알림 actorUid 위조 차단 (%s)" % st)
        notif_out = json.loads(json.dumps(notif_doc)); notif_out["fields"]["id"] = S("nt-out-" + tag); notif_out["fields"]["actorUid"] = S(uidO)
        st, j = fs_req("POST", "/teams/%s/notifications?documentId=nt-out-%s" % (team_id, tag), tokO, notif_out)
        check(st == 403, "외부인 · 알림 생성 차단 (%s)" % st)

        # ══════════ v2.0.0 · 팀 공지(notices) ══════════
        iso = "2026-12-25T07:00:00.000Z"
        notice_id = "nc-" + tag
        notice_doc = doc({"id": S(notice_id), "title": S("성탄 주일 콘티 안내"), "body": S("주일 2부는 11시, 리허설은 10시 20분입니다."), "author": S("수빈"), "pinned": {"booleanValue": True},
                          "createdAt": S(iso), "updatedAt": S(iso), "createdBy": S(uidM), "createdByName": S("수빈"), "updatedBy": S(uidM), "updatedByName": S("수빈"),
                          "updatedAtMs": N(now), "createdAtMs": N(now)})
        st, j = fs_req("POST", "/teams/%s/notices?documentId=%s" % (team_id, notice_id), tokM, notice_doc)
        check(st == 200, "팀원 · 공지 생성 허용 (%s)" % st)
        st, j = fs_req("GET", "/teams/%s/notices/%s" % (team_id, notice_id), tokL)
        check(st == 200, "리더 · 팀원 공지 읽기 허용 (%s)" % st)
        st, j = fs_req("GET", "/teams/%s/notices/%s" % (team_id, notice_id), tokO)
        check(st == 403, "외부인 · 공지 읽기 차단 (%s)" % st)
        st, j = fs_req("GET", "/teams/%s/notices" % team_id, tokO)
        check(st == 403, "외부인 · 공지 목록 차단 (%s)" % st)
        notice_out = json.loads(json.dumps(notice_doc)); notice_out["fields"]["id"] = S("nc-out-" + tag)
        st, j = fs_req("POST", "/teams/%s/notices?documentId=nc-out-%s" % (team_id, tag), tokO, notice_out)
        check(st == 403, "외부인 · 공지 생성 차단 (%s)" % st)
        st, j = fs_req("PATCH", "/teams/%s/notices/%s" % (team_id, notice_id), tokO, notice_doc)
        check(st == 403, "외부인 · 공지 수정 차단 (%s)" % st)
        st, j = fs_req("DELETE", "/teams/%s/notices/%s" % (team_id, notice_id), tokO)
        check(st == 403, "외부인 · 공지 삭제 차단 (%s)" % st)
        notice_forged = json.loads(json.dumps(notice_doc)); notice_forged["fields"]["id"] = S("nc-f-" + tag); notice_forged["fields"]["createdBy"] = S(uidO)
        st, j = fs_req("POST", "/teams/%s/notices?documentId=nc-f-%s" % (team_id, tag), tokM, notice_forged)
        check(st == 403, "팀원 · 공지 createdBy 위조 생성 차단 (%s)" % st)
        notice_extra = json.loads(json.dumps(notice_doc)); notice_extra["fields"]["id"] = S("nc-e-" + tag); notice_extra["fields"]["hack"] = S("x")
        st, j = fs_req("POST", "/teams/%s/notices?documentId=nc-e-%s" % (team_id, tag), tokM, notice_extra)
        check(st == 403, "공지 · 허용되지 않은 필드 차단 (%s)" % st)
        notice_long = json.loads(json.dumps(notice_doc)); notice_long["fields"]["id"] = S("nc-l-" + tag); notice_long["fields"]["title"] = S("가" * 81)
        st, j = fs_req("POST", "/teams/%s/notices?documentId=nc-l-%s" % (team_id, tag), tokM, notice_long)
        check(st == 403, "공지 · 제목 80자 초과 차단 (%s)" % st)
        notice_badpin = json.loads(json.dumps(notice_doc)); notice_badpin["fields"]["id"] = S("nc-p-" + tag); notice_badpin["fields"]["pinned"] = S("yes")
        st, j = fs_req("POST", "/teams/%s/notices?documentId=nc-p-%s" % (team_id, tag), tokM, notice_badpin)
        check(st == 403, "공지 · pinned 타입(bool) 위반 차단 (%s)" % st)
        notice_edit = json.loads(json.dumps(notice_doc))
        notice_edit["fields"]["title"] = S("성탄 주일 콘티 안내 (수정)")
        notice_edit["fields"]["updatedBy"] = S(uidL); notice_edit["fields"]["updatedByName"] = S("지훈")
        notice_edit["fields"]["updatedAtMs"] = N(now + 7000)
        st, j = fs_req("PATCH", "/teams/%s/notices/%s" % (team_id, notice_id), tokL, notice_edit)
        check(st == 200, "리더 · 팀원 공지 수정 허용 (%s)" % st)
        notice_forged2 = json.loads(json.dumps(notice_doc)); notice_forged2["fields"]["updatedBy"] = S(uidO)
        st, j = fs_req("PATCH", "/teams/%s/notices/%s" % (team_id, notice_id), tokM, notice_forged2)
        check(st == 403, "팀원 · 공지 updatedBy 위조 차단 (%s)" % st)
        notice_creator = json.loads(json.dumps(notice_edit)); notice_creator["fields"]["createdBy"] = S(uidL)
        st, j = fs_req("PATCH", "/teams/%s/notices/%s" % (team_id, notice_id), tokM, notice_creator)
        check(st == 403, "팀원 · 공지 createdBy 변경 차단 (%s)" % st)
        st, j = fs_req("DELETE", "/teams/%s/notices/%s" % (team_id, notice_id), tokM)
        check(st == 200, "팀원 · 공지 삭제 허용 (%s)" % st)

        # ══════════ v2.0.1 · 팀 해산 표시(closing) + dataUrl XSS 차단 ══════════
        # 팀원: 팀 해산 표시(closing) 변경 차단 (리더만)
        team_closing_m = doc({"app": S("worship-team"), "v": N(1), "name": S("규칙 검증팀2"), "ownerUid": S(uidL), "code": S(code2), "createdAt": N(now), "updatedAt": N(now + 8000), "closing": {"booleanValue": True}})
        st, j = fs_req("PATCH", "/teams/" + team_id, tokM, team_closing_m)
        check(st == 403, "팀원 · 팀 해산 표시(closing) 변경 차단 (%s)" % st)
        # 리더: closing 타입 위반(bool 아님) 차단
        team_closing_bad = doc({"app": S("worship-team"), "v": N(1), "name": S("규칙 검증팀2"), "ownerUid": S(uidL), "code": S(code2), "createdAt": N(now), "updatedAt": N(now + 8000), "closing": S("yes")})
        st, j = fs_req("PATCH", "/teams/" + team_id, tokL, team_closing_bad)
        check(st == 403, "리더 · closing 타입(bool) 위반 차단 (%s)" % st)
        # 리더: closing: true 기록 허용 · 팀원도 팀 문서에서 closing 읽기 가능
        team_closing_ok = doc({"app": S("worship-team"), "v": N(1), "name": S("규칙 검증팀2"), "ownerUid": S(uidL), "code": S(code2), "createdAt": N(now), "updatedAt": N(now + 9000), "closing": {"booleanValue": True}})
        st, j = fs_req("PATCH", "/teams/" + team_id, tokL, team_closing_ok)
        check(st == 200, "리더 · 팀 해산 표시(closing:true) 기록 허용 (%s)" % st)
        st, j = fs_req("GET", "/teams/" + team_id, tokM)
        cl_val = (((j.get("fields") or {}).get("closing") or {}).get("booleanValue"))
        check(st == 200 and cl_val is True, "팀원 · 팀 문서의 closing:true 읽기 허용 (%s, closing=%s)" % (st, cl_val))
        # 리더: closing 되돌리기(false) 허용 (해산 실패 시)
        team_closing_off = doc({"app": S("worship-team"), "v": N(1), "name": S("규칙 검증팀2"), "ownerUid": S(uidL), "code": S(code2), "createdAt": N(now), "updatedAt": N(now + 9500), "closing": {"booleanValue": False}})
        st, j = fs_req("PATCH", "/teams/" + team_id, tokL, team_closing_off)
        check(st == 200, "리더 · closing:false 되돌리기 허용 (%s)" % st)
        # 따옴표가 섞인 dataUrl(XSS) — 새 문서 생성 차단
        xss_b64 = 'data:image/jpeg;base64,AAAA\" onerror=\"alert(1)'
        xss_id = "sg-xss-" + tag
        sheet_xss = json.loads(json.dumps(sheet_doc))
        sheet_xss["fields"]["songId"] = S(xss_id)
        sheet_xss["fields"]["dataUrl"] = S(xss_b64)
        st, j = fs_req("POST", "/teams/%s/scoreSheets?documentId=%s" % (team_id, xss_id), tokM, sheet_xss)
        check(st == 403, "팀원 · 따옴표 섞인 dataUrl(XSS) 업로드 차단 (%s)" % st)
        # 기존 악보를 XSS dataUrl 로 교체(v3+1)도 차단
        sheet_xss_up = json.loads(json.dumps(sheet_v3))
        sheet_xss_up["fields"]["version"] = N(4)
        sheet_xss_up["fields"]["dataUrl"] = S(xss_b64)
        sheet_xss_up["fields"]["updatedBy"] = S(uidM)
        sheet_xss_up["fields"]["updatedByName"] = S("수빈")
        st, j = fs_req("PATCH", "/teams/%s/scoreSheets/%s" % (team_id, sheet_id), tokM, sheet_xss_up)
        check(st == 403, "팀원 · 기존 악보를 따옴표 섞인 dataUrl 로 교체 차단 (%s)" % st)
        # 공백·개행이 섞인 dataUrl 도 차단
        ws_b64 = "data:image/jpeg;base64,AAAA\nBBBB"
        sheet_ws = json.loads(json.dumps(sheet_v3)); sheet_ws["fields"]["version"] = N(4); sheet_ws["fields"]["dataUrl"] = S(ws_b64); sheet_ws["fields"]["updatedBy"] = S(uidM); sheet_ws["fields"]["updatedByName"] = S("수빈")
        st, j = fs_req("PATCH", "/teams/%s/scoreSheets/%s" % (team_id, sheet_id), tokM, sheet_ws)
        check(st == 403, "팀원 · 공백/개행 섞인 dataUrl 교체 차단 (%s)" % st)

        # 리더: 팀원 내보내기 → 내보낸 뒤 그 팀원은 접근 불가
        st, j = fs_req("DELETE", "/teams/%s/members/%s" % (team_id, uidM), tokL)
        check(st == 200, "리더 · 팀원 내보내기 허용 (%s)" % st)
        st, j = fs_req("GET", "/teams/" + team_id, tokM)
        check(st == 403, "내보낸 팀원 · 팀 접근 차단 (%s)" % st)
        # 팀원 본인 나가기(남아있던 N 계정 대신 새로 합류 후 나가기 확인은 생략)

        # 정리(리더): 초대코드 → 팀 문서 → 본인 멤버
    finally:
        try:
            fs_req("DELETE", "/inviteCodes/" + code2, tokL)
            fs_req("DELETE", "/teams/%s/services/svc-forged1" % team_id, tokL)
            fs_req("DELETE", "/teams/%s/scoreSheets/%s" % (team_id, sheet_id), tokL)
            fs_req("DELETE", "/teams/%s/scoreSheets/sg-xss-%s" % (team_id, tag), tokL)
            fs_req("DELETE", "/teams/%s/notifications/%s" % (team_id, notif_id), tokL)
            fs_req("DELETE", "/teams/%s/notifications/nt-forged-%s" % (team_id, tag), tokL)
            fs_req("DELETE", "/teams/%s/notices/%s" % (team_id, notice_id), tokL)
            fs_req("DELETE", "/teams/%s/notices/nc-f-%s" % (team_id, tag), tokL)
            fs_req("DELETE", "/teams/%s/notices/nc-e-%s" % (team_id, tag), tokL)
            fs_req("DELETE", "/teams/%s/notices/nc-l-%s" % (team_id, tag), tokL)
            fs_req("DELETE", "/teams/%s/notices/nc-p-%s" % (team_id, tag), tokL)
            fs_req("DELETE", "/teams/%s/notices/nc-out-%s" % (team_id, tag), tokL)
            fs_req("DELETE", "/teams/%s/members/%s" % (team_id, uidM), tokL)
            fs_req("DELETE", "/teams/%s/members/%s" % (team_id, uidL), tokL)
            fs_req("DELETE", "/teams/" + team_id, tokL)
        except Exception as e:
            print("cleanup err", e)

    passed = sum(1 for ok, _ in RESULTS if ok)
    failed = len(RESULTS) - passed
    os.makedirs(DOCS, exist_ok=True)
    with open(os.path.join(DOCS, "rules-test-results.txt"), "w", encoding="utf-8") as f:
        f.write("Firestore 보안 규칙 실제 검증 — PASS %d / FAIL %d (project=%s)\n" % (passed, failed, PROJECT))
        f.write("\n".join(("PASS  " if ok else "FAIL  ") + msg for ok, msg in RESULTS) + "\n")
    print("\n==== %d / %d PASS · %d FAIL ====" % (passed, len(RESULTS), failed))
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
