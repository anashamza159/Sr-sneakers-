package app.facet.browser.profile

import java.util.Locale
import kotlin.math.abs
import kotlin.math.roundToInt

enum class Severity { ERROR, WARNING }

data class Issue(val severity: Severity, val field: String, val message: String)

data class ValidationReport(val issues: List<Issue>) {
    val errors get() = issues.filter { it.severity == Severity.ERROR }
    val warnings get() = issues.filter { it.severity == Severity.WARNING }
    val isValid get() = errors.isEmpty()
}

/** Facts about the real device and engine that a configuration is checked against. */
data class DeviceFacts(
    val engineMajor: Int,
    val realCpuCount: Int,
    val knownTimezones: Set<String>,
    /** ISO country code to the time zones used there. Empty when unknown. */
    val zonesForCountry: (String) -> Set<String> = { emptySet() },
)

private enum class OsFamily { ANDROID, WINDOWS, MAC, LINUX }

/**
 * Checks required fields and the relationships between fields. Errors stop a profile from being
 * saved or activated; warnings are shown but allowed.
 */
fun validateProfileConfiguration(config: ProfileConfig, facts: DeviceFacts): ValidationReport {
    val issues = mutableListOf<Issue>()
    fun error(field: String, message: String) { issues += Issue(Severity.ERROR, field, message) }
    fun warn(field: String, message: String) { issues += Issue(Severity.WARNING, field, message) }

    val os = config.identity?.let { checkIdentity(it, config, facts, ::error, ::warn) }
    checkScreen(config, ::error, ::warn)
    checkLanguages(config.languages, ::error, ::warn)

    config.timezone?.let { tz ->
        if (tz !in facts.knownTimezones) {
            error("Time zone", "\"$tz\" is not a known time zone. Use a name such as Europe/Paris.")
        } else {
            val country = config.languages.firstOrNull()?.let { Locale.forLanguageTag(it).country }.orEmpty()
            val zones = if (country.isEmpty()) emptySet() else facts.zonesForCountry(country)
            if (zones.isNotEmpty() && tz !in zones) {
                warn("Time zone", "$tz is not used in the region of ${config.languages.first()}. This is normal when travelling, but it is an unusual combination.")
            }
        }
    }

    config.hardwareConcurrency?.let { n ->
        when {
            n !in 1..32 -> error("Processor count", "Must be between 1 and 32.")
            n > facts.realCpuCount -> warn("Processor count",
                "The engine can only lower this value. Pages will see ${facts.realCpuCount}, not $n.")
            n > 1 && n % 2 != 0 -> warn("Processor count", "Odd processor counts are rare.")
        }
    }

    if (config.webGlMode == WebGlMode.OVERRIDE) checkGraphics(config, os, ::error, ::warn)

    if (config.motionSensors && config.deviceClass == DeviceClass.DESKTOP) {
        warn("Motion sensors", "Desktop computers do not report motion. Turn sensors off for this profile.")
    }
    if (config.webRtcPolicy == WebRtcPolicy.STANDARD) {
        warn("WebRTC", "Pages can learn every public address you use, including outside a split-tunnel VPN.")
    }
    return ValidationReport(issues)
}

