package app.facet.browser.data

import android.content.ContentValues
import android.content.Context
import android.database.Cursor
import android.database.sqlite.SQLiteDatabase
import android.database.sqlite.SQLiteOpenHelper
import app.facet.browser.profile.Profile
import app.facet.browser.profile.ProfileConfig
import app.facet.browser.profile.ProfileTemplates

data class Bookmark(val id: Long, val title: String, val url: String)
data class HistoryEntry(val id: Long, val title: String, val url: String, val visitedAt: Long)
data class SavedTab(val url: String, val title: String, val state: String?, val selected: Boolean)
enum class DownloadStatus { RUNNING, DONE, FAILED, CANCELLED }
data class DownloadEntry(
    val id: Long, val name: String, val url: String, val fileUri: String?, val mime: String,
    val size: Long, val status: DownloadStatus, val createdAt: Long,
)
/** Null means "use the global setting". */
data class SiteRules(val javaScript: Boolean? = null, val popups: Boolean? = null)

/** Everything except profiles is keyed by profile and removed with it. */
class BrowserDatabase(context: Context) : SQLiteOpenHelper(context, "facet.db", null, 1) {

    override fun onConfigure(db: SQLiteDatabase) {
        db.setForeignKeyConstraintsEnabled(true)
        db.enableWriteAheadLogging()
    }

    override fun onCreate(db: SQLiteDatabase) {
        val owner = "profile_id TEXT NOT NULL REFERENCES profiles(id) ON DELETE CASCADE"
        listOf(
            """CREATE TABLE profiles(id TEXT PRIMARY KEY, name TEXT NOT NULL, icon TEXT NOT NULL,
               color INTEGER NOT NULL, config TEXT NOT NULL, created_at INTEGER NOT NULL,
               last_used_at INTEGER NOT NULL, wipe_pending INTEGER NOT NULL DEFAULT 0)""",
            "CREATE TABLE meta(key TEXT PRIMARY KEY, value TEXT NOT NULL)",
            "CREATE TABLE bookmarks(id INTEGER PRIMARY KEY, $owner, title TEXT NOT NULL, url TEXT NOT NULL, created_at INTEGER NOT NULL, UNIQUE(profile_id, url))",
            "CREATE TABLE history(id INTEGER PRIMARY KEY, $owner, title TEXT NOT NULL, url TEXT NOT NULL, visited_at INTEGER NOT NULL, UNIQUE(profile_id, url))",
            "CREATE TABLE tabs(id INTEGER PRIMARY KEY, $owner, position INTEGER NOT NULL, url TEXT NOT NULL, title TEXT NOT NULL, state TEXT, selected INTEGER NOT NULL)",
            "CREATE TABLE downloads(id INTEGER PRIMARY KEY, $owner, name TEXT NOT NULL, url TEXT NOT NULL, file_uri TEXT, mime TEXT NOT NULL, size INTEGER NOT NULL, status TEXT NOT NULL, created_at INTEGER NOT NULL)",
            "CREATE TABLE site_rules($owner, host TEXT NOT NULL, javascript INTEGER, popups INTEGER, PRIMARY KEY(profile_id, host))",
        ).forEach(db::execSQL)
    }

    override fun onUpgrade(db: SQLiteDatabase, oldVersion: Int, newVersion: Int) = Unit

    private fun <T> query(sql: String, vararg args: Any, map: (Cursor) -> T): List<T> =
        readableDatabase.rawQuery(sql, args.map { it.toString() }.toTypedArray()).use { c ->
            buildList { while (c.moveToNext()) add(map(c)) }
        }

    private fun exec(sql: String, vararg args: Any?) = writableDatabase.execSQL(sql, args)

    private inline fun transaction(block: (SQLiteDatabase) -> Unit) {
        val db = writableDatabase
        db.beginTransaction()
        try {
            block(db)
            db.setTransactionSuccessful()
        } finally {
            db.endTransaction()
        }
    }

    // Profiles

    fun profiles(): List<Profile> = query(
        "SELECT id,name,icon,color,config,created_at,last_used_at FROM profiles ORDER BY created_at",
    ) {
        // A damaged row must not stop the browser from starting. The name tells the user.
        val config = runCatching { ProfileConfig.fromJson(it.getString(4)) }.getOrNull()
        Profile(it.getString(0), it.getString(1) + if (config == null) " (settings damaged)" else "",
            it.getString(2), it.getInt(3), config ?: ProfileTemplates.default, it.getLong(5), it.getLong(6))
    }

    /** Android 8 to 10 ship an SQLite without UPSERT, so update first and insert when needed. */
    fun saveProfile(p: Profile) = transaction { db ->
        val values = ContentValues().apply {
            put("name", p.name); put("icon", p.icon); put("color", p.color); put("config", p.config.toJson())
        }
        if (db.update("profiles", values, "id=?", arrayOf(p.id)) == 0) {
            values.put("id", p.id)
            values.put("created_at", p.createdAt)
            values.put("last_used_at", p.lastUsedAt)
            db.insertOrThrow("profiles", null, values)
        }
    }

    fun deleteProfile(id: String) = exec("DELETE FROM profiles WHERE id=?", id)

    fun activeProfileId(): String? =
        query("SELECT value FROM meta WHERE key='active_profile'") { it.getString(0) }.firstOrNull()

    /** Changes the active profile and, if asked, marks only that profile's data for deletion. */
    fun activateProfile(id: String, wipe: Boolean, now: Long) = transaction { db ->
        db.execSQL("INSERT OR REPLACE INTO meta(key,value) VALUES('active_profile',?)", arrayOf(id))
        db.execSQL("UPDATE profiles SET last_used_at=? WHERE id=?", arrayOf<Any>(now, id))
        if (wipe) db.execSQL("UPDATE profiles SET wipe_pending=1 WHERE id=?", arrayOf(id))
    }

