package app.facet.browser.ui

import android.app.role.RoleManager
import android.content.ActivityNotFoundException
import android.content.Intent
import android.content.pm.PackageManager
import android.graphics.Bitmap
import android.net.Uri
import android.os.Build
import android.os.Bundle
import android.provider.Settings
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.activity.enableEdgeToEdge
import androidx.activity.result.contract.ActivityResultContracts
import app.facet.browser.FacetApp
import app.facet.browser.browser.BrowserHost
import app.facet.browser.browser.UrlInput
import org.mozilla.geckoview.GeckoView

class MainActivity : ComponentActivity(), BrowserHost {
    private val graph by lazy { (application as FacetApp).graph }
    var geckoView: GeckoView? = null

    private var onPermissions: ((Boolean) -> Unit)? = null
    private val permissionLauncher =
        registerForActivityResult(ActivityResultContracts.RequestMultiplePermissions()) { results ->
            onPermissions?.invoke(allowed(results.keys.toTypedArray()))
            onPermissions = null
        }

    private var onFiles: ((List<Uri>) -> Unit)? = null
    private val oneFile = registerForActivityResult(ActivityResultContracts.OpenDocument()) { finishPick(listOfNotNull(it)) }
    private val manyFiles = registerForActivityResult(ActivityResultContracts.OpenMultipleDocuments()) { finishPick(it) }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        enableEdgeToEdge()
        graph.browser.host = this
        if (savedInstanceState == null) openFrom(intent)
        setContent { App(graph, this) }
    }

    override fun onNewIntent(intent: Intent) {
        super.onNewIntent(intent)
        openFrom(intent)
    }

    /** Links from other apps open in the active profile. Only web addresses are accepted. */
    private fun openFrom(intent: Intent?) {
        if (intent?.action != Intent.ACTION_VIEW) return
        val url = intent.dataString ?: return
        if (UrlInput.isWeb(url)) graph.browser.newTab(url)
    }

    override fun onStop() {
        graph.browser.saveTabs()
        super.onStop()
    }

    override fun onDestroy() {
        if (graph.browser.host === this) graph.browser.host = null
        super.onDestroy()
    }

    // BrowserHost

    /** Coarse location alone is enough: Android lets the user grant only that. */
    private fun allowed(permissions: Array<String>): Boolean {
        fun has(p: String) = checkSelfPermission(p) == PackageManager.PERMISSION_GRANTED
        val (location, other) = permissions.partition { it.contains("LOCATION") }
        return other.all(::has) && (location.isEmpty() || location.any(::has))
    }

    override fun requestAndroidPermissions(permissions: Array<String>, onResult: (Boolean) -> Unit) {
        if (allowed(permissions)) return onResult(true)
        if (onPermissions != null) return onResult(false)
        onPermissions = onResult
        permissionLauncher.launch(permissions)
    }

    override fun pickFiles(mimeTypes: Array<String>, multiple: Boolean, onResult: (List<Uri>) -> Unit) {
        onFiles?.invoke(emptyList())
        onFiles = onResult
        try {
            if (multiple) manyFiles.launch(mimeTypes) else oneFile.launch(mimeTypes)
        } catch (_: ActivityNotFoundException) {
            finishPick(emptyList())
        }
    }

    private fun finishPick(uris: List<Uri>) {
        onFiles?.invoke(uris)
        onFiles = null
    }

    override fun openExternally(intent: Intent): Boolean = try {
        startActivity(intent)
        true
    } catch (_: ActivityNotFoundException) {
        false
    } catch (_: SecurityException) {
        false
    }

    override fun capturePage(onResult: (Bitmap?) -> Unit) {
        val view = geckoView
        if (view?.session == null) return onResult(null)
        runCatching { view.capturePixels().accept({ onResult(it) }, { onResult(null) }) }
            .onFailure { onResult(null) }
    }

    fun openDefaultBrowserSettings() {
        val role = if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            getSystemService(RoleManager::class.java)
                ?.takeIf { it.isRoleAvailable(RoleManager.ROLE_BROWSER) && !it.isRoleHeld(RoleManager.ROLE_BROWSER) }
                ?.createRequestRoleIntent(RoleManager.ROLE_BROWSER)
        } else {
            null
        }
        @Suppress("DEPRECATION")
        if (role != null) startActivityForResult(role, 1)
        else openExternally(Intent(Settings.ACTION_MANAGE_DEFAULT_APPS_SETTINGS))
    }
}
