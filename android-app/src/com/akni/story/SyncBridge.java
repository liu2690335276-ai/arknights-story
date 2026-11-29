package com.akni.story;

import android.util.Base64;
import android.webkit.JavascriptInterface;

import org.json.JSONObject;

import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;

/**
 * WebDAV 传输桥：给离线站点提供真正不受 CORS 限制的 GET / PUT。
 *
 * 页面运行在虚拟源 https://akni.local，浏览器 fetch 直接访问网盘会被同源策略拦掉，
 * 所以同步请求统一从这里发。方法由 JS 同步调用（运行在 WebView 的 JavaBridge 线程，
 * 不占用 UI 线程），返回 JSON：{"status":200,"text":"..."} 或 {"err":"..."}。
 *
 * 凭据只在调用时传入，不落盘、不写日志。
 */
public class SyncBridge {

    private static final int CONNECT_TIMEOUT = 15000;
    private static final int READ_TIMEOUT = 45000;

    @JavascriptInterface
    public String request(String method, String url, String user, String pass, String body) {
        String m = method == null ? "GET" : method.toUpperCase();
        String target = url;
        String payload = body == null ? "" : body;
        try {
            for (int hop = 0; hop < 4; hop++) {
                HttpURLConnection c = open(target, m, user, pass, payload);
                int st = c.getResponseCode();
                if ((st == 301 || st == 302 || st == 307 || st == 308) && hop < 3) {
                    String loc = c.getHeaderField("Location");
                    c.disconnect();
                    if (loc == null || loc.isEmpty()) break;
                    target = new URL(new URL(target), loc).toString();
                    continue;
                }
                InputStream is = st >= 400 ? c.getErrorStream() : c.getInputStream();
                String text = is == null ? "" : read(is);
                c.disconnect();
                JSONObject o = new JSONObject();
                o.put("status", st);
                o.put("text", text);
                return o.toString();
            }
            JSONObject o = new JSONObject();
            o.put("status", 0);
            o.put("text", "");
            o.put("err", "重定向次数过多");
            return o.toString();
        } catch (Exception e) {
            try {
                JSONObject o = new JSONObject();
                o.put("status", 0);
                o.put("text", "");
                o.put("err", friendly(e));
                return o.toString();
            } catch (Exception ignored) {
                return "{\"status\":0,\"text\":\"\",\"err\":\"request failed\"}";
            }
        }
    }

    private HttpURLConnection open(String url, String method, String user, String pass, String body)
            throws IOException {
        HttpURLConnection c = (HttpURLConnection) new URL(url).openConnection();
        c.setRequestMethod(method);
        c.setConnectTimeout(CONNECT_TIMEOUT);
        c.setReadTimeout(READ_TIMEOUT);
        c.setInstanceFollowRedirects(false);
        c.setUseCaches(false);
        c.setRequestProperty("Content-Type", "application/json; charset=utf-8");
        c.setRequestProperty("Accept", "application/json, text/plain, */*");
        if ((user != null && !user.isEmpty()) || (pass != null && !pass.isEmpty())) {
            String token = (user == null ? "" : user) + ":" + (pass == null ? "" : pass);
            c.setRequestProperty("Authorization",
                    "Basic " + Base64.encodeToString(token.getBytes("UTF-8"), Base64.NO_WRAP));
        }
        if ("PUT".equals(method) || "POST".equals(method)) {
            byte[] data = body.getBytes("UTF-8");
            c.setDoOutput(true);
            c.setFixedLengthStreamingMode(data.length);
            OutputStream os = c.getOutputStream();
            os.write(data);
            os.flush();
            os.close();
        }
        return c;
    }

    private static String read(InputStream is) throws IOException {
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        byte[] buf = new byte[8192];
        int n;
        while ((n = is.read(buf)) > 0) bo.write(buf, 0, n);
        is.close();
        return new String(bo.toByteArray(), "UTF-8");
    }

    private static String friendly(Exception e) {
        String s = e.getClass().getSimpleName();
        String msg = e.getMessage() == null ? "" : e.getMessage();
        if (msg.length() > 120) msg = msg.substring(0, 120);
        return msg.isEmpty() ? s : s + ": " + msg;
    }
}
