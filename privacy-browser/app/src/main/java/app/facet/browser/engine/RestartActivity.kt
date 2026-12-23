package app.facet.browser.engine

import android.app.Activity
import android.app.ActivityManager
import android.content.Context
import android.content.Intent
import android.graphics.Color
import android.os.Bundle
import android.os.Handler
import android.os.Looper
import android.os.Process
import android.view.Gravity
import android.widget.LinearLayout
import android.widget.ProgressBar
import android.widget.TextView
import app.facet.browser.ui.MainActivity

/**
 * Runs in its own small process. It waits while the old browser process writes cookies and
 * storage to disk and ends, then opens a new one, so the next profile starts with an engine that
 * has never seen the previous profile. A browser that does not end in time is stopped.
 */
class RestartActivity : Activity() {
    private val handler = Handler(Looper.getMainLooper())

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            gravity = Gravity.CENTER
            setBackgroundColor(0xFF101414.toInt())
            addView(ProgressBar(context))
            addView(TextView(context).apply {
                text = intent.getStringExtra(EXTRA_MESSAGE)
                setTextColor(Color.WHITE)
                textSize = 16f
                gravity = Gravity.CENTER
                setPadding(48, 40, 48, 0)
            })
        })
        openWhenGone(attempt = 0)
    }

    private fun openWhenGone(attempt: Int) {
        val running = getSystemService(ActivityManager::class.java).runningAppProcesses.orEmpty()
        // The engine's own child processes are named "<package>:<name>" and end with their parent.
        val busy = running.any { it.processName.startsWith(packageName) && it.pid != Process.myPid() }
        if (attempt == STOP_AFTER) {
            val pid = intent.getIntExtra(EXTRA_PID, 0)
            if (running.any { it.pid == pid }) Process.killProcess(pid)
        }
        if (busy && attempt < GIVE_UP_AFTER) {
            handler.postDelayed({ openWhenGone(attempt + 1) }, 100)
            return
        }
        startActivity(
            Intent(this, MainActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_CLEAR_TASK),
        )
        finish()
        handler.postDelayed({ Process.killProcess(Process.myPid()) }, 3_000)
    }

    companion object {
        // Counted in tenths of a second.
        private const val STOP_AFTER = 80
        private const val GIVE_UP_AFTER = 130
        private const val EXTRA_PID = "pid"
        private const val EXTRA_MESSAGE = "message"

        fun start(context: Context, message: String) = context.startActivity(
            Intent(context, RestartActivity::class.java)
                .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK or Intent.FLAG_ACTIVITY_NO_ANIMATION)
                .putExtra(EXTRA_PID, Process.myPid())
                .putExtra(EXTRA_MESSAGE, message),
        )
    }
}
