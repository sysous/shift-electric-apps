/*
  찬양팀 다이어리 v1.1.0 — (선택 · 현재 미배포) Blaze + Cloud Functions 푸시 알림 확장 훅

  ⚠️ 지금 프로젝트는 무료 Spark 요금제입니다. 이 함수는 배포하지 않았습니다.
     원격 푸시(FCM)를 원할 때 사용자가 Blaze(카드 등록)에 동의하면 아래 순서로 켭니다.
     1) Firebase 콘솔 → 요금제 업그레이드(Blaze) + 예산 알림 설정(사용자 동의 필수)
     2) 이 functions 폴더에서:  firebase deploy --only functions
     3) 앱의 firebase-config.js 에 Cloud Messaging 웹 푸시 인증서(VAPID) 공개 키 추가
     4) 앱에서 알림 권한을 켜면 각 기기의 FCM 토큰이 teams/{teamId}/tokens/{uid} 에 저장됨
        (앱 코드에 saveToken 어댑터가 이미 준비돼 있음 — firestore.rules 의 tokens 규칙도 준비됨)

  동작: 팀의 services 문서가 새로 생기거나(새 콘티) 핵심 내용(날짜·시간·종류·제목·인도·메모·순서)이
        바뀌면 팀원의 기기 토큰으로 [작성자님] 새 예배 콘티가 올라왔어요 / 수정됐어요 알림을 보낸다.
        리허설 체크·메모만 바뀐 경우에는 조용히 넘어간다. 삭제도 알리지 않는다.
*/
const { onDocumentWritten } = require("firebase-functions/v2/firestore");
const { initializeApp } = require("firebase-admin/app");
const { getFirestore } = require("firebase-admin/firestore");
const { getMessaging } = require("firebase-admin/messaging");

initializeApp();

function coreOf(d) {
  return JSON.stringify({
    date: d.date, time: d.time, kind: d.kind, title: d.title,
    leader: d.leader, notes: d.notes, items: d.items
  });
}

exports.notifyTeamOnServiceWrite = onDocumentWritten("teams/{teamId}/services/{svcId}", async (event) => {
  const before = event.data && event.data.before && event.data.before.exists ? event.data.before.data() : null;
  const after = event.data && event.data.after && event.data.after.exists ? event.data.after.data() : null;
  if (!after) return null;                       // 삭제는 알리지 않음
  const isNew = !before;
  if (!isNew && coreOf(before) === coreOf(after)) return null; // 리허설 체크·메모만 바뀐 경우

  const teamId = event.params.teamId;
  const db = getFirestore();
  const snap = await db.collection(`teams/${teamId}/tokens`).get();
  const tokens = snap.docs.map((d) => (d.data() || {}).token).filter(Boolean);
  if (!tokens.length) return null;

  const author = after.updatedByName || after.createdByName || "팀원";
  const title = `[${author}님] ` + (isNew ? "새 예배 콘티가 올라왔어요" : "예배 콘티가 수정됐어요");
  const shortDate = String(after.date || "").slice(5).replace("-", ".");
  const body = `${after.kind || "예배"} · ${shortDate} ${after.time || ""}`.trim();

  const resp = await getMessaging().sendEachForMulticast({
    tokens,
    notification: { title, body },
    data: { teamId, svcId: event.params.svcId, screen: "conti" },
    android: { priority: "high" }
  });

  // 만료·무효 토큰 정리
  const dead = [];
  resp.responses.forEach((r, i) => {
    const code = (r.error && r.error.code) || "";
    if (code.indexOf("registration-token-not-registered") >= 0 || code.indexOf("invalid-argument") >= 0) {
      dead.push(snap.docs[i].ref);
    }
  });
  if (dead.length) await Promise.all(dead.map((ref) => ref.delete()));
  return null;
});
