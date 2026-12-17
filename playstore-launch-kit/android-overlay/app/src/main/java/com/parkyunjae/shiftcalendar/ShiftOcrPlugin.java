package com.parkyunjae.shiftcalendar;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
import android.graphics.ColorMatrix;
import android.graphics.ColorMatrixColorFilter;
import android.graphics.Matrix;
import android.graphics.Paint;
import android.graphics.Rect;
import android.util.Base64;

import com.getcapacitor.JSArray;
import com.getcapacitor.JSObject;
import com.getcapacitor.Plugin;
import com.getcapacitor.PluginCall;
import com.getcapacitor.PluginMethod;
import com.getcapacitor.annotation.CapacitorPlugin;

import com.google.android.gms.tasks.OnFailureListener;
import com.google.android.gms.tasks.OnSuccessListener;
import com.google.mlkit.vision.common.InputImage;
import com.google.mlkit.vision.text.Text;
import com.google.mlkit.vision.text.TextRecognition;
import com.google.mlkit.vision.text.TextRecognizer;
import com.google.mlkit.vision.text.korean.KoreanTextRecognizerOptions;

import org.json.JSONObject;

import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * 근무표 사진 → 글자 좌표 (v1.4.0).
 *
 * 구글 ML Kit 한국어 문자 인식(text-recognition-korean)을 앱 안에 넣어
 * 인터넷도, 유료 API 키도 없이 폰에서 바로 읽는다.
 *
 *   (JS) window.Capacitor.Plugins.ShiftOcr.recognize({ image: base64, id, rotate, max })
 *        → { ok, width, height, tokens: [{ t, l, tp, r, b }] }
 *   (JS) window.Capacitor.Plugins.ShiftOcr.crop({ id, rects: [{x,y,w,h}], targetH, gray, contrast })
 *        → { ok, cells: ['주', '야', ''] }
 *
 * 표의 칸 하나(주·야·비·연)는 글자가 작아서 전체 사진을 한 번에 읽으면 잘 놓친다.
 * 그래서 웹뷰가 표 좌표를 먼저 잡고, 칸마다 잘라 크게 늘려서 다시 읽는다(crop).
 * 같은 사진을 여러 번 넘기지 않도록 디코딩한 비트맵은 id 로 잠깐 재사용한다.
 */
@CapacitorPlugin(name = "ShiftOcr")
public class ShiftOcrPlugin extends Plugin {

    /** 사진 한 장을 배치(batch)마다 다시 넘기지 않기 위한 작은 캐시 */
    private static final int CACHE_MAX = 2;
    private static final Map<String, Bitmap> CACHE = new LinkedHashMap<String, Bitmap>(4, 0.75f, true) {
        @Override
        protected boolean removeEldestEntry(Map.Entry<String, Bitmap> eldest) {
            if (size() > CACHE_MAX) {
                Bitmap old = eldest.getValue();
                if (old != null && !old.isRecycled()) old.recycle();
                return true;
            }
            return false;
        }
    };

    /** 한국어 인식기 옵션 — ML Kit 16.0.1 은 Builder 로 만든다 */
    private static KoreanTextRecognizerOptions koreanOptions() {
        return new KoreanTextRecognizerOptions.Builder().build();
    }

    @PluginMethod
    public void ping(PluginCall call) {
        call.resolve(new JSObject().put("native", true).put("engine", "mlkit-korean"));
    }

    /* ---------- 1) 사진 전체에서 글자와 좌표를 뽑는다 ---------- */
    @PluginMethod
    public void recognize(final PluginCall call) {
        String image = call.getString("image", null);
        String id = call.getString("id", null);
        int rotate = call.getInt("rotate", 0);
        int max = call.getInt("max", 0);

        final Bitmap bitmap = bitmapFor(image, id, rotate, max);
        if (bitmap == null) {
            call.reject("image_decode_failed");
            return;
        }

        final TextRecognizer recognizer = TextRecognition.getClient(koreanOptions());
        recognizer
            .process(InputImage.fromBitmap(bitmap, 0))
            .addOnSuccessListener(
                new OnSuccessListener<Text>() {
                    @Override
                    public void onSuccess(Text text) {
                        try {
                            JSObject out = new JSObject();
                            JSArray tokens = new JSArray();
                            List<Text.TextBlock> blocks = text.getTextBlocks();
                            for (int i = 0; i < blocks.size(); i++) {
                                List<Text.Line> lines = blocks.get(i).getLines();
                                for (int j = 0; j < lines.size(); j++) {
                                    List<Text.Element> elements = lines.get(j).getElements();
                                    for (int k = 0; k < elements.size(); k++) {
                                        Text.Element el = elements.get(k);
                                        String str = el.getText();
                                        Rect box = el.getBoundingBox();
                                        if (str == null || box == null) continue;
                                        str = str.trim();
                                        if (str.length() == 0 || box.width() <= 0 || box.height() <= 0) continue;
                                        JSObject o = new JSObject();
                                        o.put("t", str);
                                        o.put("l", box.left);
                                        o.put("tp", box.top);
                                        o.put("r", box.right);
                                        o.put("b", box.bottom);
                                        tokens.put(o);
                                    }
                                }
                            }
                            out.put("ok", true);
                            out.put("width", bitmap.getWidth());
                            out.put("height", bitmap.getHeight());
                            out.put("tokens", tokens);
                            out.put("text", text.getText());
                            call.resolve(out);
                        } catch (Throwable t) {
                            call.reject("ocr_build_failed", String.valueOf(t.getMessage()));
                        }
                    }
                }
            )
            .addOnFailureListener(
                new OnFailureListener() {
                    @Override
                    public void onFailure(Exception e) {
                        call.reject("ocr_failed", String.valueOf(e.getMessage()));
                    }
                }
            )
            .addOnCompleteListener(new com.google.android.gms.tasks.OnCompleteListener<Text>() {
                @Override
                public void onComplete(com.google.android.gms.tasks.Task<Text> task) {
                    try {
                        recognizer.close();
                    } catch (Throwable ignored) {
                    }
                }
            });
    }

