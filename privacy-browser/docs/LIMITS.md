# What a profile cannot change

A profile changes what the browser *reports* and keeps website data apart. It does not make you anonymous or undetectable, and it does not defeat website security, fraud prevention or account checks. The same list is in the app under Settings, About, "What can and cannot be changed".

| Property | Situation |
| --- | --- |
| IP address and network | Set by your connection or VPN. A profile never touches it. Two profiles on one connection share one address |
| TLS handshake | Firefox's own, identical in every profile |
| HTTP/2 and HTTP/3 behaviour, header order | Firefox's own, identical in every profile |
| TCP/IP behaviour | Android's kernel. A site can notice that a "Windows" profile sends Android-style packets |
| Engine behaviour | Always Firefox 162. That is why templates only offer Firefox identities. A Chrome or Safari name would contradict the engine, so the validator rejects it |
| Graphics | Vendor and renderer *names* can be set. Limits, extensions, pixels and speed stay those of the real chip. The engine groups chips into families, so a name outside its list appears as another one or as "Generic Renderer". The templates use names from the list |
| Canvas | "Randomise" adds noise with a new key for each session and site, so it cannot stay the same after a restart. "Standard" stays the same because it is the real picture, which sites can recognise. "Block readout" returns random data |
| Fonts | The phone's fonts can be measured. A desktop profile still has Android's fonts |
| Audio processing | Real |
| Processor count | Can be lowered, not raised |
| Device memory | Firefox's engine has no `navigator.deviceMemory`. There is nothing to set |
| Location | Real location with permission, or blocked. A made-up position is not supported |
| Screen orientation | Follows how you hold the device. A desktop profile held upright reports a 1920×1080 screen in portrait, which no real PC does. Hold the device sideways to avoid that |
| Pixel ratio | The engine can only use 60 divided by a whole number, such as 2, 2.5, 2.6087 or 3. The editor warns when it would round yours |
| Window size | A phone profile larger than this device's real screen leaves the page area smaller than the claimed screen |
| Motion sensors | On or off |
| Hardware identifiers | Not visible to websites. Android and other apps are unaffected |
| Accounts | A site knows you by your account in any profile |

**Desktop profiles on a phone are the easiest to recognise.** Fonts, TCP behaviour and performance do not match a PC. Use them to get desktop pages, not to hide.

**An unusual combination can make you stand out.** The Default profile, with real values and protections on, is the least conspicuous choice for most people.

## With a VPN

- The VPN decides your IP address. Match the profile's time zone and language to the VPN country if you want them to agree. The app does not do this for you.
- Keep **Secure DNS** on "System or VPN", otherwise DNS requests go to the chosen provider instead of the VPN's server.
- WebRTC, "Hide local network" (the default) still shows a site the public address of your connection, which is the VPN's address while it is on. "Relay only" and "Off" show none.
- Turn on **Always-on VPN** and **Block connections without VPN** in Android's settings. No browser setting replaces that.

## Known gaps in this version

- Downloads stop if Android closes the app. There is no background service.
- Websites cannot send notifications.
- The interface is in English only.
- A desktop profile in portrait shows the page scaled into a landscape window.
- There is no update mechanism. A browser needs security updates: raise the GeckoView version about every four weeks and publish a new APK.
