"""What's new in this version: one list, shown on the About page and in
Config > About. Plain text (no device data), escaped once here."""

from html import escape

from .. import __version__

# (title, what it is), per version, newest first.
WHATS_NEW_2_1_1 = [
    ("Routes in the chat", "Each MeshCore message shows the way it came under its text: hops and the repeaters it passed. Click it to draw the route on the map."),
    ("Routing views", "Which repeaters carry the traffic, who sends the most, how deep the mesh is, nodes whose route keeps changing, and repeaters sharing a short name. A repeater check traces the ones around you."),
    ("7 days around the clock", "Arrows inside the ring step back through the last 7 days of mesh messages."),
    ("Private channels", "Add a MeshCore or Meshtastic channel you are a member of with its key; the key stays on this BlueWatch."),
    ("Message alerts", "An ntfy push for each message on the logged mesh channels, at most 30 an hour."),
    ("Rotating addresses linked", "Bluetooth devices that change their random address (soundbars, smart displays) stay one device. Thanks to sbsecops."),
    ("180 new signatures", "From Fieldwatch's catalogs 119-170: home gear, audio, scooters, cameras, hearing aids, printers, Wi-Fi networks and more, plus BLE tyre sensors and battery levels decoded."),
    ("Wi-Fi details", "Access points with the same name share one row, with maker, model, connected devices, channel load and mesh role when the beacon says so."),
    ("Mute, Longest heard, export", "Mute one device's alerts, sort by the devices known the longest, and leave chosen categories out of an export."),
]

WHATS_NEW_2_1 = [
    ("Network health", "Five numbers on the Mesh page for the last hour against the day before: traffic, channel busy, repeats, noise floor and active nodes, each explained."),
    ("Status lights", "Every mesh node is green, yellow, orange or red by how long it has been quiet against its own usual gap, not a fixed time. Late nodes are listed at the bottom."),
    ("24-hour replay", "The strip under the node radar shows nodes heard per 10 minutes; click it or press Replay and the radar plays the last day back."),
    ("Echoes and movers", "Packets heard more than once, with each copy's path and signal, and nodes that moved in the last day with a zone watch around you."),
    ("Ask a node", "Status, telemetry, trace or position from one node, and Who hears me (MeshCore discover), through your own node, under the airtime limit."),
    ("Raw advertising data", "Device Details shows a device's manufacturer and service data as hex, for what no decoder explains."),
    ("Rolling-code remotes", "KeeLoq, Somfy RTS and Security+ remotes heard by rtl_433 are named as remotes in the RF log."),
]

WHATS_NEW = [
    ("New look", "Shared top bar, glitch titles, cyberpunk and high-contrast themes, and a 24-hour ring on the dashboard: today against a usual day, most seen and alerts per hour."),
    ("Device Details", "Live signal second by second per radio path, signal history for 24 hours and 7 days, and the device's 30-day ring with its routine."),
    ("Several SDRs at once", "Every RTL-SDR and HackRF on USB gets a job (rtl_433 on the set frequencies, or parked on 868 MHz). Receive only by construction: tools that can transmit are never started."),
    ("Band monitor and jamming alert", "Noise floor per frequency from rtl_433, with an alert when a band stays far above normal and a broadband alarm when 433 and 868 MHz go loud together."),
    ("RF log ring and weather stations", "Everything heard on 433/868 MHz by hour: cars by their tyre sensors (and the ones that come back), remote and doorbell presses, weather stations with their own charts."),
    ("Mesh", "Public Meshtastic and MeshCore chats with replies, a node radar, reception per network, and a mesh map with the links between nodes and each message's route through the repeaters."),
    ("LoRa listeners", "Heltec V3 boards with the bluewatch-lora firmware hear Meshtastic, MeshCore, LoRaWAN operators and LoRa APRS."),
    ("Ears and perimeter", "ESP32 ears, Home Assistant proxies or a spare Pi report what they hear. Zones and rings give coming-in and night-visitor alerts; the Ears page shows what each ear adds."),
    ("Wi-Fi ears", "With a monitor-mode adapter: camera networks, Pineapples, deauthers, Pwnagotchis and Remote ID drones; alerts on deauth floods, beacon floods and evil twins."),
    ("Drone warning", "Any drone heard opens a warning on every page at once, with its position and the pilot's when they are sent."),
    ("BLE sensors", "Readings from Ruuvi, ATC/pvvx, Xiaomi, Govee, Qingping, SwitchBot, Inkbird, ThermoPro, Aranet4 and more."),
    ("Alerts and trust", "Names to watch for, a confidence grade (High, Medium, Low) per signature with a minimum for type alerts, and a never-store list."),
    ("Sites and HTTPS", "Other BlueWatch installations (a cabin, a relative's house) on the main dashboard, and HTTPS with a self-signed or own certificate."),
]


VERSIONS = [(__version__, WHATS_NEW_2_1_1), ("2.1.0", WHATS_NEW_2_1), ("2.0", WHATS_NEW)]


def html() -> str:
    """The lists as HTML for the About page and Config > About."""
    out = []
    for i, (v, rows) in enumerate(VERSIONS):
        items = "".join(f'<li><b>{escape(t)}</b> {escape(d)}</li>' for t, d in rows)
        gap = ' style="margin-top:1rem"' if i else ""
        out.append(f'<div class="whats-new-v"{gap}>Version {escape(v)}</div><ul>{items}</ul>')
    return f'<div class="whats-new">{"".join(out)}</div>'


CSS = """
.whats-new { text-align: left; }
.whats-new-v { font-size: 0.7rem; letter-spacing: 0.1em; text-transform: uppercase; color: var(--text-muted); margin-bottom: 0.6rem; }
.whats-new ul { list-style: none; margin: 0; padding: 0; display: grid; gap: 0.55rem; }
.whats-new li { font-size: 0.8rem; line-height: 1.55; color: var(--text-secondary); padding-left: 0.7rem; border-left: 2px solid var(--ui-accent, var(--accent-cyan, #22d3ee)); }
.whats-new li b { color: var(--text-primary); font-weight: 600; margin-right: 0.3rem; }
"""


def apply(page: str) -> str:
    """Fill the <!--WHATS_NEW--> and <!--VERSION--> marks and add the CSS."""
    return (page.replace("<!--WHATS_NEW-->", html())
                .replace("<!--VERSION-->", escape(__version__))
                .replace("</style>", CSS + "</style>", 1))
