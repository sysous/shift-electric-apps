package com.parkyunjae.worshipteam;

import android.app.Activity;
import android.content.ClipData;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;

import androidx.core.content.FileProvider;

import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import org.json.JSONObject;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;

/**
 * 웹앱 → 네이티브 다리 (위젯 동기화 + 공유하기 + 백업 저장).
 *
 *  1) syncWidget — 웹앱이 위젯 요약(JSON 문자열)을 넘기면 SharedPreferences 에 저장하고
 *     홈 화면 위젯 2종을 바로 다시 그린다.
 *       (JS) window.Capacitor.Plugins.WorshipBridge.syncWidget({ payload: '...' })
 *
 *  2) shareText — 콘티·로스터·리허설 기록을 안드로이드 시스템 공유 시트(Intent.ACTION_SEND, text/plain)로 넘긴다.
 *     카카오톡 SDK 키 없이도 설치된 카카오톡·문자·메일 등 원하는 앱을 골라 보낼 수 있다.
 *       (JS) window.Capacitor.Plugins.WorshipBridge.shareText({ title: '...', text: '...' })
 *
 *  4) shareFiles — (v2.0.0) 콘티 문구 + 악보 JPG 여러 장을 한 번에 안드로이드 시스템 공유 시트로 넘긴다.
 *     카카오톡 등에서 문구와 악보 이미지 N장이 함께 첨부된다 (Intent.ACTION_SEND_MULTIPLE + FileProvider URI).
 *       (JS) window.Capacitor.Plugins.WorshipBridge.shareFiles({ title: '...', text: '...', files: [{name:'01_곡.jpg', dataUrl:'data:image/jpeg;base64,...'}] })
 *
 *  3) saveBackup — JSON 백업을 기기 다운로드 폴더에 저장한다(안드로이드 WebView 는 blob 다운로드를
 *     직접 저장하지 못하므로 네이티브 쪽에서 파일을 만든다). Android 10(Q)+ 는 MediaStore 의
 *     Download 컬렉션에(권한 불필요), 그 이전은 앱 전용 외부 저장소에 쓴다.
 *       (JS) window.Capacitor.Plugins.WorshipBridge.saveBackup({ filename: '...', content: '...' })
 */
@CapacitorPlugin(name = "WorshipBridge")
public class WorshipBridgePlugin extends Plugin {

    @PluginMethod
    public void syncWidget(PluginCall call) {
        String payload = call.getString("payload", "");
        WorshipSnapshot.save(getContext(), payload);
        refreshWidgets();
        call.resolve(new JSObject().put("saved", true));
    }

    @PluginMethod
    public void shareText(PluginCall call) {
        final String title = call.getString("title", "찬양팀 다이어리");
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

    /* ── v2.0.0 — 문구 + 악보 JPG N장 같이 공유 (카톡 등 시스템 공유 시트) ─────────── */
    @PluginMethod
    public void shareFiles(PluginCall call) {
        final String title = call.getString("title", "콘티 다이어리");
        final String text = call.getString("text", "");
        final Context context = getContext();
        if (context == null) {
            call.reject("no context");
            return;
        }
        try {
            JSArray files = call.getArray("files");
            ArrayList<Uri> uris = new ArrayList<>();
            if (files != null && files.length() > 0) {
                File dir = new File(context.getCacheDir(), "shared_sheets");
                if (dir.exists()) {
                    File[] old = dir.listFiles();
                    if (old != null) {
                        for (File o : old) {
                            try { o.delete(); } catch (Throwable ignored) {}
                        }
                    }
                }
                if (!dir.exists()) dir.mkdirs();
                String authority = context.getPackageName() + ".fileprovider";
                for (int i = 0; i < files.length(); i++) {
                    JSONObject fo = files.optJSONObject(i);
                    if (fo == null) continue;
                    String dataUrl = fo.optString("dataUrl", "");
                    int comma = dataUrl.indexOf(',');
                    if (comma < 0) continue;
                    byte[] bytes;
                    try {
                        bytes = Base64.decode(dataUrl.substring(comma + 1), Base64.DEFAULT);
                    } catch (Throwable t) {
                        continue;
                    }
                    if (bytes == null || bytes.length == 0) continue;
                    String name = sanitizeSheetName(fo.optString("name", ""), i);
                    File out = new File(dir, name);
                    FileOutputStream fos = new FileOutputStream(out);
                    try {
                        fos.write(bytes);
                        fos.flush();
                    } finally {
                        try { fos.close(); } catch (Throwable ignored) {}
                    }
                    try {
                        uris.add(FileProvider.getUriForFile(context, authority, out));
                    } catch (Throwable ignored) {
                        // FileProvider 이름이 다르면 다음 장으로 넘어간다
                    }
                }
            }
            final Intent send;
            if (!uris.isEmpty()) {
                send = new Intent(Intent.ACTION_SEND_MULTIPLE);
                send.setType("image/jpeg");
                send.putParcelableArrayListExtra(Intent.EXTRA_STREAM, uris);
                ClipData clip = ClipData.newRawUri(title, uris.get(0));
                for (int i = 1; i < uris.size(); i++) clip.addItem(new ClipData.Item(uris.get(i)));
                send.setClipData(clip);
                send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            } else {
                send = new Intent(Intent.ACTION_SEND);
                send.setType("text/plain");
            }
            if (text != null) send.putExtra(Intent.EXTRA_TEXT, text);
            send.putExtra(Intent.EXTRA_SUBJECT, title);
            send.putExtra(Intent.EXTRA_TITLE, title);
            final Intent chooser = Intent.createChooser(send, title);
            chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK);
            chooser.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            final Activity activity = getActivity();
            if (activity != null) {
                activity.runOnUiThread(new Runnable() {
                    @Override
                    public void run() {
                        try { activity.startActivity(chooser); } catch (Throwable ignored) {}
                    }
                });
            } else {
                context.startActivity(chooser);
            }
            call.resolve(new JSObject().put("shared", true).put("count", uris.size()));
        } catch (Throwable t) {
            call.reject("share files failed: " + t.getMessage());
        }
    }

    private static String sanitizeSheetName(String name, int idx) {
        String n = (name == null ? "" : name).replaceAll("[\\\\/:*?\"<>|#%]", "_").trim();
        if (n.length() == 0) n = (idx + 1 < 10 ? "0" : "") + (idx + 1) + "_sheet.jpg";
        String low = n.toLowerCase();
        if (!low.endsWith(".jpg") && !low.endsWith(".jpeg")) n = n + ".jpg";
        return n;
    }

    @PluginMethod
    public void saveBackup(PluginCall call) {
        final String filename = sanitizeFileName(call.getString("filename", "worship-team-backup.json"));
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
        if (n.length() == 0) n = "worship-team-backup.json";
        return n;
    }

    @PluginMethod
    public void ping(PluginCall call) {
        call.resolve(new JSObject().put("native", true));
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
                        WorshipWidgetUi.updateAll(context);
                    } catch (Throwable ignored) {
                        // 위젯 갱신 실패가 웹뷰(앱 화면)를 죽이지 않게 한다
                    }
                }
            });
        } else {
            try {
                WorshipWidgetUi.updateAll(context);
            } catch (Throwable ignored) {
            }
        }
    }
}
