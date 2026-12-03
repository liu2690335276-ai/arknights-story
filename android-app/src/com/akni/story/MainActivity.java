package com.akni.story;

import android.app.Activity;
import android.content.Intent;
import android.content.res.Configuration;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;

import java.io.ByteArrayInputStream;
import java.io.File;
import java.io.IOException;
import java.io.InputStream;
import java.io.UnsupportedEncodingException;
import java.net.URLDecoder;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;

/**
 * Offline reader for the Arknights story archive.
 *
 * All pages live in assets/site/ and are served to the WebView through a virtual
 * https origin (https://akni.local/...) so that relative links, anchors, localStorage
 * and CSS behave exactly like a normal website.
 */
public class MainActivity extends Activity {

    private static final String HOST = "akni.local";
    private static final String START_URL = "https://" + HOST + "/index.html";

    /** 触摸链接时预取目标页：跳转几乎零等待（配合 WebView 缓存）。 */
    private static final String PREFETCH_JS =
            "(function(){if(window.__akniPref)return;window.__akniPref=1;var seen={};"
            + "function pre(h){if(!h||/^(#|[a-z][a-z0-9+.-]*:)/i.test(h))return;"
            + "var u=h.split('#')[0];if(!u||seen[u])return;seen[u]=1;"
            + "var l=document.createElement('link');l.rel='prefetch';l.href=u;"
            + "document.head.appendChild(l);}"
            + "document.addEventListener('pointerdown',function(e){var t=e.target;"
            + "while(t&&t.tagName!=='A'){t=t.parentNode;}"
            + "if(t&&t.getAttribute&&t.getAttribute('href'))pre(t.getAttribute('href'));},true);})();";

    /** 文本资源的内存缓存上限（只缓存 html/css/js 这类文本） */
    private static final int MEM_CAP = 24 * 1024 * 1024;

    /** target="_blank" (PRTS external links) would be swallowed by the WebView. */
    private static final String FIX_BLANK_JS =
            "(function(){if(window.__akniBlankFix)return;window.__akniBlankFix=1;"
            + "document.addEventListener('click',function(e){var t=e.target;"
            + "while(t&&t.tagName!=='A'){t=t.parentNode;}"
            + "if(t&&t.getAttribute('target')==='_blank'){t.setAttribute('target','_self');}},true);})();";

    private WebView web;
    private View splash;
    private ZipFile apkZip;

    /** 文本资源的内存缓存：返回上一页时不必再从 APK 解压、重新解析。 */
    private final java.util.LinkedHashMap<String, byte[]> memCache =
            new java.util.LinkedHashMap<String, byte[]>(128, 0.75f, true);
    private long memBytes = 0;