    /* ---------- 2) 표의 칸 하나씩 잘라서 다시 읽는다 ---------- */
    @PluginMethod
    public void crop(final PluginCall call) {
        String image = call.getString("image", null);
        final String id = call.getString("id", null);
        JSArray rects = call.getArray("rects");
        int rotate = call.getInt("rotate", 0);
        int max = call.getInt("max", 0);
        int targetH = call.getInt("targetH", 128);
        boolean gray = Boolean.TRUE.equals(call.getBoolean("gray", Boolean.FALSE));
        Double contrastIn = call.getDouble("contrast", 1.0);
        double contrast = contrastIn == null ? 1.0 : contrastIn.doubleValue();

        final Bitmap bitmap = bitmapFor(image, id, rotate, max);
        if (bitmap == null) {
            call.reject("image_decode_failed");
            return;
        }
        if (rects == null) {
            call.reject("no_rects");
            return;
        }

        // 자른 칸 목록을 미리 만들어 둔다 (실패한 칸은 빈 문자열)
        final List<Rect> cropped = new ArrayList<Rect>();
        int n = rects.length();
        for (int i = 0; i < n; i++) {
            Rect r = null;
            try {
                JSONObject o = rects.getJSONObject(i);
                int x = o.optInt("x", -1);
                int y = o.optInt("y", -1);
                int w = o.optInt("w", 0);
                int h = o.optInt("h", 0);
                if (x >= 0 && y >= 0 && w > 0 && h > 0) {
                    r = new Rect(x, y, x + w, y + h);
                }
            } catch (Throwable ignored) {
            }
            cropped.add(r);
        }

        final TextRecognizer recognizer = TextRecognition.getClient(koreanOptions());
        final JSArray out = new JSArray();
        recognizeCell(call, recognizer, bitmap, cropped, 0, out, targetH, gray, contrast);
    }

    private void recognizeCell(
        final PluginCall call,
        final TextRecognizer recognizer,
        final Bitmap bitmap,
        final List<Rect> rects,
        final int idx,
        final JSArray out,
        final int targetH,
        final boolean gray,
        final double contrast
    ) {
        if (idx >= rects.size()) {
            try {
                recognizer.close();
            } catch (Throwable ignored) {
            }
            JSObject res = new JSObject();
            res.put("ok", true);
            res.put("cells", out);
            call.resolve(res);
            return;
        }

        final Bitmap cell = cellBitmap(bitmap, rects.get(idx), targetH, gray, contrast);
        if (cell == null) {
            out.put("");
            recognizeCell(call, recognizer, bitmap, rects, idx + 1, out, targetH, gray, contrast);
            return;
        }

        recognizer
            .process(InputImage.fromBitmap(cell, 0))
            .addOnSuccessListener(
                new OnSuccessListener<Text>() {
                    @Override
                    public void onSuccess(Text text) {
                        String s = text == null ? "" : text.getText();
                        s = s == null ? "" : s.replace("\n", " ").trim();
                        out.put(s);
                        if (!cell.isRecycled()) cell.recycle();
                        recognizeCell(call, recognizer, bitmap, rects, idx + 1, out, targetH, gray, contrast);
                    }
                }
            )
            .addOnFailureListener(
                new OnFailureListener() {
                    @Override
                    public void onFailure(Exception e) {
                        out.put("");
                        if (!cell.isRecycled()) cell.recycle();
                        recognizeCell(call, recognizer, bitmap, rects, idx + 1, out, targetH, gray, contrast);
                    }
                }
            );
    }

    /* ---------- 비트맵 준비 ---------- */

