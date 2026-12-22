package com.parkyunjae.shiftcalendar;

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

import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;

/**
 * 웹앱 → 네이티브 공유 다리 (v1.5.0).
 *
 *  1) shareImage — 달력 캡쳐 PNG(base64)를 캐시 폴더에 쓰고
 *     FileProvider + Intent.ACTION_SEND(image/png) 로 안드로이드 공유 시트를 연다.
 *     카카오톡 SDK 키 없이도 설치된 카카오톡·문자·메일 등에서 그림을 바로 보낼 수 있다.
 *       (JS) window.Capacitor.Plugins.ShiftShare.shareImage({ base64, filename, title })
 *
 *  2) saveImage — 같은 그림을 기기 사진첩(Pictures/교대근무표)에 저장한다(권한 불필요, Q+).
 *       (JS) window.Capacitor.Plugins.ShiftShare.saveImage({ base64, filename })
 *
 *  3) shareText — 이 달 근무 요약 글을 시스템 공유 시트(text/plain)로 넘긴다.
 *       (JS) window.Capacitor.Plugins.ShiftShare.shareText({ title, text })
 *
 * FileProvider authority 는 Capacitor 기본 템플릿의 ${applicationId}.fileprovider 이고,
 * 미리 들어 있는 res/xml/file_paths.xml 의 cache-path(".") 가 캐시 폴더를 열어 준다.
 */
@CapacitorPlugin(name = "ShiftShare")
public class ShiftSharePlugin extends Plugin {

    @PluginMethod
    public void shareImage(PluginCall call) {
        final String title = call.getString("title", "교대근무표");
        String filename = sanitizeFileName(call.getString("filename", "shift-calendar.png"));
        byte[] bytes = decodePng(call.getString("base64", ""));
        if (bytes == null || bytes.length == 0) {
            call.reject("empty image");
            return;
        }
        final Context context = getContext();
        if (context == null) {
            call.reject("no context");
            return;
        }
        try {
            File dir = new File(context.getCacheDir(), "share");
            if (!dir.exists()) dir.mkdirs();
            /* 하루 넘은 예전 캡쳐는 지운다 */
            File[] old = dir.listFiles();
            if (old != null) {
                long now = System.currentTimeMillis();
                for (int i = 0; i < old.length; i++) {
                    if (old[i].isFile() && now - old[i].lastModified() > 86400000L) {
                        try { old[i].delete(); } catch (Throwable ignored) { }
                    }
                }
            }
            File out = new File(dir, filename);
            FileOutputStream fos = new FileOutputStream(out);
            try {
                fos.write(bytes);
                fos.flush();
            } finally {
                try { fos.close(); } catch (Throwable ignored) { }
            }
            Uri uri = FileProvider.getUriForFile(context, context.getPackageName() + ".fileprovider", out);

            final Intent send = new Intent(Intent.ACTION_SEND);
            send.setType("image/png");
            send.putExtra(Intent.EXTRA_STREAM, uri);
            send.putExtra(Intent.EXTRA_SUBJECT, title);
            send.putExtra(Intent.EXTRA_TEXT, title);
            send.setClipData(ClipData.newRawUri(title, uri));
            send.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);

            final Intent chooser = Intent.createChooser(send, title);
            chooser.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_GRANT_READ_URI_PERMISSION);
            openChooser(context, chooser);

            JSObject res = new JSObject();
            res.put("shared", true);
            res.put("filename", filename);
            res.put("bytes", bytes.length);
            call.resolve(res);
        } catch (Throwable t) {
            call.reject("share failed: " + t.getMessage());
        }
    }

    @PluginMethod
    public void saveImage(PluginCall call) {
        String filename = sanitizeFileName(call.getString("filename", "shift-calendar.png"));
        byte[] bytes = decodePng(call.getString("base64", ""));
        if (bytes == null || bytes.length == 0) {
            call.reject("empty image");
            return;
        }
        Context context = getContext();
        if (context == null) {
            call.reject("no context");
            return;
        }
        try {
            String savedPath;
            if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
                ContentValues values = new ContentValues();
                values.put(MediaStore.MediaColumns.DISPLAY_NAME, filename);
                values.put(MediaStore.MediaColumns.MIME_TYPE, "image/png");
                values.put(MediaStore.MediaColumns.RELATIVE_PATH, Environment.DIRECTORY_PICTURES + "/교대근무표");
                values.put(MediaStore.MediaColumns.IS_PENDING, 1);
                Uri uri = context.getContentResolver().insert(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, values);
                if (uri == null) {
                    call.reject("pictures insert failed");
                    return;
                }
                OutputStream os = null;
                try {
                    os = context.getContentResolver().openOutputStream(uri);
                    if (os == null) {
                        call.reject("pictures stream failed");
                        return;
                    }
                    os.write(bytes);
                    os.flush();
                } finally {
                    if (os != null) {
                        try { os.close(); } catch (Throwable ignored) { }
                    }
                }
                ContentValues done = new ContentValues();
                done.put(MediaStore.MediaColumns.IS_PENDING, 0);
                context.getContentResolver().update(uri, done, null, null);
                savedPath = "Pictures/교대근무표/" + filename;
            } else {
                File dir = context.getExternalFilesDir(Environment.DIRECTORY_PICTURES);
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
            JSObject res = new JSObject();
            res.put("saved", true);
            res.put("path", savedPath);
            call.resolve(res);
        } catch (Throwable t) {
            call.reject("save failed: " + t.getMessage());
        }
    }

    @PluginMethod
    public void shareText(PluginCall call) {
        final String title = call.getString("title", "교대근무표");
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
            openChooser(context, chooser);
            call.resolve(new JSObject().put("shared", true));
        } catch (Throwable t) {
            call.reject("share failed: " + t.getMessage());
        }
    }

    /** 웹앱이 다리가 살아 있는지 확인할 때 */
    @PluginMethod
    public void ping(PluginCall call) {
        call.resolve(new JSObject().put("native", true));
    }

    private void openChooser(Context context, final Intent chooser) {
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
    }

    private byte[] decodePng(String raw) {
        if (raw == null || raw.length() == 0) return null;
        String b64 = raw.trim();
        int comma = b64.indexOf(',');
        if (b64.startsWith("data:") && comma > 0) b64 = b64.substring(comma + 1);
        try {
            return Base64.decode(b64, Base64.DEFAULT);
        } catch (Throwable t) {
            return null;
        }
    }

    private String sanitizeFileName(String name) {
        String s = name == null ? "" : name.trim();
        if (s.length() == 0) s = "shift-calendar.png";
        s = s.replaceAll("[\\\\/:*?\"<>|\\s]+", "_");
        if (!s.toLowerCase().endsWith(".png")) s = s + ".png";
        if (s.length() > 80) s = s.substring(s.length() - 80);
        return s;
    }
}
