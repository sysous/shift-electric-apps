package com.parkyunjae.churchdiary;

import android.Manifest;
import android.app.Activity;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.os.Handler;
import android.os.Looper;
import android.provider.MediaStore;
import android.speech.RecognitionListener;
import android.speech.RecognizerIntent;
import android.speech.SpeechRecognizer;
import android.view.WindowManager;

import com.getcapacitor.JSObject;
import com.getcapacitor.PermissionState;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;
import com.getcapacitor.annotation.Permission;
import com.getcapacitor.annotation.PermissionCallback;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;

/**
 * 웹앱 → 네이티브 다리 (위젯 동기화 + 공유하기 + 백업 저장 + 실시간 음성 받아쓰기).
 *
 *  1) syncWidget — 웹앱이 위젯 요약(JSON 문자열)을 넘기면 SharedPreferences 에 저장하고
 *     홈 화면 위젯 2종을 바로 다시 그린다.
 *       (JS) window.Capacitor.Plugins.ChurchDiaryBridge.syncWidget({ payload: '...' })
 *
 *  2) shareText — 작성한 기록을 안드로이드 시스템 공유 시트(Intent.ACTION_SEND, text/plain)로 넘긴다.
 *     카카오톡 SDK 키 없이도 설치된 카카오톡·문자·메일 등 원하는 앱을 골라 보낼 수 있다.
 *       (JS) window.Capacitor.Plugins.ChurchDiaryBridge.shareText({ title: '...', text: '...' })
 *
 *  3) saveBackup — JSON 백업을 기기 다운로드 폴더에 저장한다(안드로이드 WebView 는 blob 다운로드를
 *     직접 저장하지 못하므로 네이티브 쪽에서 파일을 만든다). Android 10(Q)+ 는 MediaStore 의
 *     Download 컬렉션에(권한 불필요), 그 이전은 앱 전용 외부 저장소에 쓴다.  (v1.2.0 추가)
 *       (JS) window.Capacitor.Plugins.ChurchDiaryBridge.saveBackup({ filename: '...', content: '...' })
 *
 *  4) startDictation / pauseDictation / stopDictation — 안드로이드 SpeechRecognizer 로 한국어(ko-KR)
 *     실시간 받아쓰기를 한다. 부분 결과(partial)·확정 결과(final)·오류(error)를
 *     "dictation" 플러그인 이벤트로 JS 에 전달한다.  (v1.3.0 추가 · v1.5.0 끊김 수정)
 *     - RECORD_AUDIO 권한은 받아쓰기를 시작할 때만 요청한다.
 *     - v1.5.0 끊김 수정:
 *       ① 세션마다 SpeechRecognizer 를 새로 만든다(Android 12+ 에서 인스턴스를 재사용하면
 *          ERROR_CLIENT/BUSY 로 조용히 멈추거나 결과가 오지 않는 문제).
 *       ② 문장이 끝나 onResults 가 오면 60ms 뒤 바로 다음 문장을 듣는다(이전 280ms).
 *          무음·미인식(NO_MATCH/SPEECH_TIMEOUT)도 80ms 뒤 바로 다시 듣는다.
 *       ③ 세션이 끝나거나 오류로 끊기기 전에 화면에 보였던 부분 결과(lastPartial)를 버리지 않고
 *          확정(final)으로 먼저 내려보낸다 — 받아쓰다 빠지는 문장 방지.
 *       ④ 인식기 인스턴스마다 세대 번호(gen)를 붙여, 버린 옛 인식기의 늦은 콜백이
 *          새 세션을 방해하지 못하게 한다.
 *       ⑤ 받아쓰는 동안 화면이 꺼지지 않게 FLAG_KEEP_SCREEN_ON 을 켜고, 멈추면 끈다.
 *       ⑥ 네트워크 오류 등은 점점 간격을 늘려(백오프) 재시도한다. 언어 미지원(12·13)·권한 오류는
 *          안내 후 멈추고, 요청 과다(10)는 더 길게 쉰다. 시작 뒤 4초 안에 onReadyForSpeech 가
 *          없으면(무응답) 인식기를 새로 만들어 다시 시작한다.
 *       ⑦ 이벤트에 세션 번호(sid)를 실어 보내 JS 가 같은 세션의 확정 결과를 한 번만 받아 적게 한다.
 *          pause/stop/destroy 의 상태 변경은 전부 메인 스레드에서 순서대로 처리한다.
 *       (JS) ChurchDiaryBridge.addListener('dictation', cb) → { type: 'partial'|'final'|'error'|'state'|'ended', text, code }
 */
