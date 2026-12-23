package app.facet.browser.engine

import android.content.Context
import android.util.Log
import java.io.File
import java.io.IOException

/**
 * Each profile owns one engine directory (cookies, localStorage, IndexedDB, Cache Storage,
 * service workers, permissions, certificates) and one cache directory. The engine is given
 * exactly one of them per process, so it has no path to another profile's data.
 */
class ProfileStorage(context: Context) {
    private val dataRoot = File(context.filesDir, "engine")
    private val cacheRoot = context.cacheDir

    /** Gecko names the cache folder after the data folder, so both are keyed by profile id. */
    fun dataDir(profileId: String) = File(dataRoot, checked(profileId))
    private fun cacheDir(profileId: String) = File(cacheRoot, checked(profileId))

    fun prepare(profileId: String): File = dataDir(profileId).also {
        if (!it.isDirectory && !it.mkdirs()) throw IOException("Cannot create storage for this profile")
    }

    /**
     * Deletes all website data of one profile. Must not be called for the profile the running
     * engine is using; the caller restarts first.
     */
    fun wipe(profileId: String): Boolean {
        val ok = listOf(dataDir(profileId), cacheDir(profileId))
            .map { !it.exists() || it.deleteRecursively() }
            .all { it }
        if (!ok) Log.e("ProfileStorage", "Could not delete everything for one profile")
        return ok
    }

    fun sizeBytes(profileId: String): Long =
        listOf(dataDir(profileId), cacheDir(profileId))
            .sumOf { dir -> dir.walkTopDown().filter { it.isFile }.sumOf { it.length() } }

    /** Ids are UUIDs made by this app. Anything else could escape the storage folder. */
    private fun checked(id: String): String {
        require(Regex("[0-9a-f-]{36}").matches(id)) { "Not a profile id" }
        return id
    }
}
