package app.takeone;

import android.Manifest;
import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ClipData;
import android.content.ClipboardManager;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.graphics.Bitmap;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.View;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.PermissionRequest;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.window.OnBackInvokedDispatcher;

import java.io.IOException;
import java.io.InputStream;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.ArrayList;
import java.util.HashMap;
import java.util.List;
import java.util.Map;

/**
 * Take One for Android: the same page as the desktop app, served from inside the app, with its engine running in the
 * page. This class only serves the files, passes camera and microphone permission through, and lends the page the
 * clipboard, file saving and the browser. The app has no internet permission.
 */
public class MainActivity extends Activity {
    static final String HOST = "appassets.androidplatform.net";
    static final String HOME = "https://" + HOST + "/index.html";
    static final int ASK = 1, SAVE = 2;

    WebView web;
    FrameLayout root;
    String test;
    PermissionRequest pending;
    String saving;

    @Override
    protected void onCreate(Bundle state) {
        super.onCreate(state);
        boolean debuggable = (getApplicationInfo().flags & ApplicationInfo.FLAG_DEBUGGABLE) != 0;
        if (debuggable) WebView.setWebContentsDebuggingEnabled(true);
        // Debug builds only: `adb shell am start -n app.takeone/.MainActivity --es test auto.js` runs a test script
        // from static/_t/ (a synthetic camera and microphone), which only debug builds contain.
        String script = debuggable ? getIntent().getStringExtra("test") : null;
        test = script != null && script.matches("[a-z0-9_-]+[.]js") ? script : null;
        web = new WebView(this);
        web.setBackgroundColor(getColor(R.color.paper));
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setSupportMultipleWindows(false);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);
        web.addJavascriptInterface(new Bridge(), "TakeOneAndroid");
        web.setWebViewClient(new Client());
        web.setWebChromeClient(new Chrome());
        root = new FrameLayout(this);
        root.setBackgroundColor(getColor(R.color.paper));
        root.addView(web);
        root.setOnApplyWindowInsetsListener((v, insets) -> {  // Android 15 and later draw behind the bars; a WebView ignores its own padding
            int l, t, r, b;
            if (Build.VERSION.SDK_INT >= 30) {
                android.graphics.Insets i = insets.getInsets(WindowInsets.Type.systemBars() | WindowInsets.Type.displayCutout() | WindowInsets.Type.ime());
                l = i.left; t = i.top; r = i.right; b = i.bottom;
            } else {
                l = insets.getSystemWindowInsetLeft(); t = insets.getSystemWindowInsetTop();
                r = insets.getSystemWindowInsetRight(); b = insets.getSystemWindowInsetBottom();
            }
            v.setPadding(l, t, r, b);
            return Build.VERSION.SDK_INT >= 30 ? WindowInsets.CONSUMED : insets.consumeSystemWindowInsets();
        });
        setContentView(root);
        if (Build.VERSION.SDK_INT >= 33) {
            getOnBackInvokedDispatcher().registerOnBackInvokedCallback(OnBackInvokedDispatcher.PRIORITY_DEFAULT, this::back);
        }
        if (state == null || web.restoreState(state) == null) web.loadUrl(HOME);
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    /** Back leaves the recording room, the camera step or a result, as the page's own Leave, Back and Take One buttons do. */
    void back() {
        web.evaluateJavascript("(() => { const v = document.body.dataset.view, b = document.getElementById(v === 'studio' ? 'cancel' : v === 'access' ? 'accessback' : 'home');"
                + " if (!v) { history.back(); return true; } if (v === 'desk' || !b) return false; b.click(); return true; })()", handled -> {
            if (!"true".equals(handled)) finish();
        });
    }

    @Override
    @SuppressWarnings("deprecation")
    public void onBackPressed() {
        back();
    }

    @Override
    protected void onDestroy() {
        web.destroy();
        super.onDestroy();
    }

    /**
     * Serves the page from the app's own files. The isolation headers would let Whisper use several threads, but the
     * WebView tested (133) ignores them, so it runs on one. They are kept for WebViews that honour them.
     */
    class Client extends WebViewClient {
        @Override
        public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest req) {
            Uri u = req.getUrl();
            if (!HOST.equals(u.getHost())) return blocked();
            String path = u.getPath() == null || u.getPath().equals("/") ? "/index.html" : u.getPath();
            if (path.contains("..")) return blocked();
            Map<String, String> h = new HashMap<>();
            h.put("Cross-Origin-Opener-Policy", "same-origin");
            h.put("Cross-Origin-Embedder-Policy", "require-corp");
            h.put("Cache-Control", "no-cache");
            try {
                InputStream in = getAssets().open("www" + path);
                return new WebResourceResponse(type(path), null, 200, "OK", h, in);
            } catch (IOException e) {
                return new WebResourceResponse("text/plain", "utf-8", 404, "Not Found", h, null);
            }
        }

        @Override
        public void onPageFinished(WebView view, String url) {
            if (test != null && url.startsWith(HOME)) view.evaluateJavascript("import('https://" + HOST + "/_t/" + test + "')", null);
        }

