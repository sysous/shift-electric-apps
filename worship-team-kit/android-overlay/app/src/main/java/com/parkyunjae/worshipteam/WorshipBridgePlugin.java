package com.parkyunjae.worshipteam;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ContentResolver;
import android.content.ContentValues;
import android.content.Context;
import android.content.Intent;
import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Matrix;
import android.media.ExifInterface;
import android.net.Uri;
import android.os.Build;
import android.os.Environment;
import android.provider.MediaStore;
import android.util.Base64;

import androidx.activity.result.ActivityResult;
import androidx.core.content.FileProvider;

import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.ActivityCallback;
import com.getcapacitor.annotation.CapacitorPlugin;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileOutputStream;
import java.io.InputStream;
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
 *
 *  5) pickGalleryImage — (v2.1.4) 앱 안 「갤러리(앨범)에서 선택」. ACTION_PICK 으로 삼성 갤러리를
 *     직접 열어(Android 13/14/15 에서 READ_MEDIA_IMAGES 권한 불필요) 고른 사진을 긴 변 1800px·
 *     JPEG 88 로 리사이즈해 data:image/jpeg;base64,... 로 돌려준다. 취소하면 { cancelled: true }.
 *       (JS) window.Capacitor.Plugins.WorshipBridge.pickGalleryImage({})
 */
@CapacitorPlugin(name = "WorshipBridge")
public class WorshipBridgePlugin extends Plugin {

    private static final int GALLERY_MAX_SIDE = 1800;
    private static final int GALLERY_JPEG_QUALITY = 88;

    /* ── v2.1.4 — 앱 안 갤러리 선택 (ACTION_PICK → 삼성 갤러리 직접 실행) ─────────── */
    @PluginMethod
    public void pickGalleryImage(PluginCall call) {
        final Activity activity = getActivity();
        if (activity == null) {
            call.reject("no activity");
            return;
        }
        try {
            /* v2.1.5 — Android Intent 규격상 setData() 는 mType 을 null 로 지운다.
               (v2.1.4 는 setType → setData 순서라 type 이 null 이 되어 resolveActivity 가 항상 false,
                결국 ACTION_GET_CONTENT 파일 선택기로만 빠졌다.)
               setDataAndType(content URI, "image/*") 로 data·type 을 함께 유지해야 ACTION_PICK 이 삼성 갤러리로 바로 간다. */
            final Intent pick = new Intent(Intent.ACTION_PICK, MediaStore.Images.Media.EXTERNAL_CONTENT_URI);
            pick.setDataAndType(MediaStore.Images.Media.EXTERNAL_CONTENT_URI, "image/*");
            pick.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            boolean canPick = false;
            try {
                canPick = pick.resolveActivity(activity.getPackageManager()) != null;
            } catch (Throwable ignored) {
            }
            if (canPick) {
                try {
                    startActivityForResult(call, pick, "galleryPickCallback");
                    return;
                } catch (ActivityNotFoundException notFound) {
                    // 아래 방어 시도로 넘어간다
                }
            }
            /* v2.1.5 — resolveActivity 가 null 이어도(일부 삼성/Android 13~15 패키지 가시성) type 없이 content:// URI 만 든
               ACTION_PICK 을 한 번 더 시도한다. 삼성 갤러리(com.sec.android.gallery3d)는 이 형태로도 잘 열린다. */
            try {
                final Intent pickDataOnly = new Intent(Intent.ACTION_PICK, MediaStore.Images.Media.EXTERNAL_CONTENT_URI);
                pickDataOnly.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                startActivityForResult(call, pickDataOnly, "galleryPickCallback");
                return;
            } catch (Throwable ignored2) {
                // 아래 ACTION_GET_CONTENT fallback 으로 넘어간다
            }
            // ACTION_PICK 을 처리할 갤러리 앱이 없는 기기 — 파일 선택기로 대체
            final Intent alt = new Intent(Intent.ACTION_GET_CONTENT);
            alt.setType("image/*");
            alt.addCategory(Intent.CATEGORY_OPENABLE);
            alt.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
            startActivityForResult(call, alt, "galleryPickCallback");
        } catch (Throwable t) {
            call.reject("pick failed: " + t.getMessage());
        }
    }

