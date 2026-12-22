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
 *     "dictation" 플러그인 이벤트로 JS 에 전달한다.  (v1.3.0 추가)
 *     - RECORD_AUDIO 권한은 받아쓰기를 시작할 때만 요청한다.
 *     - 문장이 끝나 onResults 가 오거나 무음 오류(ERROR_NO_MATCH / ERROR_SPEECH_TIMEOUT)가 나면
 *       keepListening === true 인 동안 자동으로 다시 듣기 시작해 긴 설교도 끊기지 않는다.
 *       (JS) ChurchDiaryBridge.addListener('dictation', cb) → { type: 'partial'|'final'|'error'|'state', text, code }
 */
@CapacitorPlugin(
    name = "ChurchDiaryBridge",
    permissions = {
        @Permission(alias = "microphone", strings = { Manifest.permission.RECORD_AUDIO })
    }
)
public class ChurchDiaryBridgePlugin extends Plugin {

    private static final String DICT_LANG = "ko-KR";
    private SpeechRecognizer recognizer;
    private boolean keepListening = false;
    private Runnable restartRunnable;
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

    /* ────────── v1.3.0 실시간 받아쓰기 (SpeechRecognizer) ────────── */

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
                    if (recognizer == null) {
                        recognizer = SpeechRecognizer.createSpeechRecognizer(context);
                        recognizer.setRecognitionListener(recognitionListener);
                    }
                    keepListening = true;
                    recognizer.startListening(buildRecognizerIntent());
                    JSObject ret = new JSObject();
                    ret.put("started", true);
                    call.resolve(ret);
                } catch (Throwable t) {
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
    public void pauseDictation(PluginCall call) {
        keepListening = false;
        cancelRestart();
        mainHandler.post(new Runnable() {
            @Override
            public void run() {
                try {
                    if (recognizer != null) recognizer.stopListening();
                } catch (Throwable ignored) {
                }
            }
        });
        emitDictEvent("state", null, 0);
        call.resolve(new JSObject().put("paused", true));
    }

    @PluginMethod
    public void stopDictation(PluginCall call) {
        keepListening = false;
        cancelRestart();
        mainHandler.post(new Runnable() {
            @Override
            public void run() {
                try {
                    if (recognizer != null) recognizer.stopListening();
                } catch (Throwable ignored) {
                }
            }
        });
        emitDictEvent("state", null, 0);
        call.resolve(new JSObject().put("stopped", true));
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

    private final RecognitionListener recognitionListener = new RecognitionListener() {
        @Override
        public void onReadyForSpeech(Bundle params) {
        }

        @Override
        public void onBeginningOfSpeech() {
        }

        @Override
        public void onRmsChanged(float rmsdB) {
        }

        @Override
        public void onBufferReceived(byte[] buffer) {
        }

        @Override
        public void onEndOfSpeech() {
        }

        @Override
        public void onError(int error) {
            if (!keepListening) {
                emitDictEvent("ended", null, error);
                return;
            }
            if (error == SpeechRecognizer.ERROR_NO_MATCH || error == SpeechRecognizer.ERROR_SPEECH_TIMEOUT) {
                // 무음·미인식 — 긴 설교 중에도 끊기지 않게 조용히 다시 듣는다.
                scheduleRestart(250);
            } else if (error == SpeechRecognizer.ERROR_RECOGNIZER_BUSY) {
                recreateRecognizer();
                scheduleRestart(350);
            } else if (error == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) {
                keepListening = false;
                emitDictEvent("error", null, error);
            } else if (error == SpeechRecognizer.ERROR_NETWORK || error == SpeechRecognizer.ERROR_NETWORK_TIMEOUT || error == SpeechRecognizer.ERROR_SERVER) {
                emitDictEvent("error", null, error);
                scheduleRestart(1200);
            } else if (error == SpeechRecognizer.ERROR_AUDIO) {
                emitDictEvent("error", null, error);
                scheduleRestart(600);
            } else {
                // ERROR_CLIENT 등 — 일시적인 상태 오류이므로 짧게 쉬었다 다시 듣는다.
                scheduleRestart(350);
            }
        }

        @Override
        public void onResults(Bundle results) {
            String text = firstResult(results);
            if (text.length() > 0) emitDictEvent("final", text, 0);
            if (keepListening) {
                scheduleRestart(280);
            } else {
                emitDictEvent("ended", null, 0);
            }
        }

        @Override
        public void onPartialResults(Bundle partialResults) {
            String text = firstResult(partialResults);
            if (text.length() > 0) emitDictEvent("partial", text, 0);
        }

        @Override
        public void onEvent(int eventType, Bundle params) {
        }
    };

    private String firstResult(Bundle bundle) {
        if (bundle == null) return "";
        ArrayList<String> list = bundle.getStringArrayList(SpeechRecognizer.RESULTS_RECOGNITION);
        if (list == null || list.size() == 0 || list.get(0) == null) return "";
        return list.get(0).trim();
    }

    private void cancelRestart() {
        if (restartRunnable != null) {
            mainHandler.removeCallbacks(restartRunnable);
            restartRunnable = null;
        }
    }

    private void scheduleRestart(long delayMs) {
        cancelRestart();
        restartRunnable = new Runnable() {
            @Override
            public void run() {
                restartRunnable = null;
                if (!keepListening) return;
                try {
                    if (recognizer == null) recreateRecognizer();
                    if (recognizer != null) recognizer.startListening(buildRecognizerIntent());
                } catch (Throwable t) {
                    recreateRecognizer();
                    try {
                        if (recognizer != null) recognizer.startListening(buildRecognizerIntent());
                    } catch (Throwable ignored) {
                    }
                }
            }
        };
        mainHandler.postDelayed(restartRunnable, delayMs);
    }

    private void recreateRecognizer() {
        try {
            if (recognizer != null) recognizer.destroy();
        } catch (Throwable ignored) {
        }
        recognizer = null;
        Context ctx = getContext();
        if (ctx == null) return;
        try {
            recognizer = SpeechRecognizer.createSpeechRecognizer(ctx);
            recognizer.setRecognitionListener(recognitionListener);
        } catch (Throwable ignored) {
            recognizer = null;
        }
    }

    private void emitDictEvent(String type, String text, int code) {
        JSObject data = new JSObject();
        data.put("type", type);
        if (text != null && text.length() > 0) data.put("text", text);
        if (code != 0) data.put("code", dictErrorName(code));
        try {
            notifyListeners("dictation", data);
        } catch (Throwable ignored) {
        }
    }

    private static String dictErrorName(int code) {
        if (code == SpeechRecognizer.ERROR_INSUFFICIENT_PERMISSIONS) return "permission";
        if (code == SpeechRecognizer.ERROR_NETWORK || code == SpeechRecognizer.ERROR_NETWORK_TIMEOUT || code == SpeechRecognizer.ERROR_SERVER) return "network";
        if (code == SpeechRecognizer.ERROR_AUDIO) return "audio";
        return "unknown";
    }

    @Override
    protected void handleOnDestroy() {
        keepListening = false;
        cancelRestart();
        mainHandler.post(new Runnable() {
            @Override
            public void run() {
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
