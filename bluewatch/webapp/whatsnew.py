"""What's new in this version: one list, shown on the About page and in
Config > About. Plain text (no device data), escaped once here."""

from html import escape

from .. import __version__

# (title, what it is). Newest version first; only 2.0 for now.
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


def html() -> str:
    """The list as HTML for the About page and Config > About."""
    items = "".join(f'<li><b>{escape(t)}</b> {escape(d)}</li>' for t, d in WHATS_NEW)
    return (f'<div class="whats-new"><div class="whats-new-v">Version {escape(__version__)}</div>'
            f'<ul>{items}</ul></div>')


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