        @Override
        public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest req) {
            Uri u = req.getUrl();
            if (HOST.equals(u.getHost())) return false;
            open(u.toString());
            return true;
        }
    }

    static WebResourceResponse blocked() {
        return new WebResourceResponse("text/plain", "utf-8", 403, "Forbidden", new HashMap<>(), null);
    }

    static String type(String path) {
        String p = path.toLowerCase();
        if (p.endsWith(".html")) return "text/html";
        if (p.endsWith(".js") || p.endsWith(".mjs")) return "text/javascript";
        if (p.endsWith(".css")) return "text/css";
        if (p.endsWith(".json")) return "application/json";
        if (p.endsWith(".wasm")) return "application/wasm";
        if (p.endsWith(".woff2")) return "font/woff2";
        if (p.endsWith(".svg")) return "image/svg+xml";
        if (p.endsWith(".png")) return "image/png";
        if (p.endsWith(".py") || p.endsWith(".txt") || p.endsWith(".md")) return "text/plain";
        return "application/octet-stream";
    }

    /** Camera and microphone: asks Android once, then lets the page use them. */
    class Chrome extends WebChromeClient {
        /** No grey play button over empty video boxes (the WebView's default poster). */
        @Override
        public Bitmap getDefaultVideoPoster() {
            return Bitmap.createBitmap(1, 1, Bitmap.Config.ARGB_8888);
        }

        @Override
        public void onPermissionRequest(PermissionRequest r) {
            if (!HOST.equals(r.getOrigin().getHost())) { r.deny(); return; }
            List<String> need = new ArrayList<>();
            for (String res : r.getResources()) {
                if (res.equals(PermissionRequest.RESOURCE_VIDEO_CAPTURE)) need.add(Manifest.permission.CAMERA);
                if (res.equals(PermissionRequest.RESOURCE_AUDIO_CAPTURE)) need.add(Manifest.permission.RECORD_AUDIO);
            }
            List<String> missing = new ArrayList<>();
            for (String p : need) if (checkSelfPermission(p) != PackageManager.PERMISSION_GRANTED) missing.add(p);
            if (missing.isEmpty()) { r.grant(r.getResources()); return; }
            if (pending != null) pending.deny();
            pending = r;
            requestPermissions(missing.toArray(new String[0]), ASK);
        }

        @Override
        public void onPermissionRequestCanceled(PermissionRequest r) {
            if (r == pending) pending = null;
        }
    }

    @Override
    public void onRequestPermissionsResult(int code, String[] perms, int[] results) {
        if (code != ASK || pending == null) return;
        boolean all = results.length > 0;
        for (int g : results) all &= g == PackageManager.PERMISSION_GRANTED;
        if (all) pending.grant(pending.getResources()); else pending.deny();
        pending = null;
    }

    void open(String url) {
        if (!url.startsWith("https://")) return;
        try {
            startActivity(new Intent(Intent.ACTION_VIEW, Uri.parse(url)).addCategory(Intent.CATEGORY_BROWSABLE));
        } catch (ActivityNotFoundException ignored) {
        }
    }

    @Override
    protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        if (code != SAVE || result != RESULT_OK || data == null || data.getData() == null || saving == null) return;
        try (OutputStream out = getContentResolver().openOutputStream(data.getData())) {
            if (out != null) out.write(saving.getBytes(StandardCharsets.UTF_8));
        } catch (IOException ignored) {
        }
        saving = null;
    }

    /** What the page may ask of the app, as window.TakeOneAndroid. */
    class Bridge {
        @JavascriptInterface
        public String readClipboard() {
            ClipboardManager c = getSystemService(ClipboardManager.class);
            ClipData d = c == null ? null : c.getPrimaryClip();
            if (d == null || d.getItemCount() == 0) return "";
            CharSequence t = d.getItemAt(0).coerceToText(MainActivity.this);
            return t == null ? "" : t.toString();
        }

        @JavascriptInterface
        public void writeClipboard(String text) {
            ClipboardManager c = getSystemService(ClipboardManager.class);
            if (c != null) c.setPrimaryClip(ClipData.newPlainText("Take One", text));
        }

        @JavascriptInterface
        public void openUrl(String url) {
            runOnUiThread(() -> open(url));
        }

        @JavascriptInterface
        public void saveText(String name, String text) {
            runOnUiThread(() -> {
                saving = text;
                Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT).addCategory(Intent.CATEGORY_OPENABLE)
                        .setType("text/markdown").putExtra(Intent.EXTRA_TITLE, name);
                try { startActivityForResult(i, SAVE); } catch (ActivityNotFoundException ignored) { saving = null; }
            });
        }

        /** The recording room is dark: match the bars, and keep the screen on while it is open. */
        @JavascriptInterface
        public void studio(boolean dark) {
            runOnUiThread(() -> {
                int bg = getColor(dark ? R.color.studio : R.color.paper);
                root.setBackgroundColor(bg);
                web.setBackgroundColor(bg);
                if (dark) getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                else getWindow().clearFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
                if (Build.VERSION.SDK_INT >= 30) {
                    WindowInsetsController w = getWindow().getInsetsController();
                    if (w != null) w.setSystemBarsAppearance(dark ? 0 : WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS,
                            WindowInsetsController.APPEARANCE_LIGHT_STATUS_BARS);
                } else {
                    View d = getWindow().getDecorView();
                    int f = d.getSystemUiVisibility();
                    d.setSystemUiVisibility(dark ? f & ~View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR : f | View.SYSTEM_UI_FLAG_LIGHT_STATUS_BAR);
                }
            });
        }
    }
}