private fun checkIdentity(
    id: Identity,
    config: ProfileConfig,
    facts: DeviceFacts,
    error: (String, String) -> Unit,
    warn: (String, String) -> Unit,
): OsFamily? {
    val field = "User agent"
    val all = listOf(id.userAgent, id.platform, id.oscpu, id.appVersion)
    if (all.any { it.isBlank() }) {
        error(field, "User agent, platform, OS and app version must all be filled in.")
        return null
    }
    if (all.any { s -> s.length > 256 || s.any { it.code < 32 || it.code > 126 } }) {
        error(field, "Only plain text up to 256 characters is allowed.")
        return null
    }
    val ua = id.resolvedUserAgent(facts.engineMajor)
    if (Regex("Chrome|Chromium|CriOS|Safari|Edg|OPR|Trident", RegexOption.IGNORE_CASE).containsMatchIn(ua)) {
        error(field, "This engine is Firefox's. Its network handshake and features would contradict a Chrome or Safari name.")
        return null
    }
    val match = Regex("""^Mozilla/5\.0 \((.+); rv:(\d+)\.0\) Gecko/(\S+) Firefox/(\d+)\.0$""").find(ua)
    if (match == null) {
        error(field, "Not in Firefox's format: Mozilla/5.0 (system; rv:N.0) Gecko/… Firefox/N.0")
        return null
    }
    val (system, rv, gecko, firefox) = match.destructured
    if (rv != firefox) error(field, "The rv: number ($rv) and Firefox/ number ($firefox) must match.")
    if (firefox.toIntOrNull() != facts.engineMajor) {
        warn(field, "Claims Firefox $firefox, but the engine is ${facts.engineMajor}. Use {version} to stay in step after updates.")
    }

    val os = when {
        system.startsWith("Android ") -> OsFamily.ANDROID
        system.startsWith("Windows NT ") -> OsFamily.WINDOWS
        system.startsWith("Macintosh; ") -> OsFamily.MAC
        system.startsWith("X11; ") -> OsFamily.LINUX
        else -> {
            error(field, "Unknown operating system \"$system\".")
            return null
        }
    }

    val expectedGecko = if (os == OsFamily.ANDROID) "$rv.0" else "20100101"
    if (gecko != expectedGecko) error(field, "On this system the Gecko/ part must be $expectedGecko.")

    val isDesktopOs = os != OsFamily.ANDROID
    if (isDesktopOs != (config.deviceClass == DeviceClass.DESKTOP)) {
        error("Device type", "The user agent names ${osName(os)}, which does not fit a ${config.deviceClass.label.lowercase()}.")
    }
    if (os == OsFamily.ANDROID) {
        val mobile = system.endsWith("; Mobile")
        if (config.deviceClass == DeviceClass.PHONE && !mobile) error(field, "A phone's user agent must say Mobile.")
        if (config.deviceClass == DeviceClass.TABLET && !system.endsWith("; Tablet")) {
            error(field, "A tablet's user agent must say Tablet.")
        }
    }

    val platformOk = when (os) {
        OsFamily.ANDROID -> id.platform.startsWith("Linux a")
        OsFamily.WINDOWS -> id.platform == "Win32"
        OsFamily.MAC -> id.platform == "MacIntel"
        OsFamily.LINUX -> id.platform == "Linux x86_64"
    }
    if (!platformOk) error("Platform", "\"${id.platform}\" contradicts a user agent that names ${osName(os)}.")

    val oscpuOk = when (os) {
        OsFamily.ANDROID -> id.oscpu == id.platform
        OsFamily.WINDOWS -> system.startsWith(id.oscpu) && id.oscpu.startsWith("Windows NT")
        OsFamily.MAC -> system.endsWith(id.oscpu) && id.oscpu.startsWith("Intel Mac OS X")
        OsFamily.LINUX -> id.oscpu == id.platform
    }
    if (!oscpuOk) error("OS", "\"${id.oscpu}\" contradicts the user agent.")

    val expectedApp = "5.0 (" + (if (os == OsFamily.ANDROID) system.substringBefore(';') else when (os) {
        OsFamily.WINDOWS -> "Windows"
        OsFamily.MAC -> "Macintosh"
        else -> "X11"
    }) + ")"
    if (id.appVersion != expectedApp) error("App version", "Must be \"$expectedApp\" for this user agent.")

    if (config.screen == null && isDesktopOs) error("Screen", "A desktop profile needs a desktop screen size.")
    return os
}

private fun osName(os: OsFamily) = when (os) {
    OsFamily.ANDROID -> "Android"
    OsFamily.WINDOWS -> "Windows"
    OsFamily.MAC -> "macOS"
    OsFamily.LINUX -> "Linux"
}