    fun isWipePending(id: String): Boolean =
        query("SELECT wipe_pending FROM profiles WHERE id=?", id) { it.getInt(0) == 1 }.firstOrNull() == true

    /** Open tabs hold page state such as form text, so they go together with website data. */
    fun finishWipe(id: String) = transaction { db ->
        db.execSQL("DELETE FROM tabs WHERE profile_id=?", arrayOf(id))
        db.execSQL("UPDATE profiles SET wipe_pending=0 WHERE id=?", arrayOf(id))
    }

    // Bookmarks

    fun bookmarks(profile: String) =
        query("SELECT id,title,url FROM bookmarks WHERE profile_id=? ORDER BY created_at DESC", profile) {
            Bookmark(it.getLong(0), it.getString(1), it.getString(2))
        }

    fun addBookmark(profile: String, title: String, url: String, now: Long) = exec(
        "INSERT OR IGNORE INTO bookmarks(profile_id,title,url,created_at) VALUES(?,?,?,?)", profile, title, url, now)

    fun renameBookmark(id: Long, title: String) = exec("UPDATE bookmarks SET title=? WHERE id=?", title, id)

    fun removeBookmark(profile: String, url: String) =
        exec("DELETE FROM bookmarks WHERE profile_id=? AND url=?", profile, url)

    // History

    fun recordVisit(profile: String, title: String, url: String, now: Long) = exec(
        "INSERT OR REPLACE INTO history(profile_id,title,url,visited_at) VALUES(?,?,?,?)", profile, title, url, now)

    fun updateTitle(profile: String, url: String, title: String) =
        exec("UPDATE history SET title=? WHERE profile_id=? AND url=?", title, profile, url)

    fun history(profile: String, filter: String = "", limit: Int = 500): List<HistoryEntry> {
        val like = "%" + filter.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        return query(
            """SELECT id,title,url,visited_at FROM history WHERE profile_id=?
               AND (title LIKE ? ESCAPE '\' OR url LIKE ? ESCAPE '\') ORDER BY visited_at DESC LIMIT $limit""",
            profile, like, like,
        ) { HistoryEntry(it.getLong(0), it.getString(1), it.getString(2), it.getLong(3)) }
    }

    fun removeHistory(id: Long) = exec("DELETE FROM history WHERE id=?", id)
    fun clearHistory(profile: String) = exec("DELETE FROM history WHERE profile_id=?", profile)

    // Tabs

    fun tabs(profile: String) =
        query("SELECT url,title,state,selected FROM tabs WHERE profile_id=? ORDER BY position", profile) {
            SavedTab(it.getString(0), it.getString(1), it.getString(2), it.getInt(3) == 1)
        }

    fun saveTabs(profile: String, tabs: List<SavedTab>) = transaction { db ->
        db.execSQL("DELETE FROM tabs WHERE profile_id=?", arrayOf(profile))
        tabs.forEachIndexed { i, t ->
            db.execSQL("INSERT INTO tabs(profile_id,position,url,title,state,selected) VALUES(?,?,?,?,?,?)",
                arrayOf<Any?>(profile, i, t.url, t.title, t.state, if (t.selected) 1 else 0))
        }
    }

    // Downloads

    fun downloads(profile: String) = query(
        "SELECT id,name,url,file_uri,mime,size,status,created_at FROM downloads WHERE profile_id=? ORDER BY created_at DESC", profile,
    ) {
        DownloadEntry(it.getLong(0), it.getString(1), it.getString(2), it.getString(3), it.getString(4),
            it.getLong(5), DownloadStatus.valueOf(it.getString(6)), it.getLong(7))
    }

    fun addDownload(profile: String, name: String, url: String, mime: String, now: Long): Long =
        writableDatabase.insertOrThrow("downloads", null, ContentValues().apply {
            put("profile_id", profile); put("name", name); put("url", url); put("mime", mime)
            put("size", 0); put("status", DownloadStatus.RUNNING.name); put("created_at", now)
        })

    fun updateDownload(id: Long, fileUri: String?, size: Long, status: DownloadStatus) =
        exec("UPDATE downloads SET file_uri=?, size=?, status=? WHERE id=?", fileUri, size, status.name, id)

    /** Downloads cannot outlive the process, so any still marked running were cut off. */
    fun failInterruptedDownloads() =
        exec("UPDATE downloads SET status='FAILED' WHERE status='RUNNING'")

    fun removeDownload(id: Long) = exec("DELETE FROM downloads WHERE id=?", id)

    // Per-site rules

    fun siteRules(profile: String): Map<String, SiteRules> =
        query("SELECT host,javascript,popups FROM site_rules WHERE profile_id=?", profile) {
            it.getString(0) to SiteRules(it.boolOrNull(1), it.boolOrNull(2))
        }.toMap()

    fun saveSiteRules(profile: String, host: String, rules: SiteRules) =
        if (rules == SiteRules()) {
            exec("DELETE FROM site_rules WHERE profile_id=? AND host=?", profile, host)
        } else {
            exec("INSERT OR REPLACE INTO site_rules(profile_id,host,javascript,popups) VALUES(?,?,?,?)",
                profile, host, rules.javaScript?.toInt(), rules.popups?.toInt())
        }

    private fun Boolean.toInt() = if (this) 1 else 0
    private fun Cursor.boolOrNull(i: Int) = if (isNull(i)) null else getInt(i) == 1
}
