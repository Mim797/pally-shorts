package dz.toggleball;

import android.app.Notification;
import android.app.NotificationChannel;
import android.app.NotificationManager;
import android.app.Service;
import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.Context;
import android.content.Intent;
import android.content.SharedPreferences;
import android.content.pm.ServiceInfo;
import android.graphics.Canvas;
import android.graphics.Color;
import android.graphics.Paint;
import android.graphics.PixelFormat;
import android.graphics.RectF;
import android.media.AudioManager;
import android.os.Build;
import android.os.IBinder;
import android.os.PowerManager;
import android.view.Gravity;
import android.view.MotionEvent;
import android.view.View;
import android.view.WindowManager;
import android.widget.Toast;

public class BallService extends Service {

    WindowManager wm;
    View bar;
    WindowManager.LayoutParams lp;
    SharedPreferences sp;
    float downX, downY;
    int startX, startY;
    boolean dragging;
    long lastMidTap = 0;

    int dp(int v) { return Math.round(v * getResources().getDisplayMetrics().density); }

    @Override
    public IBinder onBind(Intent intent) { return null; }

    @Override
    public void onCreate() {
        super.onCreate();
        sp = getSharedPreferences("cfg", MODE_PRIVATE);
        wm = (WindowManager) getSystemService(WINDOW_SERVICE);

        if (Build.VERSION.SDK_INT >= 26) {
            NotificationManager nm = (NotificationManager) getSystemService(NOTIFICATION_SERVICE);
            NotificationChannel ch = new NotificationChannel("ball", "الفقاعة", NotificationManager.IMPORTANCE_LOW);
            nm.createNotificationChannel(ch);
            Notification n = new Notification.Builder(this, "ball")
                    .setSmallIcon(R.drawable.ic_ball)
                    .setContentTitle("الفقاعة خدامة")
                    .setContentText("نقرة مزدوجة = شاشة، + و − = الصوت")
                    .setOngoing(true)
                    .build();
            if (Build.VERSION.SDK_INT >= 34) startForeground(7, n, ServiceInfo.FOREGROUND_SERVICE_TYPE_SPECIAL_USE);
            else startForeground(7, n);
        }

        bar = new BarView(this);
        int w = dp(44), h = dp(138);
        int type = Build.VERSION.SDK_INT >= 26 ? WindowManager.LayoutParams.TYPE_APPLICATION_OVERLAY
                : WindowManager.LayoutParams.TYPE_PHONE;
        lp = new WindowManager.LayoutParams(w, h, type,
                WindowManager.LayoutParams.FLAG_NOT_FOCUSABLE, PixelFormat.TRANSLUCENT);
        lp.gravity = Gravity.TOP | Gravity.START;
        lp.x = dp(2);
        lp.y = dp(220);

        bar.setOnTouchListener((v, ev) -> {
            switch (ev.getActionMasked()) {
                case MotionEvent.ACTION_DOWN:
                    downX = ev.getRawX(); downY = ev.getRawY();
                    startX = lp.x; startY = lp.y; dragging = false;
                    return true;
                case MotionEvent.ACTION_MOVE:
                    float dx = ev.getRawX() - downX, dy = ev.getRawY() - downY;
                    if (!dragging && (dx * dx + dy * dy) > dp(8) * dp(8)) dragging = true;
                    if (dragging) {
                        lp.x = startX + Math.round(dx);
                        lp.y = startY + Math.round(dy);
                        wm.updateViewLayout(bar, lp);
                    }
                    return true;
                case MotionEvent.ACTION_UP:
                    if (!dragging) handleTap(ev.getX(), ev.getY());
                    return true;
            }
            return false;
        });

        try { wm.addView(bar, lp); } catch (Exception e) { }
    }

    void handleTap(float x, float y) {
        float h = bar.getHeight();
        if (y < h / 3f) {
            volume(true);
        } else if (y > h * 2f / 3f) {
            volume(false);
        } else {
            long now = System.currentTimeMillis();
            if (now - lastMidTap < 450) {
                lastMidTap = 0;
                screenToggle();
            } else {
                lastMidTap = now;
            }
        }
    }

    void volume(boolean up) {
        try {
            AudioManager am = (AudioManager) getSystemService(AUDIO_SERVICE);
            int dir = up ? AudioManager.ADJUST_RAISE : AudioManager.ADJUST_LOWER;
            am.adjustStreamVolume(AudioManager.STREAM_MUSIC, dir, AudioManager.FLAG_SHOW_UI);
        } catch (Exception e) { }
    }

    void screenToggle() {
        PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
        if (pm.isInteractive()) {
            lockScreen();
        } else {
            wakeScreen();
        }
    }

    void lockScreen() {
        try {
            DevicePolicyManager dpm = (DevicePolicyManager) getSystemService(DEVICE_POLICY_SERVICE);
            ComponentName admin = new ComponentName(this, AdminReceiver.class);
            if (dpm.isAdminActive(admin)) {
                dpm.lockNow();
            } else {
                Toast.makeText(this, "فعّل إذن مدير الجهاز أول", Toast.LENGTH_SHORT).show();
            }
        } catch (Exception e) { }
    }

    void wakeScreen() {
        try {
            PowerManager pm = (PowerManager) getSystemService(POWER_SERVICE);
            PowerManager.WakeLock wl = pm.newWakeLock(
                    PowerManager.SCREEN_BRIGHT_WAKE_LOCK | PowerManager.ACQUIRE_CAUSES_WAKEUP | PowerManager.ON_AFTER_RELEASE, "tb:screen");
            wl.acquire(3000);
            Intent i = new Intent(this, WakeActivity.class);
            i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TOP
                    | Intent.FLAG_ACTIVITY_EXCLUDE_FROM_RECENTS | Intent.FLAG_ACTIVITY_NO_ANIMATION);
            startActivity(i);
            wl.release();
        } catch (Exception e) { }
    }

    @Override
    public void onDestroy() {
        super.onDestroy();
        try { if (bar != null) wm.removeView(bar); } catch (Exception e) { }
    }

    class BarView extends View {
        Paint p = new Paint(Paint.ANTI_ALIAS_FLAG);
        BarView(Context c) { super(c); }

        @Override
        protected void onDraw(Canvas canvas) {
            float w = getWidth(), h = getHeight();
            float r = w / 2f;

            p.setStyle(Paint.Style.FILL);
            p.setColor(0x55000000);
            canvas.drawRoundRect(new RectF(1, 2, w - 1, h), r, r, p);

            p.setColor(0xF2222222);
            canvas.drawRoundRect(new RectF(0, 0, w, h - 2), r, r, p);

            p.setStrokeWidth(2);
            p.setColor(0x33FFFFFF);
            canvas.drawLine(w * 0.2f, h / 3f, w * 0.8f, h / 3f, p);
            canvas.drawLine(w * 0.2f, h * 2f / 3f, w * 0.8f, h * 2f / 3f, p);

            p.setColor(Color.WHITE);
            p.setStrokeWidth(3f);
            p.setStyle(Paint.Style.STROKE);

            float cy1 = h / 6f, cy3 = h * 5f / 6f, cy2 = h / 2f;
            float s = w * 0.16f;

            canvas.drawLine(w / 2f - s, cy1, w / 2f + s, cy1, p);
            canvas.drawLine(w / 2f, cy1 - s, w / 2f, cy1 + s, p);

            canvas.drawLine(w / 2f - s, cy3, w / 2f + s, cy3, p);

            canvas.drawArc(new RectF(w / 2f - s, cy2 - s, w / 2f + s, cy2 + s), -60, 300, false, p);
        }
    }
}