    /** 最近一次拿到的系统栏 / 刘海安全区（物理像素），页面加载完成后要回灌一次。 */
    private int insTop, insBottom, insLeft, insRight;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);

        // The site is stored inside this APK. Opening our own APK as a zip gives us
        // random access with correct UTF-8 entry names (assets include Chinese paths).
        try {
            apkZip = new ZipFile(new File(getApplicationInfo().sourceDir));
        } catch (IOException e) {
            apkZip = null;
        }

        int dark = Color.parseColor("#14161a");
        applyEdgeToEdge(dark);

        FrameLayout root = new FrameLayout(this);
        root.setBackgroundColor(dark);

        web = new WebView(this);
        web.setBackgroundColor(isNightMode() ? Color.parseColor("#1b1a18") : Color.parseColor("#faf8f4"));
        web.setOverScrollMode(View.OVER_SCROLL_NEVER);
        web.setVerticalScrollBarEnabled(false);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportZoom(false);
        s.setBuiltInZoomControls(false);
        s.setDisplayZoomControls(false);
        s.setLoadWithOverviewMode(true);
        s.setUseWideViewPort(true);
        s.setTextZoom(100);
        s.setDefaultTextEncodingName("utf-8");
        s.setMediaPlaybackRequiresUserGesture(true);
        // 站点全部来自安装包内，缓存内容只会在 App 升级后变化（升级时清一次）
        s.setCacheMode(WebSettings.LOAD_DEFAULT);
        if (android.os.Build.VERSION.SDK_INT >= 26) {
            s.setSafeBrowsingEnabled(false);
        }

        web.addJavascriptInterface(new SyncBridge(), "AndroidSync");
        web.setWebViewClient(new LocalClient());
        web.setWebChromeClient(new WebChromeClient());

        root.addView(web, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        splash = buildSplash();
        root.addView(splash, new FrameLayout.LayoutParams(
                ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));

        setContentView(root);
        installInsetsListener();

        clearCacheOnVersionChange();

        if (state != null && web.restoreState(state) != null) {
            // restored page: make sure the splash never sticks
            web.postDelayed(new Runnable() {
                @Override public void run() {
                    hideSplash();
                }
            }, 600);
        } else {
            web.loadUrl(START_URL);
        }
    }

    /** 全屏（edge-to-edge）：内容铺到状态栏与导航栏之下，安全区靠 CSS 变量补。 */
    private void applyEdgeToEdge(int dark) {
        if (Build.VERSION.SDK_INT >= 21) {
            getWindow().getDecorView().setSystemUiVisibility(
                    View.SYSTEM_UI_FLAG_LAYOUT_STABLE
                            | View.SYSTEM_UI_FLAG_LAYOUT_FULLSCREEN
                            | View.SYSTEM_UI_FLAG_LAYOUT_HIDE_NAVIGATION);
            getWindow().setStatusBarColor(Color.TRANSPARENT);
            getWindow().setNavigationBarColor(Color.TRANSPARENT);
        } else {
            getWindow().setStatusBarColor(dark);
            getWindow().setNavigationBarColor(dark);
        }
        if (Build.VERSION.SDK_INT >= 28) {
            android.view.WindowManager.LayoutParams lp = getWindow().getAttributes();
            lp.layoutInDisplayCutoutMode =
                    android.view.WindowManager.LayoutParams.LAYOUT_IN_DISPLAY_CUTOUT_MODE_SHORT_EDGES;
            getWindow().setAttributes(lp);
        }
    }

    private void installInsetsListener() {
        web.setOnApplyWindowInsetsListener(new View.OnApplyWindowInsetsListener() {
            @Override
            public WindowInsets onApplyWindowInsets(View v, WindowInsets ins) {
                insTop = ins.getSystemWindowInsetTop();
                insBottom = ins.getSystemWindowInsetBottom();
                insLeft = ins.getSystemWindowInsetLeft();
                insRight = ins.getSystemWindowInsetRight();
                pushInsets();
                if (Build.VERSION.SDK_INT >= 30) {
                    // 让 WebView 不再自己加内边距，统一由页面 CSS 处理
                    return ins;
                }
                return ins.consumeSystemWindowInsets();
            }
        });
    }

    /** 把安全区（物理像素 → CSS px）写进页面，供 --sat/--sab/--sal/--sar 使用。 */
    private void pushInsets() {
        if (web == null) return;
        float d = getResources().getDisplayMetrics().density;
        if (d <= 0f) d = 1f;
        String js = "(function(){var r=document.documentElement;if(!r)return;"
                + "r.style.setProperty('--sat','" + Math.round(insTop / d) + "px');"
                + "r.style.setProperty('--sab','" + Math.round(insBottom / d) + "px');"
                + "r.style.setProperty('--sal','" + Math.round(insLeft / d) + "px');"
                + "r.style.setProperty('--sar','" + Math.round(insRight / d) + "px');})();";
        web.evaluateJavascript(js, null);
    }

    @Override
    public void onConfigurationChanged(Configuration cfg) {
        super.onConfigurationChanged(cfg);
        // 旋转 / 分屏 / 折叠屏展开后重新取一次安全区
        applyEdgeToEdge(Color.parseColor("#14161a"));
        if (web != null) {
            web.requestApplyInsets();
            web.postDelayed(new Runnable() {
                @Override public void run() {
                    web.requestApplyInsets();
                    pushInsets();
                }
            }, 260);
        }
    }

    private boolean isNightMode() {
        int mode = getResources().getConfiguration().uiMode & Configuration.UI_MODE_NIGHT_MASK;
        return mode == Configuration.UI_MODE_NIGHT_YES;
    }

    private View buildSplash() {
        LinearLayout box = new LinearLayout(this);
        box.setOrientation(LinearLayout.VERTICAL);
        box.setGravity(Gravity.CENTER);
        box.setBackgroundColor(Color.parseColor("#14161a"));

        TextView title = new TextView(this);
        title.setText("明日方舟 · 剧情全集");
        title.setTextColor(Color.parseColor("#ddd8d0"));
        title.setTextSize(20);
        title.setGravity(Gravity.CENTER);
        box.addView(title);

        TextView sub = new TextView(this);
        sub.setText("离线阅读版");
        sub.setTextColor(Color.parseColor("#8d867c"));
        sub.setTextSize(13);
        sub.setGravity(Gravity.CENTER);
        LinearLayout.LayoutParams sp = new LinearLayout.LayoutParams(
                ViewGroup.LayoutParams.WRAP_CONTENT, ViewGroup.LayoutParams.WRAP_CONTENT);
        sp.topMargin = dp(8);
        box.addView(sub, sp);

        ProgressBar bar = new ProgressBar(this);
        LinearLayout.LayoutParams bp = new LinearLayout.LayoutParams(dp(36), dp(36));
        bp.topMargin = dp(28);
        box.addView(bar, bp);
        return box;
    }

    private int dp(int v) {
        return Math.round(v * getResources().getDisplayMetrics().density);
    }

    private void hideSplash() {
        if (splash == null || splash.getVisibility() != View.VISIBLE) return;
        splash.animate().alpha(0f).setDuration(260).withEndAction(new Runnable() {
            @Override public void run() {
                if (splash != null) splash.setVisibility(View.GONE);
            }
        }).start();
    }

    private final class LocalClient extends WebViewClient {

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
            Uri u = request.getUrl();
            String scheme = u.getScheme() == null ? "" : u.getScheme().toLowerCase(Locale.ROOT);
            if (HOST.equals(u.getHost())) return false;
            if (scheme.equals("http") || scheme.equals("https") || scheme.equals("mailto")) {
                try {
                    startActivity(new Intent(Intent.ACTION_VIEW, u));
                } catch (Exception ignored) {
                }
                return true;
            }
            return true;
        }

        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
            Uri u = request.getUrl();
            if (!HOST.equals(u.getHost())) return null;

            String path;
            try {
                String encoded = u.getEncodedPath();
                path = URLDecoder.decode(encoded == null ? "/" : encoded.replace("+", "%2B"), "UTF-8");
            } catch (UnsupportedEncodingException e) {
                path = u.getPath();
            }
            if (path == null || path.isEmpty()) path = "/index.html";
            if (path.endsWith("/")) path += "index.html";
            if (path.contains("..")) return notFound(path);

            String asset = "site" + path;
            String mime = mimeOf(path);
            InputStream in = null;
            if (apkZip != null) {
                ZipEntry entry = apkZip.getEntry("assets/" + asset);
                if (entry != null && !entry.isDirectory()) {
                    try {
                        in = apkZip.getInputStream(entry);
                    } catch (IOException e) {
                        in = null;
                    }
                }
            }
            if (in == null) {
                try {
                    in = getAssets().open(asset);
                } catch (Exception e) {
                    return notFound(path);
                }
            }
            boolean text = mime.startsWith("text/") || mime.contains("javascript")
                    || mime.contains("json") || mime.contains("svg");
            Map<String, String> headers = new HashMap<>();
            headers.put("Cache-Control", "public, max-age=31536000, immutable");
            headers.put("Access-Control-Allow-Origin", "*");
            if (text) {
                byte[] data = memGet(asset);
                if (data == null) {
                    try {
                        data = readAll(in);
                        memPut(asset, data);
                    } catch (IOException e) {
                        data = null;
                    } finally {
                        try { in.close(); } catch (IOException ignored) { }
                    }
                }
                if (data == null) return notFound(path);
                headers.put("Content-Length", String.valueOf(data.length));
                return new WebResourceResponse(mime, "utf-8", 200, "OK", headers,
                        new ByteArrayInputStream(data));
            }
            return new WebResourceResponse(mime, null, 200, "OK", headers, in);
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            view.evaluateJavascript(FIX_BLANK_JS, null);
            view.evaluateJavascript(PREFETCH_JS, null);
            pushInsets();
            hideSplash();
        }

        @Override
        public void onReceivedError(WebView view, int errorCode, String description, String failingUrl) {
            hideSplash();
        }

        @Override
        public void onReceivedError(WebView view, WebResourceRequest request, android.webkit.WebResourceError error) {
            if (request != null && request.isForMainFrame()) {
                showLoadError();
            }
        }
    }

    private void showLoadError() {
        hideSplash();
        if (web == null) return;
        String html = "<!doctype html><meta charset=utf-8>"
                + "<meta name=viewport content='width=device-width,initial-scale=1'>"
                + "<style>body{background:#1b1a18;color:#ddd8d0;font:16px/1.8 system-ui,sans-serif;"
                + "padding:2.5rem 1.4rem;text-align:center;line-height:1.9}"
                + "a{color:#e2705a;font-size:1.05rem}</style>"
                + "<h2>页面加载失败</h2>"
                + "<p>如果一直白屏，请到系统设置 / 应用商店把「Android System WebView」更新到最新版，然后再试。</p>"
                + "<p><a href='https://" + HOST + "/index.html'>重新打开目录</a></p>";
        web.loadDataWithBaseURL(null, html, "text/html", "utf-8", null);
    }

    private WebResourceResponse notFound(String path) {
        String html = "<!doctype html><meta charset=utf-8>"
                + "<meta name=viewport content='width=device-width,initial-scale=1'>"
                + "<style>body{background:#1b1a18;color:#ddd8d0;font:16px/1.8 system-ui,sans-serif;"
                + "padding:2rem 1.2rem}a{color:#e2705a}</style>"
                + "<h2>页面不在安装包里</h2><p>" + path.replace("<", "&lt;") + "</p>"
                + "<p><a href='/index.html'>返回目录</a></p>";
        byte[] data;
        try {
            data = html.getBytes("UTF-8");
        } catch (UnsupportedEncodingException e) {
            data = html.getBytes();
        }
        return new WebResourceResponse("text/html", "utf-8", 404, "Not Found",
                new HashMap<String, String>(), new ByteArrayInputStream(data));
    }

    private void clearCacheOnVersionChange() {
        int vc = 0;
        try {
            vc = getPackageManager().getPackageInfo(getPackageName(), 0).versionCode;
        } catch (Exception ignored) {
        }
        android.content.SharedPreferences sp = getSharedPreferences("akni_cache", MODE_PRIVATE);
        if (sp.getInt("ver", -1) != vc) {
            if (web != null) web.clearCache(true);
            sp.edit().putInt("ver", vc).apply();
        }
    }

    private byte[] memGet(String key) {
        synchronized (memCache) {
            return memCache.get(key);
        }
    }

    private void memPut(String key, byte[] data) {
        if (data == null || data.length == 0 || data.length > 2 * 1024 * 1024) return;
        synchronized (memCache) {
            if (memCache.containsKey(key)) return;
            memCache.put(key, data);
            memBytes += data.length;
            java.util.Iterator<Map.Entry<String, byte[]>> it = memCache.entrySet().iterator();
            while (memBytes > MEM_CAP && it.hasNext()) {
                Map.Entry<String, byte[]> e = it.next();
                memBytes -= e.getValue().length;
                it.remove();
            }
        }
    }

    private static byte[] readAll(InputStream in) throws IOException {
        java.io.ByteArrayOutputStream bos = new java.io.ByteArrayOutputStream(16384);
        byte[] buf = new byte[16384];
        int n;
        while ((n = in.read(buf)) > 0) bos.write(buf, 0, n);
        return bos.toByteArray();
    }

    private static String mimeOf(String path) {
        int dot = path.lastIndexOf('.');
        String ext = dot < 0 ? "" : path.substring(dot + 1).toLowerCase(Locale.ROOT);
        switch (ext) {
            case "html":
            case "htm": return "text/html";
            case "css": return "text/css";
            case "js": return "application/javascript";
            case "json": return "application/json";
            case "txt": return "text/plain";
            case "svg": return "image/svg+xml";
            case "webp": return "image/webp";
            case "png": return "image/png";
            case "jpg":
            case "jpeg": return "image/jpeg";
            case "gif": return "image/gif";
            case "ico": return "image/x-icon";
            case "woff2": return "font/woff2";
            case "woff": return "font/woff";
            case "ttf": return "font/ttf";
            case "mp3": return "audio/mpeg";
            case "m4a": return "audio/mp4";
            case "mp4": return "video/mp4";
            default: return "application/octet-stream";
        }
    }

    @Override
    public void onBackPressed() {
        if (web != null && web.canGoBack()) {
            web.goBack();
        } else {
            super.onBackPressed();
        }
    }

    @Override
    protected void onSaveInstanceState(Bundle outState) {
        super.onSaveInstanceState(outState);
        if (web != null) web.saveState(outState);
    }

    @Override
    protected void onPause() {
        if (web != null) web.onPause();
        super.onPause();
    }

    @Override
    protected void onResume() {
        super.onResume();
        if (web != null) web.onResume();
    }

    @Override
    protected void onDestroy() {
        if (web != null) {
            web.setWebChromeClient(null);
            web.destroy();
            web = null;
        }
        if (apkZip != null) {
            try {
                apkZip.close();
            } catch (IOException ignored) {
            }
            apkZip = null;
        }
        super.onDestroy();
    }
}
