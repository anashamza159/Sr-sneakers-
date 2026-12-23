package app.facet.browser

import app.facet.browser.browser.UrlInput
import app.facet.browser.data.SearchEngine
import app.facet.browser.engine.EngineConfig
import app.facet.browser.profile.CanvasMode
import app.facet.browser.profile.DeviceClass
import app.facet.browser.profile.DeviceFacts
import app.facet.browser.profile.ProfileConfig
import app.facet.browser.profile.ProfileTemplates
import app.facet.browser.profile.ScreenSpec
import app.facet.browser.profile.WebGlMode
import app.facet.browser.profile.WebRtcPolicy
import app.facet.browser.profile.validateProfileConfiguration
import org.junit.Assert.assertEquals
import org.junit.Assert.assertFalse
import org.junit.Assert.assertTrue
import org.junit.Test
import org.yaml.snakeyaml.Yaml

class ProfileValidationTest {
    private val facts = DeviceFacts(162, 8, setOf("Europe/Paris", "Asia/Tokyo", "America/New_York")) {
        mapOf("FR" to setOf("Europe/Paris"), "JP" to setOf("Asia/Tokyo"))[it].orEmpty()
    }
    private fun template(id: String) = ProfileTemplates.byId(id)!!.config
    private fun check(c: ProfileConfig) = validateProfileConfiguration(c, facts)
    private fun assertRejected(field: String, c: ProfileConfig) {
        val report = check(c)
        assertTrue("expected an error in $field, got ${report.issues}", report.errors.any { it.field == field })
    }

    @Test fun `every template is valid without warnings`() {
        ProfileTemplates.all.forEach { assertEquals(it.id, emptyList<Any>(), check(it.config).issues) }
    }

    @Test fun `a pixel ratio the engine would round is announced`() {
        val report = check(template("android-phone").copy(screen = ScreenSpec(412, 915, 2.625)))
        assertTrue(report.isValid)
        assertEquals("The engine rounds this to 2.6087, so pages will see 415×921.", report.warnings.single().message)
    }

    @Test fun `config survives saving and loading`() {
        ProfileTemplates.all.forEach { assertEquals(it.config, ProfileConfig.fromJson(it.config.toJson())) }
        val c = template("android-phone").copy(languages = listOf("fr-FR", "fr"), timezone = "Europe/Paris",
            canvasMode = CanvasMode.BLOCK, webRtcPolicy = WebRtcPolicy.RELAY_ONLY)
        assertEquals(c, ProfileConfig.fromJson(c.toJson()))
    }

    @Test fun `mobile device cannot claim Windows`() {
        val windows = template("desktop-windows")
        assertRejected("Device type", windows.copy(deviceClass = DeviceClass.PHONE, screen = ScreenSpec(412, 915, 2.6)))
        assertRejected("Screen", windows.copy(screen = ScreenSpec(412, 915, 2.6)))
        assertRejected("Screen", windows.copy(screen = null))
    }

    @Test fun `platform must match user agent`() {
        val phone = template("android-phone")
        assertRejected("Platform", phone.copy(identity = phone.identity!!.copy(platform = "Win32")))
        assertRejected("OS", phone.copy(identity = phone.identity!!.copy(oscpu = "Intel Mac OS X 10.15")))
        assertRejected("App version", phone.copy(identity = phone.identity!!.copy(appVersion = "5.0 (Windows)")))
    }

    @Test fun `other browser engines and malformed names are rejected`() {
        val phone = template("android-phone")
        fun ua(s: String) = phone.copy(identity = phone.identity!!.copy(userAgent = s))
        assertRejected("User agent", ua("Mozilla/5.0 (Linux; Android 15) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0.0.0 Mobile Safari/537.36"))
        assertRejected("User agent", ua(""))
        assertRejected("User agent", ua("Mozilla/5.0 (Android 15; Mobile; rv:162.0) Gecko/162.0 Firefox/161.0"))
        assertRejected("User agent", ua("Mozilla/5.0 (Android 15; Mobile; rv:162.0) Gecko/162.0 Firefox/162.0\r\nX-Evil: 1"))
        assertRejected("User agent", ua("Mozilla/5.0 (Android 15; Tablet; rv:162.0) Gecko/162.0 Firefox/162.0"))
        val old = check(ua("Mozilla/5.0 (Android 15; Mobile; rv:150.0) Gecko/150.0 Firefox/150.0"))
        assertTrue(old.isValid && old.warnings.isNotEmpty())
    }

