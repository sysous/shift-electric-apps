package com.parkyunjae.shiftcalendar;

import android.graphics.Bitmap;
import android.graphics.BitmapFactory;
import android.graphics.Canvas;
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
 * 근무표 사진 → 글자 좌표 (v1.4.1).
 *
 * 구글 ML Kit 한국어 문자 인식(text-recognition-korean)을 앱 안에 넣어
 * 인터넷도, 유료 API 키도 없이 폰에서 바로 읽는다.
 *
 *   (JS) window.Capacitor.Plugins.ShiftOcr.recognize({ image: base64, id, rotate, max })
 *        → { ok, width, height, tokens: [{ t, l, tp, r, b }] }
 *   (JS) window.Capacitor.Plugins.ShiftOcr.crop({ id, rects: [{x,y,w,h}], targetH, mode })
 *        → { ok, cells: ['주','야',''], sigs: [base64…], inkRB: [int…], inkGB: [int…] }
 *
 * v1.4.0 은 칸을 그대로(표 선까지) 잘라 회색조·대비만 걸었다. 그런데 이 근무표의
 * 비(비번)·연(연차)는 **어두운 회색 음영 위에 빨간 글씨**로 인쇄되어 있어서,
 * 흑백 밝기로 바꾸면 빨간 글씨가 회색 배경과 비슷해져 사라진다(그래서 ? 또는 휴).
 *
 * v1.4.1 은 칸마다 이렇게 처리한다.
 *   1) 표 선이 들어오지 않게 칸 안쪽으로 11~15% 들어가 자른다.
 *   2) 잉크 지도(ink map)를 만든다 — 밝기(min(R,G,B))만으로는 빨간 글씨가 약하므로
 *      국소 배경보다 얼마나 어두운가 + 얼마나 색이 진한가(chroma)를 더한다.
 *   3) 테두리에 닿은 성분(표 선·음영 경계)을 버리고 가운데 글자 성분만 남긴다.
 *   4) 글자 상자에 맞춰 타이트하게 자르고, 사방에 흰 여백을 두고 3~5배 키운다.
 *      (ML Kit 은 글자 주위 여백이 있어야 경계를 잘 잡는다)
 *   5) 같은 칸의 16×16 모양 서명(sig)과 잉크 색(R-B, G-B)도 함께 돌려준다.
 *      JS 는 이 서명으로 "이 표 안에서 모양이 같은 칸"끼리 묶어, 잘 읽힌 칸의
 *      글자를 못 읽은 칸에 채운다(비/휴 오인식 보정).
 *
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

    /** 모양 서명 한 변 (16×16 = 256바이트 → base64) */
    private static final int SIG = 16;

    /** 한국어 인식기 옵션 — ML Kit 16.0.1 은 Builder 로 만든다 */
    private static KoreanTextRecognizerOptions koreanOptions() {
        return new KoreanTextRecognizerOptions.Builder().build();
    }

    @PluginMethod
    public void ping(PluginCall call) {
        call.resolve(new JSObject().put("native", true).put("engine", "mlkit-korean").put("v", "1.4.1"));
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
        int targetH = call.getInt("targetH", 96);
        String mode = call.getString("mode", "auto");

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
        final JSArray sigs = new JSArray();
        final JSArray inkRB = new JSArray();
        final JSArray inkGB = new JSArray();
        final int glyphH = Math.max(48, targetH);
        recognizeCell(call, recognizer, bitmap, cropped, 0, out, sigs, inkRB, inkGB,
            glyphH, "strong".equals(mode));
    }

    private void recognizeCell(
        final PluginCall call,
        final TextRecognizer recognizer,
        final Bitmap bitmap,
        final List<Rect> rects,
        final int idx,
        final JSArray out,
        final JSArray sigs,
        final JSArray inkRB,
        final JSArray inkGB,
        final int targetH,
        final boolean strong
    ) {
        if (idx >= rects.size()) {
            try {
                recognizer.close();
            } catch (Throwable ignored) {
            }
            JSObject res = new JSObject();
            res.put("ok", true);
            res.put("cells", out);
            res.put("sigs", sigs);
            res.put("inkRB", inkRB);
            res.put("inkGB", inkGB);
            res.put("version", "1.4.1");
            call.resolve(res);
            return;
        }

        CellPrep prep = prepareCell(bitmap, rects.get(idx), targetH, strong);
        sigs.put(prep == null ? "" : prep.sig);
        inkRB.put(String.valueOf(prep == null ? 0 : prep.rb));
        inkGB.put(String.valueOf(prep == null ? 0 : prep.gb));

        if (prep == null || prep.image == null) {
            out.put("");
            recognizeCell(call, recognizer, bitmap, rects, idx + 1, out, sigs, inkRB, inkGB, targetH, strong);
            return;
        }

        final CellPrep ready = prep;
        recognizer
            .process(InputImage.fromBitmap(ready.image, 0))
            .addOnSuccessListener(
                new OnSuccessListener<Text>() {
                    @Override
                    public void onSuccess(Text text) {
                        String s = text == null ? "" : text.getText();
                        s = s == null ? "" : s.replace("\n", " ").trim();
                        out.put(s);
                        if (ready.image != null && !ready.image.isRecycled()) ready.image.recycle();
                        recognizeCell(call, recognizer, bitmap, rects, idx + 1, out, sigs, inkRB, inkGB, targetH, strong);
                    }
                }
            )
            .addOnFailureListener(
                new OnFailureListener() {
                    @Override
                    public void onFailure(Exception e) {
                        out.put("");
                        if (ready.image != null && !ready.image.isRecycled()) ready.image.recycle();
                        recognizeCell(call, recognizer, bitmap, rects, idx + 1, out, sigs, inkRB, inkGB, targetH, strong);
                    }
                }
            );
    }

    /* ---------- 칸 하나 전처리 결과 ---------- */
    private static final class CellPrep {
        Bitmap image;      // ML Kit 에 넘길 흰 바탕·검은 글씨
        String sig;        // 16×16 모양 서명 (base64, 0=검정 … 255=흰색)
        int rb;            // 남은 잉크의 평균 R−B (빨간 글씨면 큼)
        int gb;            // 남은 잉크의 평균 G−B
    }

    /**
     * 칸 하나를 "흰 바탕에 또렷한 한 글자"로 만든다.
     *
     * 1) 칸 안쪽으로 들어가 자르고(표 선 제거)
     * 2) 잉크 지도 v = (국소 배경 − min(R,G,B)) + gain·(chroma−3)
     * 3) 테두리에 닿은 성분·작은 잡음 제거 (연결 요소)
     * 4) 글자 상자로 타이트 크롭 → 흰 여백 → 확대
     */
    private CellPrep prepareCell(Bitmap src, Rect rect, int glyphH, boolean strong) {
        if (src == null || rect == null) return null;

        double inset = strong ? 0.15 : 0.11;
        double gain = strong ? 1.85 : 0.70;
        double tkeep = strong ? 0.32 : 0.45;

        int ix = (int) Math.round(rect.width() * inset);
        int iy = (int) Math.round(rect.height() * inset);
        int left = rect.left + ix;
        int top = rect.top + iy;
        int right = rect.right - ix;
        int bottom = rect.bottom - iy;
        if (left < 0) left = 0;
        if (top < 0) top = 0;
        if (right > src.getWidth()) right = src.getWidth();
        if (bottom > src.getHeight()) bottom = src.getHeight();
        int w = right - left;
        int h = bottom - top;
        if (w < 6 || h < 6) return null;

        int[] px = new int[w * h];
        try {
            src.getPixels(px, 0, w, left, top, w, h);
        } catch (Throwable t) {
            return null;
        }

        final int n = w * h;
        int[] mn = new int[n];
        int[] chr = new int[n];
        int[] rr = new int[n];
        int[] gg = new int[n];
        int[] bb = new int[n];
        for (int i = 0; i < n; i++) {
            int p = px[i];
            int R = (p >> 16) & 0xff;
            int G = (p >> 8) & 0xff;
            int B = p & 0xff;
            rr[i] = R;
            gg[i] = G;
            bb[i] = B;
            int lo = R < G ? R : G;
            if (B < lo) lo = B;
            int hi = R > G ? R : G;
            if (B > hi) hi = B;
            mn[i] = lo;
            chr[i] = hi - lo;
        }

        // 국소 배경 — 주변에서 가장 밝은 값 (음영진 칸에서도 배경을 알아낸다)
        int radius = Math.min(7, Math.max(2, Math.min(w, h) / 5));
        int[] bg = maxFilter(mn, w, h, radius);

        float[] v = new float[n];
        float vmax = 0f;
        for (int i = 0; i < n; i++) {
            float val = (bg[i] - mn[i]);
            if (val < 0f) val = 0f;
            int cExtra = chr[i] - 3;
            if (cExtra > 0) val += (float) gain * (float) cExtra;
            v[i] = val;
            if (val > vmax) vmax = val;
        }
        if (vmax < 6f) return null;

        boolean[] mask = new boolean[n];
        float thr = vmax * (float) tkeep;
        for (int i = 0; i < n; i++) mask[i] = v[i] >= thr;

        boolean[] keep = keepInk(mask, w, h);
        int bx0 = w, by0 = h, bx1 = -1, by1 = -1;
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                if (!keep[y * w + x]) continue;
                if (x < bx0) bx0 = x;
                if (x > bx1) bx1 = x;
                if (y < by0) by0 = y;
                if (y > by1) by1 = y;
            }
        }
        if (bx1 < bx0 || by1 < by0) return null;

        int gw = bx1 - bx0 + 1;
        int gh = by1 - by0 + 1;

        // 글자 그림 — 흰 바탕(255), 잉크는 진하게
        int[] gray = new int[gw * gh];
        long sumRB = 0, sumGB = 0;
        int inkCount = 0;
        for (int y = 0; y < gh; y++) {
            for (int x = 0; x < gw; x++) {
                int si = (y + by0) * w + (x + bx0);
                float val = v[si];
                if (val > 255f) val = 255f;
                int g = (int) (255f - val);
                if (g < 0) g = 0;
                gray[y * gw + x] = 0xFF000000 | (g << 16) | (g << 8) | g;
                if (keep[si]) {
                    sumRB += (rr[si] - bb[si]);
                    sumGB += (gg[si] - bb[si]);
                    inkCount++;
                }
            }
        }

        CellPrep res = new CellPrep();
        res.rb = inkCount > 0 ? (int) Math.round((double) sumRB / inkCount) : 0;
        res.gb = inkCount > 0 ? (int) Math.round((double) sumGB / inkCount) : 0;

        // 16×16 모양 서명은 글자 그림을 그대로 줄여서 만든다
        try {
            Bitmap glyph = Bitmap.createBitmap(gray, gw, gh, Bitmap.Config.ARGB_8888);
            res.sig = signatureOf(glyph);
            int pad = Math.max(8, (int) Math.round(gh * 0.30));
            int cw = gw + pad * 2;
            int ch = gh + pad * 2;
            Bitmap canvas = Bitmap.createBitmap(cw, ch, Bitmap.Config.ARGB_8888);
            Canvas c = new Canvas(canvas);
            c.drawColor(0xFFFFFFFF);
            Paint p = new Paint(Paint.FILTER_BITMAP_FLAG);
            c.drawBitmap(glyph, pad, pad, p);
            if (!glyph.isRecycled()) glyph.recycle();

            float k = (float) glyphH / (float) ch;   // 글자 높이가 glyphH/1.6 쯤 되게
            int tw = Math.max(1, Math.round(cw * k));
            int th = Math.max(1, Math.round(ch * k));
            Bitmap scaled = Bitmap.createScaledBitmap(canvas, tw, th, true);
            if (scaled != canvas && !canvas.isRecycled()) canvas.recycle();
            res.image = scaled;
        } catch (Throwable t) {
            res.image = null;
        }
        return res;
    }

    /** 가로·세로 두 번 훑는 최대값 필터 (창 안에서 가장 밝은 배경) */
    private int[] maxFilter(int[] src, int w, int h, int r) {
        int[] tmp = new int[w * h];
        int[] out = new int[w * h];
        for (int y = 0; y < h; y++) {
            for (int x = 0; x < w; x++) {
                int m = 0;
                int x0 = x - r < 0 ? 0 : x - r;
                int x1 = x + r >= w ? w - 1 : x + r;
                for (int xx = x0; xx <= x1; xx++) {
                    int val = src[y * w + xx];
                    if (val > m) m = val;
                }
                tmp[y * w + x] = m;
            }
        }
        for (int y = 0; y < h; y++) {
            int y0 = y - r < 0 ? 0 : y - r;
            int y1 = y + r >= h ? h - 1 : y + r;
            for (int x = 0; x < w; x++) {
                int m = 0;
                for (int yy = y0; yy <= y1; yy++) {
                    int val = tmp[yy * w + x];
                    if (val > m) m = val;
                }
                out[y * w + x] = m;
            }
        }
        return out;
    }

    /**
     * 테두리에 닿은 성분(표 선·음영 경계)을 떼어 낸다.
     * 남는 것이 거의 없으면 원래 마스크를 그대로 쓴다.
     */
    private boolean[] keepInk(boolean[] mask, int w, int h) {
        int n = w * h;
        int[] lab = new int[n];
        int[] stack = new int[n];
        int[] sizes = new int[n + 1];
        boolean[] touch = new boolean[n + 1];
        int labels = 0;
        for (int i = 0; i < n; i++) {
            if (!mask[i] || lab[i] != 0) continue;
            int id = ++labels;
            int sp = 0;
            stack[sp++] = i;
            lab[i] = id;
            int size = 0;
            boolean border = false;
            while (sp > 0) {
                int cur = stack[--sp];
                size++;
                int cx = cur % w;
                int cy = cur / w;
                if (cx == 0 || cy == 0 || cx == w - 1 || cy == h - 1) border = true;
                if (cx > 0) {
                    int nb = cur - 1;
                    if (mask[nb] && lab[nb] == 0) { lab[nb] = id; stack[sp++] = nb; }
                }
                if (cx < w - 1) {
                    int nb = cur + 1;
                    if (mask[nb] && lab[nb] == 0) { lab[nb] = id; stack[sp++] = nb; }
                }
                if (cy > 0) {
                    int nb = cur - w;
                    if (mask[nb] && lab[nb] == 0) { lab[nb] = id; stack[sp++] = nb; }
                }
                if (cy < h - 1) {
                    int nb = cur + w;
                    if (mask[nb] && lab[nb] == 0) { lab[nb] = id; stack[sp++] = nb; }
                }
            }
            sizes[id] = size;
            touch[id] = border;
        }

        boolean[] keep = new boolean[n];
        int kept = 0;
        for (int i = 0; i < n; i++) {
            int id = lab[i];
            if (id > 0 && !touch[id]) {
                keep[i] = true;
                kept++;
            }
        }
        if (kept < 12) {
            System.arraycopy(mask, 0, keep, 0, n);
        }
        return keep;
    }

    /** 글자를 16×16 으로 줄여 평균 밝기 서명을 만든다 (JS 가 상관계수로 비교) */
    private String signatureOf(Bitmap glyph) {
        if (glyph == null || glyph.isRecycled()) return "";
        Bitmap small = null;
        try {
            small = Bitmap.createScaledBitmap(glyph, SIG, SIG, true);
            int[] sp = new int[SIG * SIG];
            small.getPixels(sp, 0, SIG, 0, 0, SIG, SIG);
            byte[] out = new byte[SIG * SIG];
            for (int i = 0; i < SIG * SIG; i++) {
                int g = sp[i] & 0xff;
                if (g < 0) g = 0;
                if (g > 255) g = 255;
                out[i] = (byte) g;
            }
            return Base64.encodeToString(out, Base64.NO_WRAP);
        } catch (Throwable t) {
            return "";
        } finally {
            if (small != null && small != glyph && !small.isRecycled()) small.recycle();
        }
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
}