    private Bitmap bitmapFor(String image, String id, int rotate, int max) {
        String key = (id == null ? "" : id) + "|" + ((rotate % 360) + 360) % 360 + "|" + max;
        synchronized (CACHE) {
            Bitmap hit = CACHE.get(key);
            if (hit != null && !hit.isRecycled()) return hit;
        }

        Bitmap bitmap = null;
        if (image != null && image.length() > 0) {
            try {
                byte[] bytes = Base64.decode(image, Base64.DEFAULT);
                BitmapFactory.Options opt = new BitmapFactory.Options();
                opt.inPreferredConfig = Bitmap.Config.ARGB_8888;
                bitmap = BitmapFactory.decodeByteArray(bytes, 0, bytes.length, opt);
            } catch (Throwable t) {
                bitmap = null;
            }
        }
        if (bitmap == null && id != null) {
            // 이미 받아 둔 사진의 다른 변형을 재사용 (회전만 다를 때)
            synchronized (CACHE) {
                for (Map.Entry<String, Bitmap> e : CACHE.entrySet()) {
                    if (e.getKey().startsWith(id + "|")) {
                        Bitmap base = e.getValue();
                        if (base != null && !base.isRecycled()) {
                            bitmap = base;
                            break;
                        }
                    }
                }
            }
        }
        if (bitmap == null) return null;

        bitmap = transform(bitmap, rotate, max);
        synchronized (CACHE) {
            CACHE.put(key, bitmap);
        }
        return bitmap;
    }

    private Bitmap transform(Bitmap src, int rotate, int max) {
        Bitmap out = src;
        int r = ((rotate % 360) + 360) % 360;
        if (r != 0) {
            Matrix m = new Matrix();
            m.postRotate(r);
            try {
                Bitmap rotated = Bitmap.createBitmap(out, 0, 0, out.getWidth(), out.getHeight(), m, true);
                if (rotated != out && out != src) out.recycle();
                out = rotated;
            } catch (Throwable ignored) {
            }
        }
        if (max > 0) {
            int w = out.getWidth(), h = out.getHeight();
            int side = Math.max(w, h);
            if (side > max) {
                double k = (double) max / (double) side;
                int nw = Math.max(1, (int) Math.round(w * k));
                int nh = Math.max(1, (int) Math.round(h * k));
                try {
                    Bitmap small = Bitmap.createScaledBitmap(out, nw, nh, true);
                    if (small != out && out != src) out.recycle();
                    out = small;
                } catch (Throwable ignored) {
                }
            }
        }
        return out;
    }

    /** 칸 하나를 잘라서 — 테두리 글자가 잘리지 않게 살짝 여유를 두고 — 크게 늘린다 */
    private Bitmap cellBitmap(Bitmap src, Rect rect, int targetH, boolean gray, double contrast) {
        if (src == null || rect == null) return null;
        int padX = Math.max(2, (int) (rect.width() * 0.14));
        int padY = Math.max(2, (int) (rect.height() * 0.14));
        int left = Math.max(0, rect.left - padX);
        int top = Math.max(0, rect.top - padY);
        int right = Math.min(src.getWidth(), rect.right + padX);
        int bottom = Math.min(src.getHeight(), rect.bottom + padY);
        if (right - left < 2 || bottom - top < 2) return null;

        try {
            Bitmap sub = Bitmap.createBitmap(src, left, top, right - left, bottom - top);
            int h = Math.max(16, targetH);
            double k = (double) h / (double) sub.getHeight();
            if (k < 1.0) k = 1.0;
            if (k > 8.0) k = 8.0;
            int nw = Math.max(1, (int) Math.round(sub.getWidth() * k));
            int nh = Math.max(1, (int) Math.round(sub.getHeight() * k));
            Bitmap big = Bitmap.createScaledBitmap(sub, nw, nh, true);
            if (big != sub && !sub.isRecycled()) sub.recycle();

            if (!gray && Math.abs(contrast - 1.0) < 0.01) return big;

            Bitmap out = Bitmap.createBitmap(big.getWidth(), big.getHeight(), Bitmap.Config.ARGB_8888);
            Canvas canvas = new Canvas(out);
            ColorMatrix cm = new ColorMatrix();
            if (gray) cm.setSaturation(0f);
            ColorMatrix gain = new ColorMatrix();
            float c = (float) contrast;
            // 대비: 중간 회색(128)을 기준으로 벌린다
            float t = (1f - c) * 127.5f;
            gain.set(new float[] { c, 0, 0, 0, t, 0, c, 0, 0, t, 0, 0, c, 0, t, 0, 0, 0, 1, 0 });
            cm.postConcat(gain);
            Paint p = new Paint(Paint.FILTER_BITMAP_FLAG);
            p.setColorFilter(new ColorMatrixColorFilter(cm));
            canvas.drawBitmap(big, 0, 0, p);
            if (!big.isRecycled()) big.recycle();
            return out;
        } catch (Throwable t) {
            return null;
        }
    }
}
