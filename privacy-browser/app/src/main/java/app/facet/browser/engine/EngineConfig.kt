package app.facet.browser.engine

import app.facet.browser.profile.CanvasMode
import app.facet.browser.profile.DeviceClass
import app.facet.browser.profile.ProfileConfig
import app.facet.browser.profile.WebGlMode
import app.facet.browser.profile.WebRtcPolicy

/**
 * Translates a profile into engine preferences and environment variables. These are handed to
 * the engine before it starts, so they apply to the first page, every worker and every request.
 * No script is injected into pages.
 */
class EngineConfig(val prefs: Map<String, Any>, val env: Map<String, String>) {

    /** The start-up file format GeckoView reads (YAML; every string is quoted). */
    fun toYaml(): String = buildString {
        if (env.isNotEmpty()) {
            append("env:\n")
            env.forEach { (k, v) -> append("  ").append(quote(k)).append(": ").append(quote(v)).append('\n') }
        }
        append("prefs:\n")
        prefs.forEach { (k, v) ->
            append("  ").append(quote(k)).append(": ")
            append(if (v is String) quote(v) else v.toString()).append('\n')
        }
    }

    companion object {
        private const val POINTER_COARSE = 1
        private const val POINTER_FINE_AND_HOVER = 2 or 4

        fun from(config: ProfileConfig, engineMajor: Int): EngineConfig {
            val prefs = linkedMapOf<String, Any>()
            val env = linkedMapOf<String, String>()

            // Same for every profile: this app sends no usage data.
            prefs["datareporting.healthreport.uploadEnabled"] = false
            prefs["datareporting.policy.dataSubmissionEnabled"] = false
            prefs["toolkit.telemetry.enabled"] = false
            prefs["dom.battery.enabled"] = false

            config.identity?.let {
                prefs["general.useragent.override"] = it.resolvedUserAgent(engineMajor)
                prefs["general.platform.override"] = it.platform
                prefs["general.oscpu.override"] = it.oscpu
                prefs["general.appversion.override"] = it.appVersion
                val desktop = config.deviceClass == DeviceClass.DESKTOP
                val pointer = if (desktop) POINTER_FINE_AND_HOVER else POINTER_COARSE
                prefs["ui.primaryPointerCapabilities"] = pointer
                prefs["ui.allPointerCapabilities"] = pointer
                prefs["dom.w3c_touch_events.enabled"] = if (desktop) 0 else 1
                prefs["dom.maxtouchpoints.testing.value"] = if (desktop) 0 else 5
            }

            config.hardwareConcurrency?.let { prefs["dom.maxHardwareConcurrency"] = it }
            config.timezone?.let { env["TZ"] = it }

            when (config.webGlMode) {
                WebGlMode.ENGINE -> Unit
                WebGlMode.OVERRIDE -> {
                    prefs["webgl.override-unmasked-vendor"] = config.webGlVendor
                    prefs["webgl.override-unmasked-renderer"] = rendererInput(config.webGlRenderer)
                }
                WebGlMode.DISABLED -> prefs["webgl.disabled"] = true
            }

            when (config.canvasMode) {
                CanvasMode.STANDARD -> {
                    prefs["privacy.fingerprintingProtection"] = false
                    // The engine also has a baseline layer that is always on and adds canvas noise.
                    prefs["privacy.baselineFingerprintingProtection.overrides"] = "-CanvasRandomization,-EfficientCanvasRandomization"
                }
                CanvasMode.RANDOMIZE -> {
                    prefs["privacy.fingerprintingProtection"] = true
                    prefs["privacy.fingerprintingProtection.overrides"] = "-AllTargets,+CanvasRandomization"
                }
                CanvasMode.BLOCK -> {
                    prefs["privacy.fingerprintingProtection"] = true
                    prefs["privacy.fingerprintingProtection.overrides"] =
                        "-AllTargets,+CanvasImageExtractionPrompt,+CanvasExtractionFromThirdPartiesIsBlocked,+CanvasExtractionBeforeUserInputIsBlocked"
                }
            }

            prefs["media.peerconnection.enabled"] = config.webRtcPolicy != WebRtcPolicy.DISABLED
            prefs["media.peerconnection.ice.obfuscate_host_addresses"] = true
            val hideLocal = config.webRtcPolicy != WebRtcPolicy.STANDARD
            prefs["media.peerconnection.ice.default_address_only"] = hideLocal
            prefs["media.peerconnection.ice.no_host"] = hideLocal
            prefs["media.peerconnection.ice.relay_only"] = config.webRtcPolicy == WebRtcPolicy.RELAY_ONLY

            prefs["device.sensors.enabled"] = config.motionSensors
            return EngineConfig(prefs, env)
        }

        /**
         * The engine turns a driver's name into the text pages see, and it only recognises a
         * Direct3D name that still has its driver part. This gives it one, which it removes again.
         */
        private fun rendererInput(shown: String) =
            if ("Direct3D" in shown) shown.replace(Regex("\\)(, or similar)?$"), ", D3D11)") else shown

        internal fun quote(s: String): String {
            require(s.none { it.code < 32 }) { "Control characters are not allowed" }
            return "\"" + s.replace("\\", "\\\\").replace("\"", "\\\"") + "\""
        }
    }
}
