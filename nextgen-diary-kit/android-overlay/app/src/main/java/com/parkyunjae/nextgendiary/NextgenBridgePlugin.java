package com.parkyunjae.nextgendiary;

import android.app.Activity;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;

/**
 * 웹앱 → 네이티브 다리 (공유하기 + JSON 백업 저장).
 *
 *  1) shareText — 작성한 출석·공과·기도제목·행사 체크리스트를 안드로이드 시스템 공유 시트
 *     (Intent.ACTION_SEND, text/plain)로 넘긴다. 카카오톡 SDK 키 없이도 설치된
 *     카카오톡·문자·메일 등 원하는 앱을 골라 보낼 수 있다.
 *       (JS) window.Capacitor.Plugins.NextgenBridge.shareText({ title: '...', text: '...' })
 *
 *  2) saveBackup — JSON 백업을 기기 다운로드 폴더에 저장한다(안드로이드 WebView 는 blob 다운로드를
 *     직접 저장하지 못하므로 네이티브 쪽에서 파일을 만든다). Android 10(Q)+ 는 MediaStore 의
 *     Download 컬렉션에(권한 불필요), 그 이전은 앱 전용 외부 저장소에 쓴다.
 *       (JS) window.Capacitor.Plugins.NextgenBridge.saveBackup({ filename: '...', content: '...' })
 *
 *  3) ping — 브릿지 연결 확인.
 */
@CapacitorPlugin(name = "NextgenBridge")
public class NextgenBridgePlugin extends Plugin {

    @PluginMethod
    public void shareText(PluginCall call) {
        final String title = call.getString("title", "다음세대 다이어리");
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
        final String filename = sanitizeFileName(call.getString("filename", "nextgen-diary-backup.json"));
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
                values.put(MediaStore.MediaColumns.IS_PENDING, 1);
                Uri uri = context.getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values);
                if (uri == null) {
                    call.reject("downloads insert failed");
                    return;
                }
                try {
                    OutputStream os = context.getContentResolver().openOutputStream(uri);
                    if (os == null) {
                        try { context.getContentResolver().delete(uri, null, null); } catch (Throwable ignored) { }
                        call.reject("downloads stream failed");
                        return;
                    }
                    try {
                        os.write(bytes);
                        os.flush();
                    } finally {
                        try { os.close(); } catch (Throwable ignored) { }
                    }
                    ContentValues done = new ContentValues();
                    done.put(MediaStore.MediaColumns.IS_PENDING, 0);
                    context.getContentResolver().update(uri, done, null, null);
                } catch (Throwable writeErr) {
                    try { context.getContentResolver().delete(uri, null, null); } catch (Throwable ignored) { }
                    throw writeErr;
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
        if (n.length() == 0) n = "nextgen-diary-backup.json";
        return n;
    }

    @PluginMethod
    public void ping(PluginCall call) {
        call.resolve(new JSObject().put("native", true));
    }
}