@CapacitorPlugin(
    name = "ChurchDiaryBridge",
    permissions = {
        @Permission(alias = "microphone", strings = { Manifest.permission.RECORD_AUDIO })
    }
)
public class ChurchDiaryBridgePlugin extends Plugin {

    private static final String DICT_LANG = "ko-KR";
    private static final long READY_TIMEOUT_MS = 4000L;   /* 시작 뒤 이 시간 안에 onReadyForSpeech 가 없으면 인식기를 새로 만들어 다시 시작 */
    private SpeechRecognizer recognizer;
    private boolean keepListening = false;
    private int sessionGen = 0;
    private Runnable restartRunnable;
    private Runnable readyWatchdog;
    private String lastPartial = "";
    private int errStreak = 0;
    private final Handler mainHandler = new Handler(Looper.getMainLooper());

    @PluginMethod
    public void syncWidget(PluginCall call) {
        String payload = call.getString("payload", "");
        DiarySnapshot.save(getContext(), payload);
        refreshWidgets();
        call.resolve(new JSObject().put("saved", true));
    }

    @PluginMethod
    public void shareText(PluginCall call) {
        final String title = call.getString("title", "교회 다이어리");
        final String text = call.getString("text", "");
        if (text == null || text.trim().length() == 0) {
            call.reject("empty text");
            return;
        }
        final Context context = getContext();
        if (context == null) {
            call.reject("no context");
            return;
        }
        try {
            final Intent send = new Intent(Intent.ACTION_SEND);
            send.setType("text/plain");
            send.putExtra(Intent.EXTRA_SUBJECT, title);
            send.putExtra(Intent.EXTRA_TEXT, text);
            final Intent chooser = Intent.createChooser(send, title);
            chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            final Activity activity = getActivity();
            if (activity != null) {
                activity.runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        try {
                            activity.startActivity(chooser);
                        } catch (Throwable ignored) {
                        }
                    }
                });
            } else {
                context.startActivity(chooser);
            }
            call.resolve(new JSObject().put("shared", true));
        } catch (Throwable t) {
            call.reject("share failed: " + t.getMessage());
        }
    }

    @PluginMethod
    public void saveBackup(PluginCall call) {
        final String filename = sanitizeFileName(call.getString("filename", "church-diary-backup.json"));
        final String content = call.getString("content", "");
        final Context context = getContext();
        if (context == null) {
            call.reject("no context");
            return;
        }
        if (content == null || content.length() == 0) {
            call.reject("empty backup");
            return;
        }
        try {
            byte[] bytes = content.getBytes(StandardCharsets.UTF_8);
            String savedPath;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                ContentValues values = new ContentValues();
                values.put(MediaStore.MediaColumns.DISPLAY_NAME, filename);
                values.put(MediaStore.MediaColumns.MIME_TYPE, "application/json");
                values.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS);
                Uri uri = context.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                if (uri == null) {
                    call.reject("downloads insert failed");
                    return;
                }
                OutputStream os = null;
                try {
                    os = context.getContentResolver().openOutputStream(uri);
                    if (os == null) {
                        call.reject("downloads stream failed");
                        return;
                    }
                    os.write(bytes);
                    os.flush();
                } finally {
                    if (os != null) {
                        try { os.close(); } catch (Throwable ignored) { }
                    }
                }
                savedPath = "Download/" + filename;
            } else {
                File dir = context.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
                if (dir == null) dir = context.getFilesDir();
                if (!dir.exists()) dir.mkdirs();
                File out = new File(dir, filename);
                FileOutputStream fos = new FileOutputStream(out);
                try {
                    fos.write(bytes);
                    fos.flush();
                } finally {
                    try { fos.close(); } catch (Throwable ignored) { }
                }
                savedPath = out.getAbsolutePath();
            }
            call.resolve(new JSObject().put("saved", true).put("path", savedPath));
        } catch (Throwable t) {
            call.reject("save failed: " + t.getMessage());
        }
    }

    private static String sanitizeFileName(String name) {
        String n = (name == null ? "" : name).replaceAll("[^A-Za-z0-9._-]", "_");
        if (n.length() == 0) n = "church-diary-backup.json";
        return n;
    }

    @PluginMethod
    public void ping(PluginCall call) {
        call.resolve(new JSObject().put("native", true));
    }

    /* ────────── v1.3.0 실시간 받아쓰기 (SpeechRecognizer) · v1.5.0 끊김 수정 ────────── */

    @PluginMethod
    public void startDictation(PluginCall call) {
        if (getPermissionState("microphone") != PermissionState.GRANTED) {
            requestPermissionForAlias("microphone", call, "micPermissionCallback");
            return;
        }
        beginListening(call);
    }

    @PermissionCallback
    private void micPermissionCallback(PluginCall call) {
        if (getPermissionState("microphone") == PermissionState.GRANTED) {
            beginListening(call);
        } else {
            JSObject ret = new JSObject();
            ret.put("started", false);
            ret.put("reason", "permission_denied");
            call.resolve(ret);
        }
    }

    private void beginListening(final PluginCall call) {
        final Context context = getContext();
        if (context == null) {
            call.reject("no context");
            return;
        }
        mainHandler.post(new Runnable() {
            @Override
            public void run() {
                try {
                    if (!SpeechRecognizer.isRecognitionAvailable(context)) {
                        JSObject ret = new JSObject();
                        ret.put("started", false);
                        ret.put("reason", "unavailable");
                        call.resolve(ret);
                        return;
                    }
                    cancelRestart();
                    keepListening = true;
                    lastPartial = "";
                    errStreak = 0;
                    setKeepScreenOn(true);
                    if (!startNewSession()) {
                        keepListening = false;
                        setKeepScreenOn(false);
                        JSObject ret = new JSObject();
                        ret.put("started", false);
                        ret.put("reason", "unavailable");
                        call.resolve(ret);
                        return;
                    }
                    JSObject ret = new JSObject();
                    ret.put("started", true);
                    call.resolve(ret);
                } catch (Throwable t) {
                    keepListening = false;
                    setKeepScreenOn(false);
                    JSObject ret = new JSObject();
                    ret.put("started", false);
                    ret.put("reason", "error");
                    ret.put("message", String.valueOf(t.getMessage()));
                    call.resolve(ret);
                }
            }
        });
    }

    @PluginMethod
    public void pauseDictation(final PluginCall call) {
        /* 시작/재시작과 같은 메인 스레드에서 순서대로 처리한다 (keepListening 경합 방지) */
        mainHandler.post(new Runnable() {
            @Override
            public void run() {
                keepListening = false;
                cancelRestart();
                try {
                    if (recognizer != null) recognizer.stopListening();
                } catch (Throwable ignored) {
                }
                setKeepScreenOn(false);
                emitDictEvent("state", null, 0, 0);
                call.resolve(new JSObject().put("paused", true));
            }
        });
    }

    @PluginMethod
    public void stopDictation(final PluginCall call) {
        mainHandler.post(new Runnable() {
            @Override
            public void run() {
                keepListening = false;
                cancelRestart();
                try {
                    if (recognizer != null) recognizer.stopListening();
                } catch (Throwable ignored) {
                }
                setKeepScreenOn(false);
                emitDictEvent("state", null, 0, 0);
                call.resolve(new JSObject().put("stopped", true));
            }
        });
    }

    private Intent buildRecognizerIntent() {
        Intent intent = new Intent(RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_MODEL, RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE, DICT_LANG);
        intent.putExtra(RecognizerIntent.EXTRA_LANGUAGE_PREFERENCE, DICT_LANG);
        intent.putExtra(RecognizerIntent.EXTRA_PARTIAL_RESULTS, true);
        intent.putExtra(RecognizerIntent.EXTRA_MAX_RESULTS, 1);
        // 문장이 끝난 뒤에도 엔진이 조금 더 기다렸다가 결과를 주도록 넉넉히 잡는다.
        intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_COMPLETE_SILENCE_LENGTH_MILLIS, 10000L);
        intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_POSSIBLY_COMPLETE_SILENCE_LENGTH_MILLIS, 20000L);
        intent.putExtra(RecognizerIntent.EXTRA_SPEECH_INPUT_MINIMUM_LENGTH_MILLIS, 1500L);
        Context ctx = getContext();
        if (ctx != null) intent.putExtra(RecognizerIntent.EXTRA_CALLING_PACKAGE, ctx.getPackageName());
        return intent;
    }

    /** 인식기 인스턴스마다 세대 번호를 붙인 리스너 — 옛 인스턴스의 늦은 콜백은 무시한다. */
    private RecognitionListener makeListener(final int gen) {
        return new RecognitionListener() {
            private boolean stale() { return gen != sessionGen; }

            @Override
            public void onReadyForSpeech(Bundle params) {
                if (stale()) return;
                cancelWatchdog();
            }

            @Override
            public void onBeginningOfSpeech() { }

            @Override
            public void onRmsChanged(float rmsdB) { }

            @Override
            public void onBufferReceived(byte[] buffer) { }

            @Override
            public void onEndOfSpeech() { }

            @Override
            public void onError(int error) {
                if (stale()) return;
                cancelWatchdog();
                handleDictError(error, gen);
            }

            @Override
            public void onResults(Bundle results) {
                if (stale()) return;
                cancelWatchdog();
                handleDictResults(results, gen);
            }

            @Override
            public void onPartialResults(Bundle partialResults) {
                if (stale()) return;
                cancelWatchdog();
                String text = firstResult(partialResults);
                if (text.length() > 0) {
                    lastPartial = text;
                    errStreak = 0;
                    emitDictEvent("partial", text, 0, gen);
                }
            }

            @Override
            public void onEvent(int eventType, Bundle params) { }
        };
    }

    private void handleDictResults(Bundle results, int gen) {
        /* 이 세션의 콜백은 여기서 끝 — 세대를 올려 늦게 도착하는 같은 세션의 결과를 거른다 */
        sessionGen++;
        String text = firstResult(results);
        if (text.length() == 0) text = lastPartial;   // 확정 결과가 비면 화면에 보였던 부분 결과를 확정본으로 남긴다
        lastPartial = "";
        errStreak = 0;
        if (text.length() > 0) emitDictEvent("final", text, 0, gen);
        if (keepListening) {
            scheduleRestart(60);   // 문장이 끝나면 곧바로 다음 문장을 듣는다
        } else {
            emitDictEvent("ended", null, 0, 0);
        }
    }

    private void handleDictError(int error, int gen) {
        if (!keepListening) {
            sessionGen++;
            emitDictEvent("ended", null, error, 0);
            return;
        }
        sessionGen++;
        // 세션이 오류로 끊기기 전에 화면에 보였던 부분 결과를 버리지 않고 확정본으로 옮긴다
        if (lastPartial.length() > 0) {
            String carry = lastPartial;
            lastPartial = "";
            emitDictEvent("final", carry, 0, gen);
        }
        if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS
                || error == SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED
                || error == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE) {
            /* 권한·한국어 인식 불가 — 무한 재시도하지 않고 안내 후 멈춘다 */
            keepListening = false;
            setKeepScreenOn(false);
            emitDictEvent("error", null, error, 0);
            return;
        }
        errStreak++;
        long delay;
        if (error == SpeechRecognizer.ERROR_NO_MATCH || error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT) {
            delay = 80;    // 무음·미인식 — 바로 다시 듣는다
        } else if (error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) {
            delay = 220;
        } else if (error == SpeechRecognizer.ERROR_TOO_MANY_REQUESTS) {
            delay = Math.min(8000L, 1500L * errStreak);   // 요청 과다 — 점점 더 길게 쉰다
        } else if (error == SpeechRecognizer.ERROR_NETWORK || error == SpeechRecognizer.ERROR_NETWORK_TIMEOUT
                || error == SpeechRecognizer.ERROR_SERVER || error == SpeechRecognizer.ERROR_SERVER_DISCONNECTED) {
            emitDictEvent("error", null, error, 0);
            delay = Math.min(4000L, 600L * errStreak);
        } else if (error == SpeechRecognizer.ERROR_AUDIO) {
            emitDictEvent("error", null, error, 0);
            delay = Math.min(3000L, 400L * errStreak);
        } else {
            // ERROR_CLIENT 등 — 일시적인 상태 오류. 인식기를 새로 만들어 다시 듣는다.
            delay = Math.min(1500L, 150L * errStreak);
        }
        scheduleRestart(delay);
    }

    private String firstResult(Bundle bundle) {
        if (bundle == null) return "";
        ArrayList<String> list = bundle.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
        if (list == null || list.size() == 0 || list.get(0) == null) return "";
        return list.get(0).trim();
    }

    private void cancelRestart() {
        cancelWatchdog();
        if (restartRunnable != null) {
            mainHandler.removeCallbacks(restartRunnable);
            restartRunnable = null;
        }
    }

    private void cancelWatchdog() {
        if (readyWatchdog != null) {
            mainHandler.removeCallbacks(readyWatchdog);
            readyWatchdog = null;
        }
    }

    /** 시작 신호(onReadyForSpeech)가 오지 않으면 인식기를 새로 만들어 다시 시작한다. */
    private void armReadyWatchdog(final int gen) {
        cancelWatchdog();
        readyWatchdog = new Runnable() {
            @Override
            public void run() {
                readyWatchdog = null;
                if (!keepListening || gen != sessionGen) return;
                if (!startNewSession()) scheduleRestart(800);
            }
        };
        mainHandler.postDelayed(readyWatchdog, READY_TIMEOUT_MS);
    }

    /** 메인 스레드에서만 부른다. 지금 세션의 인식기를 새로 만들어 듣기를 시작한다. */
    private boolean startNewSession() {
        cancelWatchdog();
        recreateRecognizer();
        if (recognizer == null) return false;
        final int gen = sessionGen;
        try {
            recognizer.startListening(buildRecognizerIntent());
        } catch (Throwable t) {
            return false;
        }
        armReadyWatchdog(gen);
        return true;
    }

    private void scheduleRestart(long delayMs) {
        cancelRestart();
        restartRunnable = new Runnable() {
            @Override
            public void run() {
                restartRunnable = null;
                if (!keepListening) return;
                if (!startNewSession()) scheduleRestart(800);
            }
        };
        mainHandler.postDelayed(restartRunnable, delayMs);
    }

    private void recreateRecognizer() {
        cancelWatchdog();
        SpeechRecognizer old = recognizer;
        recognizer = null;
        if (old != null) {
            try { old.cancel(); } catch (Throwable ignored) { }
            try { old.destroy(); } catch (Throwable ignored) { }
        }
        Context ctx = getContext();
        if (ctx == null) return;
        try {
            int gen = ++sessionGen;
            recognizer = SpeechRecognizer.createSpeechRecognizer(ctx);
            recognizer.setRecognitionListener(makeListener(gen));
        } catch (Throwable ignored) {
            recognizer = null;
        }
    }

    /** 받아쓰는 동안 화면이 꺼져 인식이 멈추지 않게 한다. */
    private void setKeepScreenOn(final boolean on) {
        final Activity activity = getActivity();
        if (activity == null) return;
        activity.runOnUiThread(new Runnable() {
            @Override
            public void run() {
                try {
                    if (on) activity.getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                    else activity.getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                } catch (Throwable ignored) {
                }
            }
        });
    }

    /** sid = 이벤트가 나온 인식 세션(gen). JS 는 같은 sid 의 확정 결과를 한 번만 받아 적는다. */
    private void emitDictEvent(String type, String text, int code, int sid) {
        JSObject data = new JSObject();
        data.put("type", type);
        if (text != null && text.length() > 0) data.put("text", text);
        if (code != 0) data.put("code", dictErrorName(code));
        if (sid > 0) data.put("sid", sid);
        try {
            notifyListeners("dictation", data);
        } catch (Throwable ignored) {
        }
    }

    private static String dictErrorName(int code) {
        if (code == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) return "permission";
        if (code == SpeechRecognizer.ERROR_NETWORK || code == SpeechRecognizer.ERROR_NETWORK_TIMEOUT
                || code == SpeechRecognizer.ERROR_SERVER || code == SpeechRecognizer.ERROR_SERVER_DISCONNECTED) return "network";
        if (code == SpeechRecognizer.ERROR_AUDIO) return "audio";
        if (code == SpeechRecognizer.ERROR_TOO_MANY_REQUESTS) return "busy";
        if (code == SpeechRecognizer.ERROR_LANGUAGE_NOT_SUPPORTED || code == SpeechRecognizer.ERROR_LANGUAGE_UNAVAILABLE) return "language";
        return "unknown";
    }

    @Override
    protected void handleOnDestroy() {
        mainHandler.post(new Runnable() {
            @Override
            public void run() {
                keepListening = false;
                cancelRestart();
                sessionGen++;
                setKeepScreenOn(false);
                try {
                    if (recognizer != null) recognizer.destroy();
                    recognizer = null;
                } catch (Throwable ignored) {
                }
            }
        });
        super.handleOnDestroy();
    }

    private void refreshWidgets() {
        final Context context = getContext();
        if (context == null) return;
        final Activity activity = getActivity();
        if (activity != null) {
            activity.runOnUiThread(new Runnable() {
                @Override
                public void run() {
                    try {
                        DiaryWidgetUi.updateAll(context);
                    } catch (Throwable ignored) {
                        // 위젯 갱신 실패가 웹뷰(앱 화면)를 죽이지 않게 한다
                    }
                }
            });
        } else {
            try {
                DiaryWidgetUi.updateAll(context);
            } catch (Throwable ignored) {
            }
        }
    }
}
