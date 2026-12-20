# Credits

BlueWatch started from [bluehood](https://github.com/dannymcc/bluehood) by
Danny McClelland, MIT licensed. The Bluetooth/BLE scanning engine
(`bleak`-based scan loop), the SQLite persistence layer, the aiohttp web
server skeleton, and the ntfy.sh notification integration all trace back to
that project's original work.

BlueWatch has since diverged into its own project with a different device
categorization model (known/unknown triage, user-defined nested categories,
drag-and-drop assignment), a different per-device notification model
(independent arrive/depart toggles with temporary overrides), and an
independent watchlist mechanism — see `SPEC.md` for the full design. It is
not a GitHub fork of bluehood and carries no upstream tracking relationship,
by deliberate choice, but the debt to the original project's engineering is
worth naming plainly.

The original MIT license text (Danny McClelland, 2026) is preserved in
`LICENSE` as required by its terms.

## Third-party code

`bluewatch/rpa.py` (BLE Resolvable Private Address resolution against a
supplied Identity Resolving Key) is adapted from
[btrpa-scan](https://github.com/HackingDave/btrpa-scan) by David Kennedy /
TrustedSec, Apache License 2.0. The Apache-2.0 license text is preserved in
`THIRD_PARTY_LICENSE_btrpa-scan_Apache-2.0.txt` as required by its terms.

## Third-party data

`bluewatch/data/fastpair_model_ids.csv` (the Google Fast Pair Model ID
registry used for passive device identification in `classify_device()`)
is from the [WhisperPair](https://github.com/KULeuven-COSIC/WhisperPair)
research project (KU Leuven COSIC), licensed
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).

`bluewatch/data/company_identifiers.csv` (used by
`bluewatch/company_identifiers.py` as a vendor-name fallback for devices
whose MAC address gives no real OUI to look up, e.g. a randomized
privacy address) is converted from the Bluetooth SIG's own public
[assigned-numbers registry](https://bitbucket.org/bluetooth-SIG/public/src/main/assigned_numbers/company_identifiers/company_identifiers.yaml),
the official source for BLE manufacturer company IDs.

Several BLE fingerprints in `bluewatch/classifier.py` (Flipper Zero's
extra service UUIDs, Tesla's key-fob iBeacon UUID and iOS-fallback
advert, Lime/Swapfiets, Aruba access points, various vendor company
IDs, GAP Appearance category mapping, the Samsung TV/appliance
power-state decoder, and the Fast Pair Battery Notification decoder)
were identified by researching or cross-referencing
[blesploit/device-library](https://github.com/blesploit/device-library)
(MIT licensed) and its author Slawomir Jasek's published research
(notably the DEF CON 34 talk on BLESploit) -- reimplemented in
BlueWatch's own code style and data structures rather than copied
wholesale.

The Apple Continuity BLE decoders (`identify_apple_model()` and
`decode_apple_activity()` in `bluewatch/classifier.py` -- device model
identification and live screen/idle/call activity state) were
cross-verified against
[furiousMAC/continuity](https://github.com/furiousMAC/continuity)
(Naval Postgraduate School) and the academic paper "Handoff All Your
Privacy" (Celosia & Cunche, PoPETS 2019), reimplemented independently
from the documented protocol facts.

Plejd smart-home device recognition (`classify_device()` in
`bluewatch/classifier.py`, matching the generic "P mesh" name every
Plejd BLE mesh device advertises) was identified by researching
[thomasloven/hass-plejd](https://github.com/thomasloven/hass-plejd)
and its underlying [pyplejd](https://github.com/thomasloven/pyplejd)
library (MIT licensed), including a live connection log in
[hass-plejd#147](https://github.com/thomasloven/hass-plejd/issues/147)
confirming the advertised name. Per-model identification (which
specific switch/dimmer/relay) was investigated but not implemented --
pyplejd resolves that from Plejd's cloud API tied to the owner's
account, and even its legacy local-lookup table required first
authenticating into the encrypted mesh, both out of scope for
BlueWatch's passive/unauthenticated identification model.

Vehicle OEM phone-as-key/infotainment company IDs (Ford, Honda,
Hyundai, Toyota, Nissan, Subaru, BMW, Volkswagen, Porsche, Jaguar Land
Rover, and BYD, plus BLE-based TPMS tire sensors from Goodyear,
Schrader, and Pacific Industrial) in `bluewatch/classifier.py` were
identified from [OffGridPete/Fieldwatch](https://github.com/OffGridPete/Fieldwatch)
(MIT licensed, an Android BLE/WiFi signal-identification app formerly
named Spectre-APK), specifically its `DefaultCatalog.kt` fleet
definitions -- every company ID ported was independently
cross-verified against the Bluetooth SIG's own registry (see above)
before being trusted; one entry from that catalog ("Huf" tire/access
sensors) was left out because its claimed company ID does not appear
in the current SIG registry snapshot at all, and another (FOBO's
tire-pressure sensor) is matched by advertised name only rather than
its catalog company ID, since that ID resolves in the SIG registry to
a shared chipset supplier (Salutica Allied Solutions) rather than FOBO
itself.

The new Smart Lock type (`TYPE_LOCK` in `bluewatch/classifier.py`,
ASSA ABLOY/HID Global/Yale/SALTO/August/Allegion-Schlage company IDs),
Flipper Zero's second, independent MAC-OUI signal (`0C:FA:22`), the
UniFi Protect BLE setup-mode name pattern, and the cheap-BLE-serial-
module skimmer patterns (HM-10, JDY-08/10/16/31, BT05, etc.) were also
identified from OffGridPete/Fieldwatch's `DefaultCatalog.kt` -- the
smart-lock company IDs were independently cross-verified against the
Bluetooth SIG registry (all exact matches) and Flipper's OUI against
IEEE's own MA-L registry and Wireshark's manuf database before being
trusted. Fieldwatch's own bare `"ESP32"`/`"ESP32-*"` rule was
deliberately left out of the skimmer patterns -- it's the default
advertised name on countless unrelated hobbyist ESP32 projects, far
too generic to flag without a high false-positive rate.

DJI's model-aware drone/camera routing (`COMPANY_ID_DJI`,
`classify_dji_manufacturer_data()` in `bluewatch/classifier.py`) and
the Skydio/Autel/HOVERAir/Parrot BLE setup-mode name patterns were
identified from OffGridPete/Fieldwatch's `CatalogDecodes.kt` and
`DefaultCatalog.kt` (MIT licensed) -- DJI's company ID (0x08AA)
independently cross-verified against the Bluetooth SIG registry
(exact match: "SZ DJI TECHNOLOGY CO.,LTD"). DJI's own model-ID field
covers both its drones and its Osmo handheld/action-camera line under
the identical company ID and byte layout, so the decoded model ID is
routed to Drone or Camera accordingly rather than assuming every
0x08AA advert is a drone. These signatures are deliberately
complementary to (not redundant with) the ASTM F3411/OpenDroneID
Remote ID decoder added earlier the same night: per Fieldwatch's own
notes, these makers' in-flight Remote ID telemetry is "often Wi-Fi and
easy to miss" over BLE, so the setup/pairing-mode name patterns here
catch a separate, complementary signal.

Nuki smart lock/opener detection (`TYPE_LOCK` entries in
`SERVICE_UUID_PATTERNS`, `bluewatch/classifier.py`) uses the four
128-bit "Keyturner" service UUIDs (pairing and main-service, for both
the Lock and Opener product lines) read directly from
[technyon/nuki_ble](https://github.com/technyon/nuki_ble) (MIT
licensed), the official open-source Nuki BLE client library --
verified in its own `NukiLockConstants.h`/`NukiOpenerConstants.h`
source and confirmed via `NukiBle.cpp` that the pairing-service UUID
is read out of advertised BLE service data, a real signal available to
a passive scanner. Fieldwatch's `DefaultCatalog.kt` was what first
flagged that Nuki has a real UUID-based signature worth having, but
its actual UUID values weren't captured there; the values used here
come from Nuki's own reference implementation instead.

A second batch of smart-lock/smart-home/vehicle-tracker company IDs
in `bluewatch/classifier.py` (Tedee, igloohome, Master Lock, Kevo/
Unikey, dormakaba, Paxton/Net2 -> `TYPE_LOCK`; Chamberlain/myQ and
Hatch Baby -> `TYPE_SMART_HOME`; Samsara fleet telematics ->
`TYPE_VEHICLE`) plus name-only patterns (Chipolo/Pebblebee/"moto tag"
-> `TYPE_TRACKER`, Lockly/Kwikset -> `TYPE_LOCK`, Helium -> `TYPE_MESH`,
Fieldy/Plaud Note/NotePin recording wearables -> `TYPE_WEARABLE`) were
identified from OffGridPete/Fieldwatch's `DefaultCatalog.kt` (MIT
licensed) in a second research pass. Every company ID was
independently cross-verified against the Bluetooth SIG's own registry
before being trusted -- all ten resolved to an exact, specific vendor
match with no shared-chipset ambiguity.

A third Fieldwatch pass (catalogs 85-92, v1.1.16-v1.1.21, diffed from
`dist/fieldwatch-signatures-v2.json`) added the following to
`bluewatch/classifier.py`:
- Drone name prefixes for Tello/RMTT, Potensic, Holy Stone, Hubsan, Yuneec,
  SwellPro, Crazyflie and Parrot Skycontroller -> `TYPE_DRONE`.
- DJI Power 2000 (DJI model ID 4500 or a `Power2000` name) ->
  `TYPE_SMART_HOME`, so it is not counted as a drone.
- The Ray-Ban Meta Display name -> `TYPE_GLASSES`.
- The Atrius cart-tag iBeacon UUID, used as a name label only.
- Remote ID maker from the serial-number prefix: `1748C` is Autel and
  `1668B` is Skydio.

A fourth pass (catalog 96, v1.1.27) added:
- Chipolo's service UUID `FE33` -> `TYPE_TRACKER`, so a renamed tag still
  counts as a tracker.
- Polar's service UUID `FEEE` -> `TYPE_WEARABLE`, and names starting with
  `Polar ` (straps -> `TYPE_WEARABLE`, the rest -> `TYPE_WATCH`).
- Flipper Zero service UUID `3080`.
- Remote ID System message: operator location type, operator altitude, and
  the EU category and class.

A fifth pass (catalogs 97-111, v1.1.28-v1.1.44, 2026-11-13) added, with the
advertisement layouts checked against Fieldwatch's decoders and the
published specs (`bluewatch/advdecode.py`, `bluewatch/wifi.py`):
- Live decoders: BTHome v2 (`FCD2`), Matter commissioning (`FFF6`),
  HomeKit (Apple type `0x06`: category, paired), Amazon Sidewalk (`0x0171`
  with `FE03`), Google Find Hub (`FEAA` frames `0x40`/`0x41`, now a
  tracker instead of an Eddystone beacon), Apple Find My key/short form,
  Samsung SmartTag (`FD5A`: separated, battery, privacy id), Exposure
  Notification (`FD6F`, previously mislabelled "Apple Continuity") and
  Microsoft Nearby Sharing (device type, sharing mode, computer name).
- Signatures: Pebblebee `FA25`, Xiaomi Mi Home `FE95`, Bitchat's service
  UUID, Meta Quest names (now gaming, not glasses), and two-way radios and
  their Bluetooth accessories (Benshi, Icom, Kenwood, Yaesu, VGC, PTT
  buttons) as the new `TYPE_RADIO`.
- Remote ID authentication message (type, page, timestamp; not verified).
- Wi-Fi: French Direct Remote ID, DJI DroneID vendor element, ExpressLRS
  and EZVIZ setup networks, Interworking/Hotspot 2.0 and standard vendor
  element labels.
- Ideas: trusted networks (Wi-Fi), and a tracker alert that skips tags
  with their owner, follows a separated SmartTag across addresses and
  needs a continuous span.

Additional smart-glasses company IDs (`TYPE_GLASSES` in
`classify_by_manufacturer_data()`/`classify_device()`,
`bluewatch/classifier.py`: Luxottica Group and Snapchat Inc added bare
company-ID, matching the existing dedicated-glasses-maker tier; Sony,
Epson, and TCL added as company-ID-plus-name combinations since those
three are multi-product companies whose bare company ID would
misclassify their unrelated headphones/printers/phones as glasses)
were identified from
[BenGeorgie55/BLE-Scanner](https://github.com/BenGeorgie55/BLE-Scanner)
(AGPLv3 -- only the company-ID *values* were taken and independently
verified against the Bluetooth SIG's own registry, not any of its
code or rule-table structure, to stay clear of its copyleft/network-
disclosure terms). That same repo's camera/microphone/recording-device
rules were checked and found to be name-substring-only with no
company-ID/OUI/UUID backing at all -- no stronger than BlueWatch's
existing camera signal, so nothing from that part of it was adopted.

Flipper Zero's older, pre-IEEE-assignment MAC prefix
(`FLIPPER_MAC_OUI_LEGACY = "80:E1:26"`, `bluewatch/classifier.py`) was
added after a real unit ("Uw1n1p") went undetected by BlueWatch while
correctly identified by [blesploit's own web UI](https://github.com/blesploit/esp32-firmware) --
the gap traced to that unit's advertisement having no manufacturer-data
company ID at all, only the MAC to go on. Confirmed via Flipper
Devices' own account ("From this moment our new products will have MAC
addresses starting from 0C:FA:22", Sept 2024, implying every unit sold
before that keeps the older prefix) and independently cross-checked
against [InnerFireZ/flipper-detector](https://github.com/InnerFireZ/flipper-detector),
an unrelated, dedicated bluetoothctl-based Flipper detector script
built around the same prefix.

## Local-network (mDNS) discovery

`bluewatch/mdns.py` (and the matching mDNS rules in `bluewatch/classifier.py`)
is adapted from [Neighborhood Rhythm](https://github.com/siropkin/neighborhood-rhythm)
by Ivan Seredkin (MIT License, Copyright (c) 2026 Ivan Seredkin): the list of
mDNS service types worth browsing, the TXT-record fields that carry a device's
model, and the HomeKit accessory-category table. The code itself was rewritten
for BlueWatch's asyncio daemon. Discovery uses the
[python-zeroconf](https://github.com/python-zeroconf/python-zeroconf)
library (LGPL-2.1).

## Radar view

The `/radar` page (`bluewatch/webapp/radar_template.py`) is inspired by the
radar view of [Fieldwatch](https://github.com/OffGridPete/Fieldwatch) by Off Grid
Pete LLC (MIT License): signal strength as distance from the centre, dots colored
by device type, a sweeping beam and dimming of devices that are gone. Written from
scratch for BlueWatch; no Fieldwatch code is included.

## Cyberpunk theme

The optional "cyberpunk" theme (Config > Display) takes its color palette from
two references the operator provided directly: screenshots of
[WDGWars](https://wdgwars.pl/) (a wardriving community site, palette only --
no WDGWars code, markup, or assets used) and the neon color constants in
[FelonyFelyne/ESP_CDY_Cyberpunk_UI_Styled](https://github.com/FelonyFelyne/ESP_CDY_Cyberpunk_UI_Styled)
(an ESP32/CYD touchscreen UI library; no LICENSE file found in that repo, so
only the numeric color *values* from its `Cyber::` palette constants
(`src/CyberUI.h`) were used -- e.g. its violet-tinted near-black background,
neon green, and magenta -- not any of its drawing code, widget layout, or
its cut-corner/glitch-text rendering techniques.)

## Config hero (glitch title)

The "CONFIG" glitch title at the top of the Config page recreates the
title effect from [WDGWarsGo](https://wdgwars.pl/)'s own "UPLINK" page
(`wdgwars.pl/uplink`), from an HTML/CSS copy the operator saved and shared
directly: three color-ghosted copies of the same text sliced in and out on
independent `clip-path` rhythms, reacting to cursor proximity. The technique
and animation timing are reproduced closely; the actual colors were swapped
for BlueWatch's own theme tokens (so it renders correctly in dark/light/
cyberpunk, not just WDGWars' own palette), and the Japanese label follows
WDGWars' own pattern of a katakana transliteration next to the English mark
("コンフィグ" / "Config", alongside their "アップリンク" / "Uplink").

## Sub-GHz (433/868 MHz) discovery

`bluewatch/rtl433.py` runs [rtl_433](https://github.com/merbanan/rtl_433)
(GPL-2.0) as a subprocess and parses its JSON output -- no rtl_433 code is
included in or linked into BlueWatch, it is an optional external program
invoked at runtime, same relationship BlueWatch has with `bluetoothctl`/
`hcitool`. All actual sub-GHz protocol decoding (weather stations, TPMS,
remotes, Wireless M-Bus utility meters, and 200+ others) is rtl_433's own
work; BlueWatch only ingests its output into the shared devices table.
The utility meter regions (frequencies, the 1200k sample rate, and the
meter model names) come from rtl_433's own protocol list and decoder names.

The band monitor (`bluewatch/rfband.py`: noise floor per hopped frequency
and the possible-jamming alert) reads rtl_433's own `-M noise` and retune
log lines. The idea of watching a fixed receiver's spectrum for occupancy
and interference came from looking at
[OnAir](https://github.com/adswill/OnAir) (GPL-3.0); no OnAir code is used.

## Behavioral-fingerprint identity linking

The idea of linking a BLE device's rotating randomized MAC address to a
persistent identity by the *shape* of its advertisement (which service
UUIDs/manufacturer IDs/fields it carries), rather than by name, was
identified from [lukeswitz/AntiHunter](https://github.com/lukeswitz/AntiHunter)
(AGPL-3.0) -- specifically its documented "IE fingerprinting" approach to
MAC-randomization correlation. Only the concept was used, independently
reimplemented in `classifier.behavioral_fingerprint()`/`db.upsert_device()`
as a reduced-fidelity version (BlueWatch has no raw 802.11 frame access via
`bleak`, so no sequence-number/channel/timing signals -- advertised-field-set
matching only); no AntiHunter code was read or copied, to stay clear of its
copyleft/network-disclosure terms.

Rotating BLE resolvable private addresses (first byte 0x40-0x7F) are linked
too, from [@sbsecops](https://github.com/sbsecops)'s pull request
[#13](https://github.com/PolarPatch/BlueWatch/pull/13): `db._is_ble_rpa()`
and its tests. We added the check that skips a prefix assigned to a maker.

## Camera vendors

The camera vendor names in `VENDOR_PATTERNS` (Verkada, Axis, Hikvision, Reolink,
Arlo, Ring, Blink, Genetec, Avigilon, Axon/TASER, Dahua, Amcrest, Lorex) come from
the vendor groups in [SquachWatch-CYD](https://github.com/skizzophrenic/SquachWatch-CYD)
by skizzophrenic (GPL-3.0). Only the facts (which vendors make surveillance
cameras) were used, matched by registered vendor name; no code was copied. Its
`docs/DETECTIONS.md` is also a good reference for how each signature was checked
against the IEEE registry.


## Flock / Axon / Raven evidence grading

`surveillance_evidence()` in `bluewatch/classifier.py` follows the scheme in
`camera_signatures.h` from [AWOKxDAG](https://github.com/dagnazty/awokxdag)
(v1.7.8, MIT) by dagnazty. The scheme covers:

- Flock's own BLE names, matched exactly.
- The Axon OUI (`00:25:DF`) together with Axon product names.
- The XUNTONG company ID `0x09C8`.
- The Raven custom services `0x3100`-`0x3500`.

Clues are graded low, medium or high by how specific and corroborated they
are. OUIs only count on non-randomized addresses. The values and the grading
idea were reimplemented in Python, and no code was copied. The underlying
field research is credited in AWOKxDAG's `docs/camera-signatures.md`.

The signatures that still work on randomized addresses come from
[Axe-off](https://github.com/colonelpanichacks/axeoff) (MIT) by
colonelpanichacks:

- the Bluetooth SIG company ID `0x034D` (TASER International, now Axon);
- the 16-bit member service UUIDs `0xFC81` (Axon), `0xFE6B` and `0xFE6C`
  (TASER).

These cover Axon body cameras, Taser 7/10, Signal Sidearm and Fleet. The
identifiers were checked against the Bluetooth SIG registries. Only the
values were taken, and no code was copied. Axe-off's WiFi signatures are not
used; the Wi-Fi ears take theirs from the sources listed under Wi-Fi ears.

Three more Flock signs come from
[Flock-You](https://github.com/colonelpanichacks/flock-you) (MIT) by
colonelpanichacks, found through SquachWatch-CYD's issue #15:

- every Raven service in the range `0x3100`-`0x3500`, not only the round
  values (`0x3101`/`0x3102` carry its GPS position);
- Flock's accessory GATT service `e8ccbb38-9532-46a8-9fe5-1814df172e6f`,
  from a Flock camera firmware dump, which is medium on its own;
- a battery pack named by its bare ten-digit serial, which is low on its own.

Only the values were taken, and no code was copied.

## Fake tracker floods

The tag flood alert in `bluewatch/notifications.py` follows an idea from
SquachWatch-CYD's "SpamWatch" (skizzophrenic, GPL-3.0). Spam tools send
each fake AirTag or Google tag from a fresh address and then drop it, so
many tracker addresses that are heard once and never again point to a
flood. BlueWatch has its own implementation and its own thresholds, which
were checked against a week of real traffic. No code was copied.

## Crowd

Counting people by the phones around them is the idea behind
[ESP32-Paxcounter](https://github.com/cyberman54/ESP32-Paxcounter)
(cyberman54, Apache-2.0) and its counting library libpax. BlueWatch's Crowd
page is its own implementation with a different method (device types, an
RSSI floor and address-rotation merging over the sightings it already has).
No code was copied.

## Wi-Fi ears

The Wi-Fi signatures in `bluewatch/wifi.py` are facts collected by others;
the frame parsing and detection code is BlueWatch's own:

- the Axon body camera network prefixes (`AB2-`, `AB3-`, `AB4-`, `AXON-`), the
  Flock setup prefix, and the deauth-flood and evil-twin ideas come from
  [SquachWatch-CYD](https://github.com/skizzophrenic/SquachWatch-CYD)
  (skizzophrenic, GPL-3.0); only the values and ideas were used;
- the bare `Flock` network name comes from
  [Flock-You](https://github.com/colonelpanichacks/flock-you)
  (colonelpanichacks, MIT);
- the Pwnagotchi beacon (information element 222 carrying JSON) is documented
  by the [pwngrid](https://github.com/evilsocket/pwngrid) project (evilsocket,
  GPL-3.0);
- Remote ID over Wi-Fi beacons (vendor element `FA:0B:BC`, type `0x0D`)
  follows ASTM F3411 as implemented in
  [opendroneid-core-c](https://github.com/opendroneid/opendroneid-core-c)
  (Apache-2.0).

## Remote ears

The idea of feeding BlueWatch with observations from Home Assistant's
Bluetooth proxies came from [@kinshasha](https://github.com/kinshasha), in
BlueWatch pull request #6 and the
[bluewatch-ble-bridge](https://github.com/kinshasha/bluewatch-ble-bridge)
project (MIT). The receiver (`bluewatch/ears.py`), the `bluewatch-ear` agent
and the BlueWatch Ears Home Assistant integration are BlueWatch's own
implementation, with a different wire format and per-ear tokens. No code was
copied.

## Review pass 2026-11-16 (SquachWatch-CYD, Fieldwatch, blesploit, AntiHunter)

- [skizzophrenic/SquachWatch-CYD](https://github.com/skizzophrenic/SquachWatch-CYD)
  v1.37-1.45: the Flipper Zero vs BUSY Bar split (Flipper's company ID
  `0x0E29` and UUID `0x308A` are the desk sign; a Zero sends UUIDs
  `0x3080`-`0x3083`), Axon's `BWCDEVICE` advertisement tag and the BodyWorn
  remote name, the IEEE-checked address blocks of WatchGuard, Digital Ally,
  ShotSpotter, Arlo, Blink, i-PRO, Luxottica, DJI, Skydio and Parrot, UUIDs
  `0xFD84` (Tile), `0xFE65` (Chipolo), `0xFEB7`/`0xFEB8` (Meta), `0xFE45`
  (Snap), matching UUIDs sent as service data, the Apple Nearby Info/Handoff
  and Google Nearby `0xFEF3` phone guesses, and the broadcast-deauth rule.
  Signature data used as facts; no code copied.
- [OffGridPete/Fieldwatch](https://github.com/OffGridPete/Fieldwatch)
  catalogs 112-113 (MIT): two-way radios (Icom IC-705/ID-5200/UT-137,
  TIDRADIO TD-H9, AINA and Blu-PTT buttons, BLE KISS TNC, `walkie-talkie`,
  the `IC-705` network), dashcams (70mai, BlackVue, Escort), Samsung TV and
  soundbar setup names, Google Cast `0xFEA0`, Zebra `0xFE79`, Tandem
  `0xFDFB`, Owlet, Galaxy Watch/Buds, soundcore, WHOOP, Hume, Levoit, MELK,
  NEEWER, Platco, SleepTracker, Midea, Vizio, Jieli, Epson ET, UniFi U6/UXG,
  DJI Osmo networks. ScentAir's `0x02E5` is left out: it is Espressif's ID.
- [blesploit/device-library](https://github.com/blesploit/device-library)
  (Nov 2026): ELM327 OBD-II names, Xiaomi Mijia thermometer names, Tuya
  `0xFD50`/`0xA201`, Daikin Madoka's UART service, 70mai's company ID
  `0x0909`, and the stricter Tesla key name (S + 17 hex digits).
- [lukeswitz/AntiHunter](https://github.com/lukeswitz/AntiHunter) (AGPL-3.0,
  ideas only, no code): detecting beacon floods, Karma/MANA rogue access
  points and PMKID/handshake harvesting from Wi-Fi ears. Thresholds and
  implementation are BlueWatch's own.

## Review pass 2026-11-22 (AntiHunter review 3)

- [lukeswitz/AntiHunter](https://github.com/lukeswitz/AntiHunter) (AGPL-3.0,
  firmware `480feff3`, ideas only, no code copied):
  - Which Bluetooth SIG numbers were worth a type. Every number in
    `bluewatch/sigtypes.py` was checked one by one against the
    [Bluetooth SIG assigned numbers](https://bitbucket.org/bluetooth-SIG/public)
    (`member_uuids.yaml`, `service_uuids.yaml`, `company_identifiers.yaml`),
    and the type mapping is BlueWatch's own. Two of AntiHunter's labels
    disagree with the registry and are corrected (`0x0043` Parrot
    Automotive, `0x0089` GN Hearing).
  - The malformed-advert check (`validateBleAdvStructure`).
  - Rotation gap and RSSI continuity as extra evidence when linking
    randomized addresses (`randomization.cpp`).
- [meshtastic/firmware](https://github.com/meshtastic/firmware) (GPL-3.0,
  fact only): Wi-Fi nodes announce `_meshtastic._tcp` over mDNS with
  `shortname`, `id` and `pio_env` TXT records (`src/mesh/wifi/WiFiAPClient.cpp`).
- Mesh log (`bluewatch/meshlog.py`, the Mesh page): reads public-channel
  messages through [meshcore_py](https://github.com/meshcore-dev/meshcore_py)
  (MIT) and the [meshtastic](https://github.com/meshtastic/python) Python
  library (GPL-3.0). Both are optional extras (`pip install bluewatch[mesh]`),
  installed separately and imported only when a node is configured; no code
  from either is included in BlueWatch. The public keys come from the
  firmware: MeshCore's `PUBLIC_GROUP_PSK` (companion_radio/MyMesh.cpp) and
  Meshtastic's one-byte default-key shorthand. Reading a stock node over USB
  is the approach of TheRealSirHaXalot/AntiHunter-Command-Control-PRO (MIT).
- [TheRealSirHaXalot/AntiHunter-Command-Control-PRO](https://github.com/TheRealSirHaXalot/AntiHunter-Command-Control-PRO)
  (MIT): about 75 registered vendor names from `vendor_rules.tsv` as vendor
  patterns (cameras, cellular routers, ISP gateways, alarm and appliance
  makers, medical makers), and the idea behind the "Rollout clue"
  (`sequentialMac` fleet rule): several units from one maker with
  near-consecutive addresses.
- AntiHunter (idea only): "Watched Target Approaching", from its baseline's
  "significant RSSI change".
- AntiHunter Sentinel (facts and ideas, no code) for Wi-Fi ears:
  - Header fingerprints that name the tool behind deauth frames: Marauder,
    aireplay-ng, mdk4, ESP deauther and bettercap.
  - Authentication and WPA3 SAE floods, probe request floods.
  - Forged beacons: a static timestamp, Bruce's fixed Karma BSSID, an
    absurd channel-switch countdown, and Quiet-element abuse.
  - Thresholds and implementation are BlueWatch's own.
- [opendroneid/opendroneid-core-c](https://github.com/opendroneid/opendroneid-core-c)
  (Apache-2.0, layout only): Remote ID over Wi-Fi NAN action frames
  (cluster address, service ID `88:69:19:9D:92:09`, Service Descriptor
  attribute).
- LoRa listener decoding (`bluewatch/lorasniff.py`): the packet formats
  and the public keys come from reading the
  [Meshtastic firmware](https://github.com/meshtastic/firmware) (GPL-3.0:
  `RadioInterface.h` header, `CryptoEngine.cpp` AES-CTR nonce,
  `Channels.cpp`/`Channels.h` default key and channel hash) and
  [MeshCore](https://github.com/meshcore-dev/MeshCore) (MIT: `Packet.h`,
  `Mesh.cpp`, `Utils.cpp` encrypt-then-MAC, `BaseChatMesh.cpp` group text).
  These are protocol facts, reimplemented here; no code was copied.

## Review pass 2026-11-25 (Fieldwatch catalogs 115-118)

- [OffGridPete/Fieldwatch](https://github.com/OffGridPete/Fieldwatch)
  1.2.2, catalogs 115-118 (MIT): Icon Health and Fitness, Otodata, Procon,
  Pura, ResMed, Sennheiser, Turtle Beach, Trackunit, Victron and Vivint
  company IDs (checked against the SIG list); Air Lift, Danlaw, Directed,
  Lippert, Kia, Motive, BlueParrott, OontZ, Soundstream, Dreo, Grundfos,
  LEDnetWF, SteamVR Lighthouse, PrepWizard, Rinnai, Kuna, iTAG and M5Porkchop
  names; toy drone, EZ Lynk, Kia, Motive, Redtiger and VIOFO networks; Tuya,
  Midea and UniFi setup networks; HughesNet, Ubee, SonicWall, Optimum and
  Toast networks; the M5Porkchop vendor element.
- [kismetwireless/kismet](https://github.com/kismetwireless/kismet)
  (GPL-2.0, idea only, no code): keep rtl_433's signal levels within sane
  bounds and clean garbled model and id fields before they become a device.

## Review pass 2026-11-22 (Fieldwatch catalog 114, SquachWatch-CYD v1.50)

- [OffGridPete/Fieldwatch](https://github.com/OffGridPete/Fieldwatch)
  catalog 114 (MIT): Acuity lighting, iRobot, JLG ClearSky, Phillips Connect
  (company IDs checked against the SIG list), Cobra and GM phone-as-key
  (`0xFE48`) services, Brilliant Labs Frame / Halo, Mentra Live and Even G2
  glasses, Cardo, TOZO, ELK-BLEDO, GLI, Gree, LG appliance, Mazda, Rove and
  RNode names, Steiner / Burris / Pulsar / HIKMICRO optics, TBS Crossfire,
  IOSiX ELD and car hotspot networks.
- [skizzophrenic/SquachWatch-CYD](https://github.com/skizzophrenic/SquachWatch-CYD)
  v1.46-1.50 (GPL-3.0, facts only, no code copied): the IEEE-checked address
  blocks of Cradlepoint and Sierra AirLink in-vehicle routers, Wyze (newer
  blocks), SimpliSafe, BlackVue, 70mai, Thinkware, Lytx, Samsara, Rokid,
  Vuzix and Sonos; dashcam and hidden-camera setup network names (including
  the camera-UID shape); Sonos `0xFE07`; Google Home's setup network; the
  HomePod from Apple's "Hey Siri" message
  ([furiousMAC/continuity](https://github.com/furiousMAC/continuity)); and
  Meta's `0x058E` being Quest headsets rather than glasses.

## LoRaWAN operators, drone and name alerts (2026-11-22)

- [LoRa Alliance NetID allocations](https://lora-alliance.org/lorawan-coverage/)
  release R119 (July 2026): the operator and DevAddr block of every assigned
  NetID, in `bluewatch/data/lorawan_netids.csv`.
- [skizzophrenic/SquachWatch-CYD](https://github.com/skizzophrenic/SquachWatch-CYD)
  v1.50 (ideas only, no code): naming the LoRaWAN operator from the DevAddr,
  one detection per operator, and the "MY ALERTS" list of names to watch for.
- [OffGridPete/Fieldwatch](https://github.com/OffGridPete/Fieldwatch) 1.2.0
  (MIT, idea): the drone swarm warning. BlueWatch alerts on every drone
  without a distance filter.

## Review pass 2026-11-23 (Spectacle, ESP-GlassHole, AirHound, Kismet)

- [kevinl95/Spectacle](https://github.com/kevinl95/Spectacle) (MIT) and
  [surveillancewatch/ESP-GlassHole](https://github.com/surveillancewatch/ESP-GlassHole)
  (AGPL-3.0, facts only): Ray-Ban Meta's `META_RB_GLASS` payload on Meta's
  `0x058E` (from the banrays captures), and glasses names (Solos, XREAL,
  Nreal, INMO, Rokid, Echo Frames, Monocle).
- [dougborg/AirHound](https://github.com/dougborg/AirHound) (MIT): the
  address blocks of security camera makers (Avigilon, Axis, FLIR, GeoVision,
  Hanwha Vision, March Networks, Mobotix, Sunell).
- [Kismet](https://github.com/kismetwireless/kismet) (GPL-2.0, facts only,
  no code): drone network names from `kismet_uav.conf`, the Axon body camera
  address prefix `12:20:13` and `Axon-X` name, and the published HackerComms
  and DEFCONnect Meshtastic channel keys.
- Kismet's Wi-Fi alerts `LONGSSID`, `FORMATSTRING`, `AIRJACKSSID` and
  `BSSTIMESTAMP` (ideas only, own code in `wifi.py`): network names over 32
  bytes or carrying format strings, AirJack's default name, and BSSID
  spoofing seen as beacon timestamps jumping backwards.
- [ToftMalone/All-Radio-Tools](https://github.com/ToftMalone/All-Radio-Tools)
  (idea only): its BLE spam detector, the model for `PopupWalkWatch` (one
  address claiming four or more products within a minute). The popup payloads
  it looks for come from
  [simondankelmann/Bluetooth-LE-Spam](https://github.com/simondankelmann/Bluetooth-LE-Spam)
  and [K3YOMI/Wall-of-Flippers](https://github.com/K3YOMI/Wall-of-Flippers).
- [valleytechsolutions/Dragon-Detector](https://github.com/valleytechsolutions/Dragon-Detector)
  (MIT, ideas only, own code): the signal smoothing in the Live panel (median
  of up to five samples, then an elapsed-time exponential filter that restarts
  gently after a gap, `livesignal.py`), and waiting for a second hit before a
  type alert (`notifications.py`, `db.record_type_alerts`).
- [valleytechsolutions/Quartermaster](https://github.com/valleytechsolutions/Quartermaster)
  and [LORA-Tunnel](https://github.com/valleytechsolutions/LORA-Tunnel) (MIT,
  ideas and wire layout only, own code): the Mesh page's node list
  (`meshnodes.py`), MeshCore adverts accepted only with a valid Ed25519
  signature, Meshtastic NodeInfo role and Position, hop count and the MQTT flag
  (`lorasniff.py`). Checked against Meshtastic's `mesh.proto` and MeshCore's
  `payloads.md`.
- [ALLFATHER-BV/wadamesh](https://github.com/ALLFATHER-BV/wadamesh) (GPL-3.0,
  idea only, no code taken): the Mesh page's node radar, nodes placed by
  distance and bearing from your own position with a list sorted by distance
  (`meshradar.py`), after wadamesh's Nearby app, and the radar's look and
  behaviour after its Constellation screensaver on the LilyGo T-Pager (a beam
  turning once in six seconds with a 40 degree afterglow, a sonar ring each
  time it passes north, nodes that flare when the beam crosses them, a ping
  ring when a packet comes in, nodes fading with how long ago they were
  heard). Redrawn from that description in our own code (canvas), not ported.
- Mesh map on the Mesh page (`meshmap.py`), ideas only, own code, no
  code copied from any of these:
  [Yeraze/meshmonitor](https://github.com/Yeraze/meshmonitor) (BSD-3-Clause:
  the map with clustered nodes, the hop distribution, solar nodes found from
  their daily battery swing),
  [Slofi/overmesh](https://github.com/Slofi/overmesh) (MIT: alerts for a new
  node and for one heard again after a long gap),
  [ruspea/MeshDash](https://github.com/ruspea/MeshDash) (GPL-3.0: cold nodes),
  [pe1hvh/meshcore-gui](https://github.com/pe1hvh/meshcore-gui) and
  [mattwynharris/Meshcore-Dashboard](https://github.com/mattwynharris/Meshcore-Dashboard)
  (a MeshCore message's route through the repeaters on a map),
  [apocas/meshtastic-groundcontrol](https://github.com/apocas/meshtastic-groundcontrol)
  (Apache-2.0: links drawn thicker with more packets, the network graph),
  [MeshAddicts/meshinfo](https://github.com/MeshAddicts/meshinfo) (GPL-3.0:
  links from Meshtastic neighbour lists),
  [ipnet-mesh/meshcore-hub](https://github.com/ipnet-mesh/meshcore-hub)
  (GPL-3.0: an RSS feed of new nodes and messages),
  [Daring-Designs/meshtastic-ui-ha](https://github.com/Daring-Designs/meshtastic-ui-ha)
  (MIT: telemetry per node), and wadamesh beta_107 (favourite nodes). Map
  tiles &copy; [OpenStreetMap](https://www.openstreetmap.org/copyright)
  contributors.
  Routing views on the Mesh page (`meshroutes.py`, review 2026-12-07), ideas only
  from wadamesh beta_109 to beta_112, own code: route flaps, hash clashes,
  home repeaters, mesh depth, backbone, flooders and message paths (after
  the Route Flap, Hash Clashes, Home Reps, Mesh Depth, Backbone, Flooders
  and Msg Paths apps by thepacket), a repeater check (after Rep Check), a
  trace when a repeater refuses a guest login for status (beta_109, #780),
  and a region scope of 0 read as an unscoped flood (beta_111).
  The second round on Mesh 2 (coverage by direction from nodes heard
  directly, records, busiest relays, signal against distance, the week grid,
  new nodes per day and position trails of moving nodes) is our own ideas
  and code, built on the same passive data.

### SD-card reference data: Scrying Glass CYD and HaleHound (review 2026-11-25)

Only the recognition data was read; the cards' attack payloads, wordlists,
default passwords and CVE lists were left alone. Facts only, each checked
against the IEEE registrant name before use:

- GATT service and characteristic names (`data/gatt_names.csv`, shown in
  the Scan Unit): [NordicSemiconductor/bluetooth-numbers-database](https://github.com/NordicSemiconductor/bluetooth-numbers-database)
  (MIT), as packed on the Scrying Glass CYD SD card.
- Drone makers' MAC blocks and the 13 ANSI/CTA-2063-A Remote ID serial
  prefixes: HaleHound SD data pack (2026-11-11) `drone_oui.db` and
  `drone_rid.db`. Blocks in shared IEEE Registration Authority space were
  dropped (they would match unrelated makers).
- Ring, Verkada, Genetec, Ubicquia, Utility Inc, Peplink, Sierra AirLink,
  Luxottica and two-way radio makers' (Motorola Solutions, Tait, Icom,
  Codan, Hytera) MAC blocks, the Peplink default network name, the
  Motorola WM500 and Feniex C-4200 names: the Scrying Glass SD card's
  `oui_le.csv`, `ssid_le.csv` and `ble_le.csv`, whose sources are the IEEE
  registry, OUI-Spy, FlipDeFlock and vendor manuals. Rows it marks as
  guesses ("inferred") were not taken, nor three "Meta" blocks that IEEE
  lists under Apple and HPE.

### Scarecrow (review 2026-11-25)

[anubisdarkwatch/Scarecrow](https://github.com/anubisdarkwatch/Scarecrow)
(CC BY 4.0), receive-only firmware for the Evil Crow RF V2. Ideas only, own
code: a per-node RSSI calibration offset so an amplified listener and a plain
one compare fairly (per ear and per listener for "nearest ear"), an alarm
when several bands are loud at the same time (broadband jamming), and a
noise floor that is slow to rise (buckets over the alert line stay out of
"normal" until they fill most of a day).

### BLE sensor readings (`sensordecode.py`, 2026-11-25)

The list of sensors to support comes from the Theengs decoder's model list
(as packed on the Scrying Glass CYD SD card). Theengs' own decoders are
GPL-3.0 and were not used. Each layout is written from the maker's or the
firmware's own published format: Ruuvi data formats 3 and 5
(docs.ruuvi.com), the ATC1441 and pvvx custom thermometer firmware, the
open Xiaomi MiBeacon object list, Qingping's FDCD service data,
OpenWonderLabs/SwitchBotAPI-BLE, and the public Govee, Inkbird IBS-TH,
ThermoPro TP35x, Aranet4, Oral-B and Tilt advertisement layouts.
Encrypted payloads are left alone.

### Ears page (2026-11-26)

Own idea: the /ears page compares what the extra ears hear with BlueWatch's own radio (devices only an ear hears, which listener is nearer). No outside code or data.

## Mesh 2 trial: health, status lights, echoes, packets, asking a node (2026-12-02)

- **MeshEye** (MalinchevART/MeshEye, GPL-3.0): ideas only, no code. The
  ideas are a "network health" panel with explained numbers, status lights
  per node, the same packet heard by several radios, a live packet
  analyser, and requests to a node (traceroute, position, telemetry,
  repeater status). The way they are built here is our own: lights compare
  each node with its own usual gap between visits, and health compares the
  last hour with the day before. Code in `bluewatch/meshpackets.py` and
  `webapp/mesh_template.py`.
- **live-mesh-map-world** (sauveteur71, GPL-3.0): ideas only. The 24-hour
  replay (in the Mesh page's node radar) and alert sectors (our zone watch
  on nodes that moved).

## OnAir 4.9 review (2026-12-02)

- **OnAir** (adswill/OnAir, GPL-3.0 with an attribution term): ideas only,
  no code. From its 4.9 release: raw advertising data shown as hex when
  nothing decodes it (our Device Details "Raw advertising data"); KeeLoq,
  Somfy RTS and Security+ rolling-code remotes (we name rtl_433's own
  decodes as remotes); Meshtastic reactions (tapbacks) marked in the chat;
  MeshCore node discover ("Who hears me" on the Mesh page, through the meshcore
  library's own discover request).

## Review pass 2026-12-20 (Fieldwatch 1.2.3-1.2.7, catalogs 119-170)

- [OffGridPete/Fieldwatch](https://github.com/OffGridPete/Fieldwatch) (MIT):
  about 180 new signatures from catalogs 119-170: product names (OBD readers,
  scooters, eQ-3 thermostats, Hue, Shelly BLU, Marshall, Jabra, Canon cameras,
  hearing aids and more), 25 company IDs checked against the SIG list
  (Airthings, Huami, Nanoleaf, Teltonika EYE, WS Audiology, ...), service
  UUIDs (Hearing Access, Hue, Sesame, Hörmann, Improv Wi-Fi, Bluetooth mesh
  provisioning) and Wi-Fi network names (cameras, dashcams, printers, Windows
  PC hotspots, Teltonika routers, home gear). From its 1.2.6-1.2.7 releases,
  as ideas: aftermarket BLE tyre sensors decoded (`sensordecode.decode_tpms`,
  layout as in the MIT tpms_ble decoder), the Battery Service level, access
  points with the same name folded into one row, beacon details (WPS maker and
  model, BSS Load, EasyMesh backhaul, Reduced Neighbor Report), Mute for one
  device, "Longest heard" sorting and exports that leave out chosen categories.
