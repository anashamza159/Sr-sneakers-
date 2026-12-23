package app.facet.browser.profile

enum class SupportCategory(val label: String, val detail: String) {
    CONFIGURABLE("Set by the profile", "The engine reports the profile's value to pages, workers and, where it applies, in network requests."),
    PROTECTION("Privacy protections", "Limits or blurs what pages can read. It does not present another value."),
    ACTUAL("Always real", "Pages see this device's or this engine's true value."),
    UNCHANGEABLE("Outside the browser's control", "Decided by the engine build, the operating system or the network. No setting here affects it."),
}

data class PropertyInfo(val name: String, val category: SupportCategory, val detail: String)

/** Used by the "What can be changed" screen, the profile view and the documentation. */
object PropertySupport {
    val all = listOf(
        PropertyInfo("User agent", SupportCategory.CONFIGURABLE, "Page, workers and the HTTP header. Firefox names only."),
        PropertyInfo("Platform, OS and app version", SupportCategory.CONFIGURABLE, "Moves together with the user agent."),
        PropertyInfo("Screen size and pixel ratio", SupportCategory.CONFIGURABLE, "The page area is limited so a window is never larger than its screen."),
        PropertyInfo("Languages", SupportCategory.CONFIGURABLE, "navigator.languages, Accept-Language and date and number formats."),
        PropertyInfo("Time zone", SupportCategory.CONFIGURABLE, "Date and Intl everywhere. It does not change your IP address."),
        PropertyInfo("Touch and pointer type", SupportCategory.CONFIGURABLE, "Follows the device type."),
        PropertyInfo("Processor count", SupportCategory.CONFIGURABLE, "Can be lowered, never raised above the real count."),
        PropertyInfo("Graphics vendor and renderer", SupportCategory.CONFIGURABLE, "Names only. Limits, extensions and rendering stay real. Unknown names are reported as Generic Renderer."),
        PropertyInfo("Canvas readout", SupportCategory.PROTECTION, "Randomised or blocked."),
        PropertyInfo("WebRTC addresses", SupportCategory.PROTECTION, "Local addresses masked or hidden, relay only, or off."),
        PropertyInfo("Location", SupportCategory.PROTECTION, "Allowed per site or blocked. A made-up location is not supported."),
        PropertyInfo("Motion sensors", SupportCategory.PROTECTION, "On or off."),
        PropertyInfo("Trackers and cross-site cookies", SupportCategory.PROTECTION, "Set in Settings, Privacy."),
        PropertyInfo("Device memory", SupportCategory.ACTUAL, "Not supported: Firefox's engine never exposes navigator.deviceMemory, so there is nothing to set."),
        PropertyInfo("Fonts", SupportCategory.ACTUAL, "This device's installed fonts can be measured."),
        PropertyInfo("Graphics limits and speed", SupportCategory.ACTUAL, "WebGL limits, extensions, pixels and timing come from the real chip."),
        PropertyInfo("Audio processing", SupportCategory.ACTUAL, "Output of Web Audio depends on the engine build and processor."),
        PropertyInfo("Screen orientation", SupportCategory.ACTUAL, "Follows how you hold the device, even in a desktop profile."),
        PropertyInfo("TLS handshake and HTTP/2 or HTTP/3 behaviour", SupportCategory.UNCHANGEABLE, "Always Firefox's own, including header order."),
        PropertyInfo("TCP/IP behaviour", SupportCategory.UNCHANGEABLE, "Comes from Android's kernel and your VPN."),
        PropertyInfo("IP address and network", SupportCategory.UNCHANGEABLE, "Controlled by your VPN app, never by a profile."),
        PropertyInfo("Accounts you sign in to", SupportCategory.UNCHANGEABLE, "A site knows you by your account in any profile."),
        PropertyInfo("Hardware identifiers", SupportCategory.UNCHANGEABLE, "Not exposed to pages. Other apps on the phone are unaffected."),
    )
}
