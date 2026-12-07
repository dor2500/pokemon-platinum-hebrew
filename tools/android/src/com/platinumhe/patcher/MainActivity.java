package com.platinumhe.patcher;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.PackageManager;
import android.graphics.Color;
import android.graphics.Typeface;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.util.TypedValue;
import android.view.Gravity;
import android.view.View;
import android.widget.Button;
import android.widget.LinearLayout;
import android.widget.ScrollView;
import android.widget.TextView;
import java.io.ByteArrayOutputStream;
import java.io.InputStream;
import java.io.OutputStream;

public class MainActivity extends Activity {
    private static final int REQ_OPEN_ROM = 101;
    private static final int REQ_SAVE_ROM = 102;
    private static final String PATCH_ASSET = "pokemon_platinum_hebrew.bps";

    private Uri sourceRomUri;
    private TextView statusView;
    private Button patchBtn;
    private Button playBtn;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);

        ScrollView scroll = new ScrollView(this);
        scroll.setBackgroundColor(Color.parseColor("#0F172A"));

        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setLayoutDirection(View.LAYOUT_DIRECTION_RTL);
        int pad = dp(24);
        root.setPadding(pad, dp(40), pad, pad);

        TextView title = new TextView(this);
        title.setText("פוקימון פלטינום בעברית");
        title.setTextColor(Color.parseColor("#F8FAFC"));
        title.setTextSize(TypedValue.COMPLEX_UNIT_SP, 26);
        title.setTypeface(Typeface.DEFAULT_BOLD);
        title.setGravity(Gravity.CENTER);
        root.addView(title);

        TextView subtitle = new TextView(this);
        subtitle.setText("גרסה 1.1 · תרגום מלא + 493 פוקימונים + דמויות חדשות");
        subtitle.setTextColor(Color.parseColor("#94A3B8"));
        subtitle.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        subtitle.setGravity(Gravity.CENTER);
        subtitle.setPadding(0, dp(6), 0, dp(24));
        root.addView(subtitle);

        LinearLayout card = new LinearLayout(this);
        card.setOrientation(LinearLayout.VERTICAL);
        GradientDrawable cardBg = new GradientDrawable();
        cardBg.setColor(Color.parseColor("#1E293B"));
        cardBg.setCornerRadius(dp(16));
        card.setBackground(cardBg);
        card.setPadding(dp(20), dp(20), dp(20), dp(20));

        TextView info = new TextView(this);
        info.setText(
            "1. בחר את קובץ ה-ROM החוקי שלך:\n" +
            "   Pokémon Platinum (USA, CPUE)\n" +
            "2. בחר היכן לשמור את המשחק המתורגם\n" +
            "   (למשל בתיקיית Downloads).\n" +
            "3. פתח את הקובץ החדש באמולטור melonDS."
        );
        info.setTextColor(Color.parseColor("#E2E8F0"));
        info.setTextSize(TypedValue.COMPLEX_UNIT_SP, 15);
        info.setLineSpacing(dp(4), 1.0f);
        card.addView(info);

        patchBtn = makeButton("בחר ROM ותרגם לעברית", "#2563EB");
        patchBtn.setOnClickListener(v -> pickSourceRom());
        LinearLayout.LayoutParams lp1 = new LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp1.topMargin = dp(20);
        card.addView(patchBtn, lp1);

        playBtn = makeButton("פתח באמולטור melonDS", "#16A34A");
        playBtn.setOnClickListener(v -> openEmulator());
        LinearLayout.LayoutParams lp2 = new LinearLayout.LayoutParams(
            LinearLayout.LayoutParams.MATCH_PARENT, LinearLayout.LayoutParams.WRAP_CONTENT);
        lp2.topMargin = dp(12);
        card.addView(playBtn, lp2);

        statusView = new TextView(this);
        statusView.setText("מוכן להתחלה.");
        statusView.setTextColor(Color.parseColor("#CBD5E1"));
        statusView.setTextSize(TypedValue.COMPLEX_UNIT_SP, 14);
        statusView.setPadding(0, dp(16), 0, 0);
        card.addView(statusView);

        root.addView(card);
        scroll.addView(root);
        setContentView(scroll);
    }

    private Button makeButton(String text, String hexColor) {
        Button b = new Button(this);
        b.setText(text);
        b.setTextColor(Color.WHITE);
        b.setTextSize(TypedValue.COMPLEX_UNIT_SP, 16);
        b.setTypeface(Typeface.DEFAULT_BOLD);
        b.setAllCaps(false);
        GradientDrawable bg = new GradientDrawable();
        bg.setColor(Color.parseColor(hexColor));
        bg.setCornerRadius(dp(12));
        b.setBackground(bg);
        b.setPadding(dp(16), dp(14), dp(16), dp(14));
        return b;
    }

    private int dp(int v) {
        return (int) TypedValue.applyDimension(
            TypedValue.COMPLEX_UNIT_DIP, v, getResources().getDisplayMetrics());
    }

    private void pickSourceRom() {
        Intent i = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("*/*");
        startActivityForResult(i, REQ_OPEN_ROM);
    }

    private void pickSaveLocation() {
        Intent i = new Intent(Intent.ACTION_CREATE_DOCUMENT);
        i.addCategory(Intent.CATEGORY_OPENABLE);
        i.setType("application/octet-stream");
        i.putExtra(Intent.EXTRA_TITLE, "pokemon_platinum_he.nds");
        startActivityForResult(i, REQ_SAVE_ROM);
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        super.onActivityResult(req, res, data);
        if (res != RESULT_OK || data == null || data.getData() == null) return;
        if (req == REQ_OPEN_ROM) {
            sourceRomUri = data.getData();
            statusView.setText("נבחר קובץ מקור. עכשיו בחר היכן לשמור את המשחק המתורגם...");
            pickSaveLocation();
        } else if (req == REQ_SAVE_ROM) {
            applyPatchAsync(sourceRomUri, data.getData());
        }
    }

    private void applyPatchAsync(Uri srcUri, Uri dstUri) {
        patchBtn.setEnabled(false);
        statusView.setTextColor(Color.parseColor("#FACC15"));
        statusView.setText("מתרגם את המשחק לעברית, נא להמתין...");

        new Thread(() -> {
            try {
                byte[] src = readAll(getContentResolver().openInputStream(srcUri));
                byte[] patch = readAll(getAssets().open(PATCH_ASSET));
                byte[] out = Bps.apply(src, patch);
                try (OutputStream os = getContentResolver().openOutputStream(dstUri)) {
                    os.write(out);
                }
                runOnUiThread(() -> {
                    patchBtn.setEnabled(true);
                    statusView.setTextColor(Color.parseColor("#4ADE80"));
                    statusView.setText("המשחק תורגם ונשמר בהצלחה!\nעכשיו אפשר לפתוח אותו מתוך melonDS.");
                });
            } catch (Exception e) {
                runOnUiThread(() -> {
                    patchBtn.setEnabled(true);
                    statusView.setTextColor(Color.parseColor("#F87171"));
                    statusView.setText("שגיאה: " + e.getMessage());
                });
            }
        }).start();
    }

    private static byte[] readAll(InputStream is) throws Exception {
        try (InputStream in = is; ByteArrayOutputStream bos = new ByteArrayOutputStream()) {
            byte[] buf = new byte[65536];
            int n;
            while ((n = in.read(buf)) != -1) bos.write(buf, 0, n);
            return bos.toByteArray();
        }
    }

    private void openEmulator() {
        PackageManager pm = getPackageManager();
        for (String pkg : new String[] { "me.magnum.melonds", "me.magnum.melonds.nightly" }) {
            Intent launch = pm.getLaunchIntentForPackage(pkg);
            if (launch != null) {
                startActivity(launch);
                return;
            }
        }
        startActivity(new Intent(Intent.ACTION_VIEW,
            Uri.parse("https://play.google.com/store/apps/details?id=me.magnum.melonds")));
    }
}
