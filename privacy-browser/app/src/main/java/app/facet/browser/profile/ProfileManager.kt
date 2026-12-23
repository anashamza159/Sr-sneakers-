package app.facet.browser.profile

import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import app.facet.browser.data.BrowserDatabase
import app.facet.browser.engine.ProfileStorage
import java.util.UUID

class InvalidProfileException(val report: ValidationReport) :
    Exception(report.errors.joinToString("\n") { "${it.field}: ${it.message}" })

/**
 * The only place profiles are created, changed or activated. Nothing here runs on its own: apart
 * from creating the first profile on a new install, every change comes from a user action.
 */
class ProfileManager(
    private val db: BrowserDatabase,
    private val storage: ProfileStorage,
    val facts: DeviceFacts,
    private val now: () -> Long = System::currentTimeMillis,
) {
    var profiles by mutableStateOf(emptyList<Profile>())
        private set

    /** The profile the running engine was started with. Fixed for the life of the process. */
    val active: Profile

    init {
        profiles = db.profiles()
        if (profiles.isEmpty()) {
            val first = newProfile("Default", ICONS.first(), COLORS.first(), ProfileTemplates.default)
            db.saveProfile(first)
            db.activateProfile(first.id, wipe = false, now = now())
            profiles = db.profiles()
        }
        val storedId = db.activeProfileId()
        active = profiles.firstOrNull { it.id == storedId } ?: profiles.first()
    }

    fun byId(id: String) = profiles.firstOrNull { it.id == id }

    fun validate(config: ProfileConfig) = validateProfileConfiguration(config, facts)

    fun create(name: String, icon: String, color: Int, config: ProfileConfig): Profile {
        requireValid(config)
        return newProfile(name, icon, color, config).also { save(it) }
    }

    /**
     * Saves changes. Returns true when the running engine still uses the old configuration and
     * has to restart for the change to apply.
     */
    fun update(profile: Profile): Boolean {
        requireValid(profile.config)
        val previous = byId(profile.id) ?: error("This profile no longer exists")
        save(profile)
        return profile.id == active.id && profile.config != previous.config
    }

    fun duplicate(id: String): Profile {
        val source = byId(id) ?: error("This profile no longer exists")
        val names = profiles.map { it.name }.toSet()
        val base = "${source.name} copy"
        val name = generateSequence(1) { it + 1 }.map { if (it == 1) base else "$base $it" }.first { it !in names }
        return newProfile(name, source.icon, source.color, source.config).also { save(it) }
    }

    /** Deletes the profile and its website data. The active profile's data is in use, so it is refused. */
    fun delete(id: String) {
        require(id != active.id) { "Switch to another profile before deleting this one" }
        db.deleteProfile(id)
        profiles = db.profiles()
        storage.wipe(id)
    }

    /** Records the switch. The caller then restarts the engine, which reads the stored choice. */
    fun activate(id: String, clearWebsiteData: Boolean) {
        val target = byId(id) ?: error("This profile no longer exists")
        requireValid(target.config)
        db.activateProfile(id, clearWebsiteData, now())
    }

    /** Called once per process, before the engine opens the profile's directory. */
    fun prepareActiveStorage() = with(active) {
        if (db.isWipePending(id)) {
            // Keep the marker if files are left, so the next start tries again.
            if (storage.wipe(id)) db.finishWipe(id)
        }
        storage.prepare(id)
    }

    private fun save(profile: Profile) {
        db.saveProfile(profile)
        profiles = db.profiles()
    }

    private fun requireValid(config: ProfileConfig) {
        val report = validate(config)
        if (!report.isValid) throw InvalidProfileException(report)
    }

    private fun newProfile(name: String, icon: String, color: Int, config: ProfileConfig) =
        Profile(UUID.randomUUID().toString(), cleanName(name), icon, color, config, now(), 0)

    companion object {
        val ICONS = listOf("person", "work", "shopping", "school", "travel", "game", "code", "heart", "star", "shield")
        val COLORS = listOf(0xFF5FD3B3, 0xFFF2A65A, 0xFF8FB8FF, 0xFFE98BB4, 0xFFC7D36F, 0xFFB79CF0, 0xFFF08A7B)
            .map { it.toInt() }

        fun cleanName(name: String) = name.trim().take(40).ifEmpty { "Profile" }
    }
}