    @ActivityCallback
    private void galleryPickCallback(PluginCall call, ActivityResult result) {
        if (call == null) return;
        try {
            if (result == null || result.getResultCode() != Activity.RESULT_OK) {
                call.resolve(new JSObject().put("cancelled", true));
                return;
            }
            final Intent data = result.getData();
            final Uri uri = data != null ? data.getData() : null;
            if (uri == null) {
                call.resolve(new JSObject().put("cancelled", true));
                return;
            }
            final Context context = getContext();
            if (context == null) {
                call.reject("no context");
                return;
            }
            final Activity mainActivity = getActivity();
            // Bitmap 디코드·리사이즈·Base64 인코딩은 UI 스레드 밖에서 처리한다
            new Thread(new Runnable() {
                @Override
                public void run() {
                    try {
                        final JSObject out = readGalleryImage(context, uri);
                        if (mainActivity != null) {
                            mainActivity.runOnUiThread(new Runnable() {
                                @Override public void run() { call.resolve(out); }
                            });
                        } else {
                            call.resolve(out);
                        }
                    } catch (final Throwable t) {
                        if (mainActivity != null) {
                            mainActivity.runOnUiThread(new Runnable() {
                                @Override public void run() { call.reject("gallery read failed: " + t.getMessage()); }
                            });
                        } else {
                            call.reject("gallery read failed: " + t.getMessage());
                        }
                    }
                }
            }, "worship-gallery-pick").start();
        } catch (Throwable t) {
            call.reject("gallery read failed: " + t.getMessage());
        }
    }

    private static JSObject readGalleryImage(Context context, Uri uri) throws Exception {
        final ContentResolver cr = context.getContentResolver();
        final BitmapFactory.Options bounds = new BitmapFactory.Options();
        bounds.inJustDecodeBounds = true;
        InputStream in1 = cr.openInputStream(uri);
        if (in1 == null) throw new Exception("stream");
        try {
            BitmapFactory.decodeStream(in1, null, bounds);
        } finally {
            try { in1.close(); } catch (Throwable ignored) {}
        }
        final int srcW = bounds.outWidth, srcH = bounds.outHeight;
        if (srcW <= 0 || srcH <= 0) throw new Exception("decode bounds");

        // 긴 변이 1800px 을 크게 넘으면 샘플링으로 메모리를 아낀 뒤 정확히 줄인다
        int sample = 1;
        while (Math.max(srcW, srcH) / (sample * 2) >= GALLERY_MAX_SIDE) sample *= 2;
        final BitmapFactory.Options opts = new BitmapFactory.Options();
        opts.inSampleSize = sample;
        InputStream in2 = cr.openInputStream(uri);
        if (in2 == null) throw new Exception("stream");
        Bitmap bmp;
        try {
            bmp = BitmapFactory.decodeStream(in2, null, opts);
        } finally {
            try { in2.close(); } catch (Throwable ignored) {}
        }
        if (bmp == null) throw new Exception("decode");

        // EXIF 회전 보정 (API 24+)
        int orientation = ExifInterface.ORIENTATION_NORMAL;
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.N) {
            InputStream in3 = null;
            try {
                in3 = cr.openInputStream(uri);
                if (in3 != null) orientation = new ExifInterface(in3).getAttributeInt(ExifInterface.TAG_ORIENTATION, ExifInterface.ORIENTATION_NORMAL);
            } catch (Throwable ignored) {
            } finally {
                if (in3 != null) { try { in3.close(); } catch (Throwable ignored) {} }
            }
        }

        final int w = bmp.getWidth(), h = bmp.getHeight();
        final float scale = Math.min(1f, (float) GALLERY_MAX_SIDE / (float) Math.max(w, h));
        final Matrix m = new Matrix();
        if (orientation == ExifInterface.ORIENTATION_ROTATE_90) m.postRotate(90);
        else if (orientation == ExifInterface.ORIENTATION_ROTATE_180) m.postRotate(180);
        else if (orientation == ExifInterface.ORIENTATION_ROTATE_270) m.postRotate(270);
        else if (orientation == ExifInterface.ORIENTATION_FLIP_HORIZONTAL) m.postScale(-1f, 1f);
        else if (orientation == ExifInterface.ORIENTATION_FLIP_VERTICAL) m.postScale(1f, -1f);
        if (scale < 1f) m.postScale(scale, scale);

        Bitmap outBmp;
        if (!m.isIdentity()) {
            outBmp = Bitmap.createBitmap(bmp, 0, 0, w, h, m, true);
            if (outBmp != bmp) bmp.recycle();
        } else {
            outBmp = bmp;
        }
        final int outW = outBmp.getWidth(), outH = outBmp.getHeight();
        final ByteArrayOutputStream bos = new ByteArrayOutputStream();
        final boolean ok = outBmp.compress(Bitmap.CompressFormat.JPEG, GALLERY_JPEG_QUALITY, bos);
        outBmp.recycle();
        if (!ok) throw new Exception("compress");
        final String b64 = Base64.encodeToString(bos.toByteArray(), Base64.NO_WRAP);
        return new JSObject()
                .put("cancelled", false)
                .put("dataUrl", "data:image/jpeg;base64," + b64)
                .put("mime", "image/jpeg")
                .put("width", outW)
                .put("height", outH);
    }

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