    @Test fun `graphics must belong to the operating system`() {
        val phone = template("android-phone")
        assertRejected("WebGL", phone.copy(webGlVendor = "Apple", webGlRenderer = "Apple M1"))
        assertRejected("WebGL", phone.copy(webGlVendor = "ARM"))
        assertRejected("WebGL", phone.copy(webGlRenderer = ""))
        assertRejected("WebGL", template("desktop-mac").copy(webGlVendor = "Qualcomm", webGlRenderer = "Adreno (TM) 650"))
        assertRejected("WebGL", ProfileTemplates.default.copy(webGlMode = WebGlMode.OVERRIDE, webGlVendor = "Apple", webGlRenderer = "Apple M1"))
    }

    @Test fun `screen limits`() {
        val phone = template("android-phone")
        assertRejected("Screen", phone.copy(screen = ScreenSpec(915, 412, 2.6)))
        assertRejected("Pixel ratio", phone.copy(screen = ScreenSpec(412, 915, 1.0)))
        assertRejected("Screen", phone.copy(screen = ScreenSpec(0, 0, 0.0)))
        assertRejected("Screen", phone.copy(screen = ScreenSpec(412, 915, Double.NaN)))
        assertRejected("Screen", template("desktop-mac").copy(screen = ScreenSpec(900, 1440, 2.0)))
    }

    @Test fun `language and time zone`() {
        val c = ProfileTemplates.default
        assertRejected("Languages", c.copy(languages = listOf("english")))
        assertRejected("Languages", c.copy(languages = listOf("fr-FR", "fr", "fr")))
        assertRejected("Time zone", c.copy(timezone = "Mars/Base"))
        assertTrue(check(c.copy(languages = listOf("fr-FR", "fr"), timezone = "Europe/Paris")).issues.isEmpty())
        val travelling = check(c.copy(languages = listOf("fr-FR", "fr"), timezone = "Asia/Tokyo"))
        assertTrue(travelling.isValid && travelling.warnings.any { it.field == "Time zone" })
    }

    @Test fun `processor count reports what cannot be applied`() {
        val c = ProfileTemplates.default
        assertRejected("Processor count", c.copy(hardwareConcurrency = 0))
        assertTrue(check(c.copy(hardwareConcurrency = 16)).warnings.any { "8, not 16" in it.message })
    }

    @Test fun `start-up file is parsed back exactly`() {
        val config = template("desktop-windows").copy(timezone = "Asia/Tokyo")
        val engine = EngineConfig.from(config, 162)
        val parsed = Yaml().load<Map<String, Map<String, Any>>>(engine.toYaml())
        assertEquals(engine.prefs, parsed["prefs"])
        assertEquals(mapOf("TZ" to "Asia/Tokyo"), parsed["env"])
        assertEquals("Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:162.0) Gecko/20100101 Firefox/162.0", engine.prefs["general.useragent.override"])
        assertEquals("\"a\\\\b\\\"c\"", EngineConfig.quote("a\\b\"c"))
    }

    @Test fun `default profile overrides no device value`() {
        val prefs = EngineConfig.from(ProfileTemplates.default, 162).prefs.keys
        assertFalse(prefs.any { it.startsWith("general.") || it.startsWith("webgl.") || it.startsWith("ui.") })
    }

    @Test fun `webrtc policies`() {
        fun prefs(p: WebRtcPolicy) = EngineConfig.from(ProfileTemplates.default.copy(webRtcPolicy = p), 162).prefs
        assertEquals(false, prefs(WebRtcPolicy.DISABLED)["media.peerconnection.enabled"])
        assertEquals(true, prefs(WebRtcPolicy.RELAY_ONLY)["media.peerconnection.ice.relay_only"])
        assertEquals(true, prefs(WebRtcPolicy.HIDE_LOCAL)["media.peerconnection.ice.no_host"])
        assertEquals(false, prefs(WebRtcPolicy.STANDARD)["media.peerconnection.ice.no_host"])
    }

    @Test fun `address bar text`() {
        fun r(s: String) = UrlInput.resolve(s, SearchEngine.DUCKDUCKGO)
        assertEquals("https://example.com", r(" example.com "))
        assertEquals("https://example.com:8080/a?b#c", r("example.com:8080/a?b#c"))
        assertEquals("http://localhost:8099/x", r("localhost:8099/x"))
        assertEquals("http://192.168.1.1", r("192.168.1.1"))
        assertEquals("HTTP://a.b", r("HTTP://a.b"))
        assertEquals("https://duckduckgo.com/?q=what+is+3.5%3F", r("what is 3.5?"))
        listOf("javascript:alert(1)", "data:text/html,x", "file:///etc/hosts", "resource://android/a")
            .forEach { assertTrue(it, r(it).startsWith("https://duckduckgo.com/?q=")) }
        assertEquals("evil.com", UrlInput.host("https://bank.com@evil.com/login"))
        assertEquals("[::1]", UrlInput.host("http://[::1]:80/"))
    }
}
