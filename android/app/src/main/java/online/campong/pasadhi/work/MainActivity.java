package online.campong.pasadhi.work;

import android.Manifest;
import android.app.Activity;
import android.app.AlertDialog;
import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.PendingIntent;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.view.Gravity;
import android.view.View;
import android.view.ViewGroup;
import android.view.WindowInsets;
import android.view.WindowInsetsController;
import android.webkit.PermissionRequest;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.TextView;

import java.io.ByteArrayInputStream;
import java.util.ArrayList;
import java.util.List;

public class MainActivity extends Activity {
    private static final int FILE_REQUEST = 100;
    private static final int MEDIA_REQUEST = 101;
    private static final int NOTIFICATION_REQUEST = 102;
    private static final int MINIMIZED_NOTIFICATION = 1;
    private static final String WINDOW_CHANNEL = "work-window";
    private WebView web;
    private String authority;
    private ValueCallback<Uri[]> files;
    private PermissionRequest media;
    private boolean fullscreen;

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        FrameLayout frame = new FrameLayout(this);
        int inset = Math.round(8 * getResources().getDisplayMetrics().density);
        frame.setPadding(inset, inset, inset, inset);
        frame.setFitsSystemWindows(true);
        setContentView(frame);

        Uri link = getIntent().getData();
        if (!validLink(link)) {
            TextView instructions = new TextView(this);
            instructions.setText("PASADHI Work\n\nเปิด Termux แล้วรัน sh pasadhi-work.sh เพื่อเปิดบริการบนเครื่อง");
            instructions.setGravity(Gravity.CENTER);
            instructions.setTextSize(18);
            instructions.setBackgroundColor(0xfff6f3fa);
            frame.addView(instructions, new FrameLayout.LayoutParams(-1, -1));
            return;
        }
        new AlertDialog.Builder(this).setTitle("PASADHI Work")
            .setMessage("เปิด session บนเครื่องที่ " + link.getAuthority() + " จาก Termux?")
            .setPositiveButton("เปิด", (dialog, which) -> open(frame, link))
            .setNegativeButton("ยกเลิก", (dialog, which) -> finish())
            .setOnCancelListener(dialog -> finish()).show();
    }

    private boolean validLink(Uri link) {
        return link != null && "http".equals(link.getScheme()) && "127.0.0.1".equals(link.getHost())
            && link.getPort() > 0 && link.getPort() <= 65535
            && ("127.0.0.1:" + link.getPort()).equals(link.getAuthority())
            && "/".equals(link.getPath()) && link.getQuery() == null && link.getFragment() != null
            && link.getFragment().matches("[A-Za-z0-9_-]{43}");
    }

    private boolean local(Uri uri) {
        return uri != null && "http".equals(uri.getScheme()) && authority.equals(uri.getAuthority());
    }

    private void open(FrameLayout frame, Uri link) {
        authority = link.getAuthority();
        boolean blur = Build.VERSION.SDK_INT >= 31 && getWindowManager().isCrossWindowBlurEnabled();
        GradientDrawable background = new GradientDrawable();
        background.setCornerRadius(24 * getResources().getDisplayMetrics().density);
        background.setColor(blur ? 0xbbedebf4 : 0xffefedf5);
        getWindow().setBackgroundDrawable(background);
        if (blur) getWindow().setBackgroundBlurRadius(36);

        web = new WebView(this);
        web.setBackgroundColor(Color.TRANSPARENT);
        web.getSettings().setJavaScriptEnabled(true);
        web.getSettings().setDomStorageEnabled(true);
        web.getSettings().setAllowFileAccess(false);
        web.getSettings().setAllowContentAccess(false);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                String target = request.getUrl().toString();
                String current = view.getUrl();
                if (request.isForMainFrame() && current != null && local(Uri.parse(current))) {
                    if ("pasadhi-window://minimize".equals(target) && request.hasGesture()) {
                        minimizeWithNotification();
                        return true;
                    }
                    if ("pasadhi-window://fullscreen".equals(target) && request.hasGesture()) {
                        toggleFullscreen();
                        return true;
                    }
                    if ("pasadhi-window://close".equals(target)) {
                        finishAndRemoveTask();
                        return true;
                    }
                }
                return !local(request.getUrl());
            }
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                Uri url = request.getUrl();
                if (local(url) || "blob".equals(url.getScheme())) return null;
                return new WebResourceResponse("text/plain", "UTF-8", 403, "Blocked",
                    null, new ByteArrayInputStream(new byte[0]));
            }
            @Override public void onPageFinished(WebView view, String url) {
                if (local(Uri.parse(url))) {
                    view.evaluateJavascript(
                        "document.documentElement.classList.add('android-window');"
                        + "document.getElementById('minimize').hidden = false;"
                        + "document.getElementById('fullscreen').hidden = false;"
                        + "setFullscreen(" + fullscreen + ");"
                        + (blur ? "document.documentElement.classList.add('native-glass');" : ""), null);
                }
            }
        });
        web.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> callback,
                    FileChooserParams params) {
                if (files != null) files.onReceiveValue(null);
                files = callback;
                try {
                    startActivityForResult(params.createIntent(), FILE_REQUEST);
                    return true;
                } catch (RuntimeException error) {
                    files.onReceiveValue(null);
                    files = null;
                    return false;
                }
            }
            @Override public void onPermissionRequest(PermissionRequest request) {
                if (!local(request.getOrigin()) || media != null) { request.deny(); return; }
                List<String> missing = new ArrayList<>();
                for (String resource : request.getResources()) {
                    String permission = androidPermission(resource);
                    if (permission != null && checkSelfPermission(permission) != PackageManager.PERMISSION_GRANTED) {
                        missing.add(permission);
                    }
                }
                if (missing.isEmpty()) finishPermission(request);
                else {
                    media = request;
                    requestPermissions(missing.toArray(new String[0]), MEDIA_REQUEST);
                }
            }
            @Override public void onPermissionRequestCanceled(PermissionRequest request) {
                if (request == media) media = null;
            }
        });
        frame.addView(web, new FrameLayout.LayoutParams(-1, -1));
        web.loadUrl(link.toString());
    }

    private void toggleFullscreen() {
        fullscreen = !fullscreen;
        if (Build.VERSION.SDK_INT >= 30) {
            WindowInsetsController controller = getWindow().getInsetsController();
            if (controller != null) {
                controller.setSystemBarsBehavior(WindowInsetsController.BEHAVIOR_SHOW_TRANSIENT_BARS_BY_SWIPE);
                if (fullscreen) controller.hide(WindowInsets.Type.systemBars());
                else controller.show(WindowInsets.Type.systemBars());
            }
        } else {
            getWindow().getDecorView().setSystemUiVisibility(fullscreen
                ? View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY | View.SYSTEM_UI_FLAG_FULLSCREEN
                    | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION
                : 0);
        }
        web.evaluateJavascript("setFullscreen(" + fullscreen + ");", null);
    }

    private void minimizeWithNotification() {
        if (Build.VERSION.SDK_INT >= 33
                && checkSelfPermission(Manifest.permission.POST_NOTIFICATIONS) != PackageManager.PERMISSION_GRANTED) {
            requestPermissions(new String[]{Manifest.permission.POST_NOTIFICATIONS}, NOTIFICATION_REQUEST);
            return;
        }
        hideWindow();
    }

    private void hideWindow() {
        NotificationManager manager = getSystemService(NotificationManager.class);
        if (manager.areNotificationsEnabled()) {
            manager.createNotificationChannel(new NotificationChannel(
                WINDOW_CHANNEL, "PASADHI Work", NotificationManager.IMPORTANCE_LOW));
            Intent restore = new Intent(this, MainActivity.class).addFlags(Intent.FLAG_ACTIVITY_REORDER_TO_FRONT);
            PendingIntent pending = PendingIntent.getActivity(this, 0, restore, PendingIntent.FLAG_IMMUTABLE);
            manager.notify(MINIMIZED_NOTIFICATION, new Notification.Builder(this, WINDOW_CHANNEL)
                .setSmallIcon(R.drawable.pasadhi_logo).setContentTitle("PASADHI Work")
                .setContentText("แตะเพื่อเปิดหน้าต่างกลับ").setContentIntent(pending)
                .setAutoCancel(true).setOngoing(true).build());
        }
        moveTaskToBack(true);
    }

    @Override protected void onStart() {
        super.onStart();
        getSystemService(NotificationManager.class).cancel(MINIMIZED_NOTIFICATION);
    }

    private String androidPermission(String resource) {
        if (PermissionRequest.RESOURCE_VIDEO_CAPTURE.equals(resource)) return Manifest.permission.CAMERA;
        if (PermissionRequest.RESOURCE_AUDIO_CAPTURE.equals(resource)) return Manifest.permission.RECORD_AUDIO;
        return null;
    }

    private void finishPermission(PermissionRequest request) {
        List<String> allowed = new ArrayList<>();
        for (String resource : request.getResources()) {
            String permission = androidPermission(resource);
            if (permission != null && checkSelfPermission(permission) == PackageManager.PERMISSION_GRANTED) {
                allowed.add(resource);
            }
        }
        if (allowed.isEmpty()) request.deny();
        else request.grant(allowed.toArray(new String[0]));
    }

    @Override public void onRequestPermissionsResult(int requestCode, String[] permissions, int[] results) {
        super.onRequestPermissionsResult(requestCode, permissions, results);
        if (requestCode == NOTIFICATION_REQUEST) hideWindow();
        if (requestCode == MEDIA_REQUEST && media != null) {
            finishPermission(media);
            media = null;
        }
    }

    @Override protected void onActivityResult(int code, int result, Intent data) {
        super.onActivityResult(code, result, data);
        if (code == FILE_REQUEST && files != null) {
            files.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(result, data));
            files = null;
        }
    }

    @Override protected void onDestroy() {
        getSystemService(NotificationManager.class).cancel(MINIMIZED_NOTIFICATION);
        if (media != null) media.deny();
        if (files != null) files.onReceiveValue(null);
        if (web != null) {
            ((ViewGroup) web.getParent()).removeView(web);
            web.destroy();
        }
        super.onDestroy();
    }
}
