package app.facet.browser.profile

data class ProfileTemplate(
    val id: String,
    val name: String,
    val description: String,
    val config: ProfileConfig,
)

/**
 * WebGL names end in ", or similar" because that is how Firefox itself reports graphics chips.
 *
 * Each template is one complete, coherent configuration. Every template is a Firefox build,
 * because the engine underneath is Firefox's: its network handshake, JavaScript behaviour and
 * feature set would contradict any other browser name.
 *
 * Identity strings follow Firefox's own format (MDN, "Firefox user agent string reference").
 * Graphics names are from the list Firefox itself generalises real hardware to.
 */
object ProfileTemplates {
    const val DEVICE = "device"
    private const val V = Identity.ENGINE_TOKEN

    private fun androidIdentity(os: Int, phone: Boolean) = Identity(
        userAgent = "Mozilla/5.0 (Android $os; ${if (phone) "Mobile" else "Tablet"}; rv:$V) Gecko/$V Firefox/$V",
        platform = "Linux armv81",
        oscpu = "Linux armv81",
        appVersion = "5.0 (Android $os)",
    )

    private val windows = Identity(
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:$V) Gecko/20100101 Firefox/$V",
        "Win32", "Windows NT 10.0; Win64; x64", "5.0 (Windows)",
    )
    private val mac = Identity(
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:$V) Gecko/20100101 Firefox/$V",
        "MacIntel", "Intel Mac OS X 10.15", "5.0 (Macintosh)",
    )
    private val linux = Identity(
        "Mozilla/5.0 (X11; Linux x86_64; rv:$V) Gecko/20100101 Firefox/$V",
        "Linux x86_64", "Linux x86_64", "5.0 (X11)",
    )

    val all: List<ProfileTemplate> = listOf(
        ProfileTemplate(
            DEVICE, "This device",
            "Real values from this phone or tablet, with privacy protections on",
            ProfileConfig(DEVICE, DeviceClass.PHONE),
        ),
        ProfileTemplate(
            "android-phone", "Android phone",
            "Firefox for Android 15 on a 1080×2400 phone (414×920)",
            ProfileConfig(
                "android-phone", DeviceClass.PHONE, androidIdentity(15, true),
                ScreenSpec(414, 920, 2.6087), hardwareConcurrency = 8,
                webGlMode = WebGlMode.OVERRIDE, webGlVendor = "Qualcomm", webGlRenderer = "Adreno (TM) 650, or similar",
            ),
        ),
        ProfileTemplate(
            "android-compact", "Android phone, compact",
            "Firefox for Android 14 on a 360×800 phone",
            ProfileConfig(
                "android-compact", DeviceClass.PHONE, androidIdentity(14, true),
                ScreenSpec(360, 800, 3.0), hardwareConcurrency = 8,
                webGlMode = WebGlMode.OVERRIDE, webGlVendor = "ARM", webGlRenderer = "Mali-G51, or similar",
            ),
        ),
        ProfileTemplate(
            "android-tablet", "Android tablet",
            "Firefox for Android 14 on an 800×1280 tablet",
            ProfileConfig(
                "android-tablet", DeviceClass.TABLET, androidIdentity(14, false),
                ScreenSpec(800, 1280, 2.0), hardwareConcurrency = 8,
                webGlMode = WebGlMode.OVERRIDE, webGlVendor = "Qualcomm", webGlRenderer = "Adreno (TM) 650, or similar",
            ),
        ),
        ProfileTemplate(
            "desktop-windows", "Windows desktop",
            "Firefox on Windows, 1920×1080. Best on a tablet or in landscape",
            ProfileConfig(
                "desktop-windows", DeviceClass.DESKTOP, windows,
                ScreenSpec(1920, 1080, 1.0), hardwareConcurrency = 8, motionSensors = false,
                webGlMode = WebGlMode.OVERRIDE, webGlVendor = "Google Inc. (Intel)",
                webGlRenderer = "ANGLE (Intel, Intel(R) HD Graphics Direct3D11 vs_5_0 ps_5_0), or similar",
            ),
        ),
        ProfileTemplate(
            "desktop-mac", "Mac desktop",
            "Firefox on macOS, 1440×900. Best on a tablet or in landscape",
            ProfileConfig(
                "desktop-mac", DeviceClass.DESKTOP, mac,
                ScreenSpec(1440, 900, 2.0), hardwareConcurrency = 8, motionSensors = false,
                webGlMode = WebGlMode.OVERRIDE, webGlVendor = "Apple", webGlRenderer = "Apple M1, or similar",
            ),
        ),
        ProfileTemplate(
            "desktop-linux", "Linux desktop",
            "Firefox on Linux, 1920×1080. Best on a tablet or in landscape",
            ProfileConfig(
                "desktop-linux", DeviceClass.DESKTOP, linux,
                ScreenSpec(1920, 1080, 1.0), hardwareConcurrency = 8, motionSensors = false,
                webGlMode = WebGlMode.OVERRIDE, webGlVendor = "Intel",
                webGlRenderer = "Intel(R) HD Graphics 400, or similar",
            ),
        ),
    )

    fun byId(id: String): ProfileTemplate? = all.firstOrNull { it.id == id }

    /** Default for new installs and for "reset": real device values, protections on. */
    val default: ProfileConfig get() = byId(DEVICE)!!.config
}
