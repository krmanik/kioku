package io.ankidesk.kioku;

import android.app.Activity;
import android.content.Intent;
import android.os.Bundle;
import android.view.Gravity;
import android.widget.FrameLayout;
import android.widget.ProgressBar;

/**
 * Shows the system file picker for KiokuBridge.pickFiles and takes its
 * result, so the result doesn't depend on KiokuActivity (GitHub issue #38).
 *
 * While the picker is in front, Android may destroy KiokuActivity (phones
 * short of memory; "Don't keep activities"). Qt can't carry on in a new
 * activity: KiokuActivity restarts Kioku when Android creates it again, so
 * a result sent to it was lost (and before KiokuActivity.onDestroy kept Qt
 * running, Kioku hung there). This activity has no Qt; it
 * copies the chosen files, then KiokuBridge hands them to Python, or keeps
 * them for after the restart (pending-pick.json). It finishes only once the
 * files are copied: KiokuActivity, below it, comes back (and restarts if
 * Android destroyed it) after that. It is opaque (a progress spinner while
 * the files are copied): Android creates a destroyed activity again as soon
 * as it shows, and KiokuActivity would restart Kioku mid-copy.
 */
public class KiokuPickActivity extends Activity {
    static final String EXTRA_MULTI = "io.ankidesk.kioku.MULTI";
    static final String EXTRA_MIME = "io.ankidesk.kioku.MIME";
    static final String EXTRA_KEY = "io.ankidesk.kioku.KEY";
    private static final int PICK = 1;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        FrameLayout layout = new FrameLayout(this);
        layout.addView(new ProgressBar(this), new FrameLayout.LayoutParams(
                FrameLayout.LayoutParams.WRAP_CONTENT, FrameLayout.LayoutParams.WRAP_CONTENT, Gravity.CENTER));
        setContentView(layout);
        // Created again by Android (after it destroyed this activity, or the
        // process died): the picker is already open, its result comes here
        if (savedInstanceState != null) {
            return;
        }
        Intent intent = new Intent(Intent.ACTION_OPEN_DOCUMENT);
        intent.addCategory(Intent.CATEGORY_OPENABLE);
        intent.setType(getIntent().getStringExtra(EXTRA_MIME));
        intent.putExtra(Intent.EXTRA_ALLOW_MULTIPLE, getIntent().getBooleanExtra(EXTRA_MULTI, false));
        try {
            startActivityForResult(intent, PICK);
        } catch (android.content.ActivityNotFoundException e) {
            KiokuBridge.picked(this, Activity.RESULT_CANCELED, null, null, this::finish);
        }
    }

    @Override
    protected void onActivityResult(int requestCode, int resultCode, Intent data) {
        if (requestCode != PICK) {
            super.onActivityResult(requestCode, resultCode, data);
            return;
        }
        KiokuBridge.picked(this, resultCode, data, getIntent().getStringExtra(EXTRA_KEY), this::finish);
    }
}