private fun checkScreen(config: ProfileConfig, error: (String, String) -> Unit, warn: (String, String) -> Unit) {
    if (config.deviceClass == DeviceClass.DESKTOP && config.identity == null) {
        error("Device type", "A desktop profile needs a desktop user agent.")
    }
    val s = config.screen ?: return
    if (!s.pixelRatio.isFinite() || s.width <= 0 || s.height <= 0) {
        error("Screen", "Width, height and pixel ratio must be positive numbers.")
        return
    }
    val short = minOf(s.width, s.height)
    val long = maxOf(s.width, s.height)
    val ratio = long.toDouble() / short
    when (config.deviceClass) {
        DeviceClass.PHONE -> {
            if (s.width > s.height) error("Screen", "A phone's width must be smaller than its height.")
            if (short !in 320..480 || long !in 560..1100) error("Screen", "Phone screens are 320–480 wide and 560–1100 high in CSS pixels.")
            if (s.pixelRatio !in 1.5..4.0) error("Pixel ratio", "Phones use a pixel ratio between 1.5 and 4.")
        }
        DeviceClass.TABLET -> {
            if (short !in 580..1100 || long !in 900..1500) error("Screen", "Tablet screens are 580–1100 by 900–1500 in CSS pixels.")
            if (s.pixelRatio !in 1.0..3.0) error("Pixel ratio", "Tablets use a pixel ratio between 1 and 3.")
        }
        DeviceClass.DESKTOP -> {
            if (s.width < s.height) error("Screen", "A desktop screen's width must be larger than its height.")
            if (s.width !in 1024..3840 || s.height !in 640..2160) error("Screen", "Desktop screens are 1024–3840 by 640–2160.")
            if (s.pixelRatio !in 1.0..2.5) error("Pixel ratio", "Desktops use a pixel ratio between 1 and 2.5.")
        }
    }
    if (ratio > 2.5) error("Screen", "The screen is too long and narrow to be a real device.")
    val reported = engineRatio(s.pixelRatio)
    if (abs(reported - s.pixelRatio) > 0.001) {
        warn("Pixel ratio", String.format(
            Locale.US, "The engine rounds this to %.4f, so pages will see %d×%d.", reported, (s.physicalWidth / reported).roundToInt(), (s.physicalHeight / reported).roundToInt()))
    }
}

/** Gecko measures in sixtieths of a CSS pixel, so it can only use ratios of 60 divided by a whole number. */
private fun engineRatio(ratio: Double) = 60.0 / (60.0 / ratio).roundToInt().coerceAtLeast(1)

private fun checkLanguages(
    languages: List<String>,
    error: (String, String) -> Unit,
    warn: (String, String) -> Unit,
) {
    val field = "Languages"
    if (languages.isEmpty()) return
    languages.firstOrNull { !Regex("[a-z]{2,3}(-[A-Z]{2})?").matches(it) }?.let {
        error(field, "\"$it\" is not a language tag such as en-US or fr.")
        return
    }
    if (languages.toSet().size != languages.size) error(field, "The same language is listed twice.")
    val first = languages.first()
    if ('-' in first && first.substringBefore('-') !in languages) {
        warn(field, "Browsers normally list ${first.substringBefore('-')} after $first.")
    }
}

private fun checkGraphics(
    config: ProfileConfig, os: OsFamily?, error: (String, String) -> Unit, warn: (String, String) -> Unit,
) {
    val field = "WebGL"
    val vendor = config.webGlVendor
    val renderer = config.webGlRenderer
    if (vendor.isBlank() || renderer.isBlank()) {
        error(field, "Enter both a vendor and a renderer, or use the engine default.")
        return
    }
    if ((vendor + renderer).let { s -> s.length > 256 || s.any { it.code < 32 || it.code > 126 } }) {
        error(field, "Only plain text up to 256 characters is allowed.")
        return
    }
    val mobileGpu = Regex("Adreno|Mali|PowerVR|Xclipse").containsMatchIn(renderer)
    val required = when {
        "Direct3D" in renderer -> OsFamily.WINDOWS
        renderer.startsWith("Apple") -> OsFamily.MAC
        "Mesa" in renderer -> OsFamily.LINUX
        mobileGpu -> OsFamily.ANDROID
        else -> null
    }
    // Without an identity override the profile presents this device, which runs Android.
    val actual = os ?: if (config.identity == null) OsFamily.ANDROID else return
    if (required != null && required != actual) {
        error(field, "\"$renderer\" is ${osName(required)} graphics, but this profile is ${osName(actual)}.")
    } else if (required == null && actual != OsFamily.LINUX) {
        error(field, "\"$renderer\" is not a graphics name used on ${osName(actual)}.")
    }
    val vendorOk = when {
        "Adreno" in renderer -> vendor == "Qualcomm"
        "Mali" in renderer -> vendor == "ARM"
        "Direct3D" in renderer -> vendor.startsWith("Google Inc.")
        renderer.startsWith("Apple") -> vendor == "Apple"
        else -> true
    }
    if (ProfileTemplates.all.none { it.config.webGlRenderer == renderer }) {
        warn(field, "The engine groups graphics chips into families, so pages may see another name. Check it under Settings, Check what pages see.")
    }
    if (!vendorOk) error(field, "Vendor \"$vendor\" does not make \"$renderer\".")
}
