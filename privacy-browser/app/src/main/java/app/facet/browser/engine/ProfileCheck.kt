package app.facet.browser.engine

import app.facet.browser.profile.DeviceClass
import app.facet.browser.profile.ProfileConfig
import app.facet.browser.profile.WebGlMode
import app.facet.browser.profile.WebRtcPolicy
import org.json.JSONArray
import org.json.JSONObject
import java.net.URLEncoder

/** Builds the address of the built-in check page, with the values the profile should produce. */
object ProfileCheck {
    fun expected(config: ProfileConfig, engineMajor: Int, realCpuCount: Int): JSONObject = JSONObject().apply {
        config.identity?.let {
            put("userAgent", it.resolvedUserAgent(engineMajor))
            put("platform", it.platform)
            put("oscpu", it.oscpu)
            put("appVersion", it.appVersion)
            val desktop = config.deviceClass == DeviceClass.DESKTOP
            put("maxTouchPoints", if (desktop) 0 else 5)
            put("pointer", if (desktop) "fine" else "coarse")
        }
        config.screen?.let {
            put("screen", "${it.width}x${it.height}")
            put("devicePixelRatio", it.pixelRatio)
        }
        if (config.languages.isNotEmpty()) put("languages", JSONArray(config.languages).join(",").replace("\"", ""))
        config.timezone?.let { put("timezone", it) }
        config.hardwareConcurrency?.let { put("hardwareConcurrency", minOf(it, realCpuCount)) }
        when (config.webGlMode) {
            WebGlMode.OVERRIDE -> {
                put("webglVendor", config.webGlVendor)
                put("webglRenderer", config.webGlRenderer)
            }
            WebGlMode.DISABLED -> put("webglVendor", "unavailable")
            WebGlMode.ENGINE -> Unit
        }
        put("canvas", config.canvasMode.name)
        put("webrtc", config.webRtcPolicy.name)
        put("webrtcAvailable", config.webRtcPolicy != WebRtcPolicy.DISABLED)
    }

    fun url(config: ProfileConfig, engineMajor: Int, realCpuCount: Int): String =
        "resource://android/assets/check.html#" +
            URLEncoder.encode(expected(config, engineMajor, realCpuCount).toString(), "UTF-8").replace("+", "%20")
}
