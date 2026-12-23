package app.facet.browser.profile

import org.json.JSONArray
import org.json.JSONObject
import kotlin.math.roundToInt

enum class DeviceClass(val label: String) { PHONE("Phone"), TABLET("Tablet"), DESKTOP("Desktop") }

enum class WebGlMode(val label: String, val detail: String) {
    ENGINE("Engine default", "The engine reports a generalised graphics name"),
    OVERRIDE("Profile values", "Report the graphics vendor and renderer below"),
    DISABLED("Off", "Pages cannot use WebGL. Maps and 3D content may break"),
}

enum class CanvasMode(val label: String, val detail: String) {
    STANDARD("Standard", "No protection. The same picture on every visit, so sites can recognise it"),
    RANDOMIZE("Randomise", "Adds slight noise to canvas readouts, with a new key each session and site"),
    BLOCK("Block readout", "Pages can draw but read back meaningless data. Some editors break"),
}

enum class WebRtcPolicy(val label: String, val detail: String) {
    STANDARD("Standard", "Full WebRTC. Local addresses are masked with random .local names"),
    HIDE_LOCAL("Hide local network", "Default route only, with no local address candidates. Pages can still learn your public or VPN address"),
    RELAY_ONLY("Relay only", "Only relayed (TURN) connections. Direct calls fail, and no address of yours is exposed"),
    DISABLED("Off", "WebRTC is removed from pages. Video calls will not work"),
}

enum class LocationPolicy(val label: String, val detail: String) {
    ASK("Ask each site", "Sites can request this device's real location"),
    BLOCK("Always block", "Location requests are refused without asking"),
}

/** Values that identify the platform. They only make sense together, so they are one unit. */
data class Identity(
    /** May contain [ENGINE_TOKEN], which becomes the engine's own version when applied. */
    val userAgent: String,
    val platform: String,
    val oscpu: String,
    val appVersion: String,
) {
    fun resolvedUserAgent(engineMajor: Int) = userAgent.replace(ENGINE_TOKEN, "$engineMajor.0")

    companion object {
        const val ENGINE_TOKEN = "{version}"
    }
}

/** Screen size in CSS pixels plus the ratio of physical to CSS pixels. */
data class ScreenSpec(val width: Int, val height: Int, val pixelRatio: Double) {
    val physicalWidth get() = (width * pixelRatio).roundToInt()
    val physicalHeight get() = (height * pixelRatio).roundToInt()
}

/**
 * A profile's browser configuration. A null value means "leave the engine alone", so the page
 * sees the real value for this device.
 */
data class ProfileConfig(
    val templateId: String,
    val deviceClass: DeviceClass,
    val identity: Identity? = null,
    val screen: ScreenSpec? = null,
    val languages: List<String> = emptyList(),
    val timezone: String? = null,
    val hardwareConcurrency: Int? = null,
    val webGlMode: WebGlMode = WebGlMode.ENGINE,
    val webGlVendor: String = "",
    val webGlRenderer: String = "",
    val canvasMode: CanvasMode = CanvasMode.RANDOMIZE,
    val webRtcPolicy: WebRtcPolicy = WebRtcPolicy.HIDE_LOCAL,
    val locationPolicy: LocationPolicy = LocationPolicy.ASK,
    val motionSensors: Boolean = true,
) {
    fun toJson(): String = JSONObject().apply {
        put("schema", 1)
        put("templateId", templateId)
        put("deviceClass", deviceClass.name)
        identity?.let {
            put("identity", JSONObject()
                .put("userAgent", it.userAgent).put("platform", it.platform)
                .put("oscpu", it.oscpu).put("appVersion", it.appVersion))
        }
        screen?.let {
            put("screen", JSONObject()
                .put("width", it.width).put("height", it.height).put("pixelRatio", it.pixelRatio))
        }
        put("languages", JSONArray(languages))
        timezone?.let { put("timezone", it) }
        hardwareConcurrency?.let { put("hardwareConcurrency", it) }
        put("webGlMode", webGlMode.name)
        put("webGlVendor", webGlVendor)
        put("webGlRenderer", webGlRenderer)
        put("canvasMode", canvasMode.name)
        put("webRtcPolicy", webRtcPolicy.name)
        put("locationPolicy", locationPolicy.name)
        put("motionSensors", motionSensors)
    }.toString()

    /** One line for profile cards. */
    fun summary(): String = listOf(
        ProfileTemplates.byId(templateId)?.name ?: "Custom",
        screen?.let { "${it.width}×${it.height}" } ?: "device screen",
        languages.firstOrNull() ?: "device language",
        timezone ?: "device time zone",
    ).joinToString(" · ")

    companion object {
        /** Throws if the stored text is damaged; callers must surface that, never guess a value. */
        fun fromJson(text: String): ProfileConfig {
            val o = JSONObject(text)
            return ProfileConfig(
                templateId = o.getString("templateId"),
                deviceClass = DeviceClass.valueOf(o.getString("deviceClass")),
                identity = o.optJSONObject("identity")?.let {
                    Identity(it.getString("userAgent"), it.getString("platform"),
                        it.getString("oscpu"), it.getString("appVersion"))
                },
                screen = o.optJSONObject("screen")?.let {
                    ScreenSpec(it.getInt("width"), it.getInt("height"), it.getDouble("pixelRatio"))
                },
                languages = o.getJSONArray("languages").let { a -> List(a.length()) { a.getString(it) } },
                timezone = if (o.has("timezone")) o.getString("timezone") else null,
                hardwareConcurrency =
                    if (o.has("hardwareConcurrency")) o.getInt("hardwareConcurrency") else null,
                webGlMode = WebGlMode.valueOf(o.getString("webGlMode")),
                webGlVendor = o.getString("webGlVendor"),
                webGlRenderer = o.getString("webGlRenderer"),
                canvasMode = CanvasMode.valueOf(o.getString("canvasMode")),
                webRtcPolicy = WebRtcPolicy.valueOf(o.getString("webRtcPolicy")),
                locationPolicy = LocationPolicy.valueOf(o.getString("locationPolicy")),
                motionSensors = o.getBoolean("motionSensors"),
            )
        }
    }
}

data class Profile(
    val id: String,
    val name: String,
    val icon: String,
    val color: Int,
    val config: ProfileConfig,
    val createdAt: Long,
    val lastUsedAt: Long,
)
