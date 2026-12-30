package dz.toggleball;

import android.app.Activity;
import android.app.admin.DevicePolicyManager;
import android.content.ComponentName;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.view.ViewGroup;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.TextView;

public class MainActivity extends Activity {

    TextView hint;

    int dp(int v) { return Math.round(v * getResources().getDisplayMetrics().density); }

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setPadding(dp(16), dp(16), dp(16), dp(16));
        root.setBackgroundColor(Color.parseColor("#F7F8FA"));

        TextView title = new TextView(this);
        title.setText("نقرة مزدوجة");
        title.setTextSize(24);
        title.setTextColor(0xFF1A1A1A);
        root.addView(title);

        hint = new TextView(this);
        hint.setTextSize(15);
        hint.setTextColor(0xFF555555);
        hint.setPadding(0, dp(8), 0, dp(10));
        root.addView(hint);

        Button overlay = new Button(this);
        overlay.setText("1) إذن الفقاعة فوق التطبيقات");
        overlay.setOnClickListener(v -> startActivity(new Intent(Settings.ACTION_MANAGE_OVERLAY_PERMISSION,
                Uri.parse("package:" + getPackageName()))));
        root.addView(overlay, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        Button admin = new Button(this);
        admin.setText("2) إذن مدير الجهاز (غلق الشاشة)");
        admin.setOnClickListener(v -> {
            DevicePolicyManager dpm = (DevicePolicyManager) getSystemService(DEVICE_POLICY_SERVICE);
            ComponentName adminComp = new ComponentName(this, AdminReceiver.class);
            if (!dpm.isAdminActive(adminComp)) {
                Intent i = new Intent(DevicePolicyManager.ACTION_ADD_DEVICE_ADMIN);
                i.putExtra(DevicePolicyManager.EXTRA_DEVICE_ADMIN, adminComp);
                i.putExtra(DevicePolicyManager.EXTRA_ADD_EXPLANATION, "باش يقدر يطفي و يشعل الشاشة");
                startActivity(i);
            }
        });
        root.addView(admin, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        Button start = new Button(this);
        start.setText("3) شغّل الفقاعة");
        start.setOnClickListener(v -> startBall());
        root.addView(start, new LinearLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.WRAP_CONTENT));

        TextView tips = new TextView(this);
        tips.setTextSize(16);
        tips.setTextColor(0xFF333333);
        tips.setPadding(0, dp(18), 0, 0);
        tips.setText("الفقاعة: " +
                "\n\n• النص الوسط (رمز الطاقة): نقرة مزدوجة = طفى / شعل الشاشة" +
                "\n• الفوق (+): الصوت يزيد" +
                "\n• التحت (−): الصوت ينقص" +
                "\n\nتسحبها منين تحب.");
        root.addView(tips);

        setContentView(root);
    }

    @Override
    protected void onResume() {
        super.onResume();
        refresh();
        if (Settings.canDrawOverlays(this)) startBall();
    }

    void refresh() {
        String s = "";
        if (!Settings.canDrawOverlays(this)) s += "لازم إذن الفقاعة (1).\n";
        DevicePolicyManager dpm = (DevicePolicyManager) getSystemService(DEVICE_POLICY_SERVICE);
        ComponentName admin = new ComponentName(this, AdminReceiver.class);
        if (!dpm.isAdminActive(admin)) s += "لازم إذن مدير الجهاز (2) باش يطفي الشاشة.\n";
        if (s.isEmpty()) s = "كلش واجد.";
        hint.setText(s);
    }

    void startBall() {
        Intent i = new Intent(this, BallService.class);
        if (Build.VERSION.SDK_INT >= 26) startForegroundService(i); else startService(i);
    }
}
