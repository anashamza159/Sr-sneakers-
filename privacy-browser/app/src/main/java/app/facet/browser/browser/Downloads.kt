package app.facet.browser.browser

import android.content.ContentValues
import android.content.Context
import android.net.Uri
import android.os.Build
import android.os.Environment
import android.os.Handler
import android.os.Looper
import android.provider.MediaStore
import android.webkit.URLUtil
import androidx.compose.runtime.mutableStateMapOf
import androidx.core.content.FileProvider
import app.facet.browser.data.BrowserDatabase
import app.facet.browser.data.DownloadStatus
import org.mozilla.geckoview.WebResponse
import java.io.File
import java.io.IOException
import java.io.OutputStream
import java.util.Locale
import java.util.concurrent.ConcurrentHashMap
import java.util.concurrent.Executors

/**
 * Saves files from the engine's own response stream. Android's DownloadManager is not used: it
 * would send a second request without the profile's cookies, user agent or tracking rules.
 */
class Downloads(private val context: Context, private val db: BrowserDatabase, private val profileId: String) {
    /** Bytes received so far for each running download. */
    val progress = mutableStateMapOf<Long, Long>()
    var onFinished: ((name: String, ok: Boolean) -> Unit)? = null

    private val workers = Executors.newFixedThreadPool(3)
    private val cancelled = ConcurrentHashMap.newKeySet<Long>()
    private val main = Handler(Looper.getMainLooper())

    val isActive get() = progress.isNotEmpty()

    /** Private downloads are saved but leave no entry in the list. */
    fun start(response: WebResponse, name: String, private: Boolean) {
        val mime = mimeOf(response)
        workers.execute {
            val id = if (private) -System.nanoTime() else db.addDownload(profileId, name, response.uri, mime, System.currentTimeMillis())
            main.post { progress[id] = 0 }
            var target: Target? = null
            var size = 0L
            val status = try {
                response.setReadTimeoutMillis(60_000)
                target = createTarget(name, mime)
                val body = response.body ?: throw IOException("No content")
                body.use { input ->
                    target.stream.use { output ->
                        val buffer = ByteArray(64 * 1024)
                        var reported = 0L
                        while (true) {
                            if (id in cancelled) throw InterruptedException()
                            val n = input.read(buffer)
                            if (n < 0) break
                            output.write(buffer, 0, n)
                            size += n
                            if (size - reported > 256 * 1024) {
                                reported = size
                                val now = size
                                main.post { if (id in progress) progress[id] = now }
                            }
                        }
                    }
                }
                val expected = header(response, "Content-Length")?.toLongOrNull()
                val encoded = header(response, "Content-Encoding") != null
                if (expected != null && !encoded && size < expected) throw IOException("Connection ended early")
                target.publish()
                DownloadStatus.DONE
            } catch (_: InterruptedException) {
                target?.discard()
                DownloadStatus.CANCELLED
            } catch (_: Exception) {
                target?.discard()
                DownloadStatus.FAILED
            }
            cancelled.remove(id)
            if (!private) db.updateDownload(id, target?.uri?.toString().takeIf { status == DownloadStatus.DONE }, size, status)
            main.post {
                progress.remove(id)
                if (status != DownloadStatus.CANCELLED) onFinished?.invoke(name, status == DownloadStatus.DONE)
            }
        }
    }

    fun cancel(id: Long) { cancelled += id }

    fun cancelAll() { cancelled += progress.keys }

    /** Deletes the saved file. */
    fun deleteFile(uri: String): Boolean =
        runCatching { context.contentResolver.delete(Uri.parse(uri), null, null) > 0 }.getOrDefault(false)

    private class Target(val uri: Uri, val stream: OutputStream, val publish: () -> Unit, val discard: () -> Unit)

    private fun createTarget(name: String, mime: String): Target {
        val resolver = context.contentResolver
        if (Build.VERSION.SDK_INT >= Build.VERSION_CODES.Q) {
            val values = ContentValues().apply {
                put(MediaStore.Downloads.DISPLAY_NAME, name)
                put(MediaStore.Downloads.MIME_TYPE, mime)
                put(MediaStore.Downloads.IS_PENDING, 1)
            }
            val uri = resolver.insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, values) ?: throw IOException("No storage")
            return Target(
                uri, resolver.openOutputStream(uri) ?: throw IOException("No storage"),
                publish = { resolver.update(uri, ContentValues().apply { put(MediaStore.Downloads.IS_PENDING, 0) }, null, null) },
                discard = { resolver.delete(uri, null, null) },
            )
        }
        // Android 8 and 9: the app's own downloads folder needs no storage permission.
        val dir = context.getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS) ?: throw IOException("No storage")
        val dot = name.lastIndexOf('.').takeIf { it > 0 } ?: name.length
        val file = generateSequence(0) { it + 1 }
            .map { File(dir, if (it == 0) name else name.substring(0, dot) + " ($it)" + name.substring(dot)) }
            .first { it.createNewFile() }
        val uri = FileProvider.getUriForFile(context, context.packageName + ".files", file)
        return Target(uri, file.outputStream(), publish = {}, discard = { file.delete() })
    }

    companion object {
        fun header(response: WebResponse, name: String): String? =
            response.headers.entries.firstOrNull { it.key.equals(name, ignoreCase = true) }?.value

        private fun mimeOf(response: WebResponse) =
            header(response, "Content-Type")?.substringBefore(';')?.trim()?.lowercase()
                ?.takeIf { Regex("[\\w.+-]+/[\\w.+-]+").matches(it) } ?: "application/octet-stream"

        /** A page picks this name, so path separators and hidden-file dots are removed. */
        fun fileName(response: WebResponse): String {
            val guessed = URLUtil.guessFileName(response.uri, header(response, "Content-Disposition"), mimeOf(response))
            return guessed.replace(Regex("[\\\\/:*?\"<>|\\p{Cntrl}]"), "_").trimStart('.', ' ', '_').take(120).ifEmpty { "download" }
        }

        fun readableSize(bytes: Long): String = when {
            bytes < 1024 -> "$bytes B"
            bytes < 1024 * 1024 -> "${bytes / 1024} KB"
            bytes < 1024L * 1024 * 1024 -> String.format(Locale.US, "%.1f MB", bytes / 1048576.0)
            else -> String.format(Locale.US, "%.2f GB", bytes / 1073741824.0)
        }
    }
}
