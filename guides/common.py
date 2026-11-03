"""Load a channel list (CHIRP CSV) plus its optional settings file
(same name, .json) for the guide generators."""
import csv
import json
import os
import re

FRS_FREQS = {round(f, 4) for f in
             [462.5625 + 0.025 * i for i in range(7)] +
             [467.5625 + 0.025 * i for i in range(7)] +
             [462.550 + 0.025 * i for i in range(8)]}

# Name prefixes explained on the web guide when a channel uses them.
GLOSSARY = [
    ("MAR", "Marine: boat and ship channels"),
    ("WX", "NOAA weather radio"),
    ("FRS", "Family Radio Service, the walkie-talkie channels"),
    ("GMRS", "General Mobile Radio Service, shares FRS frequencies"),
    ("CH3 PRJ", "Channel 3 Project, a neighborhood emergency channel"),
    ("MURS", "Multi-Use Radio Service, used by businesses"),
    ("CALL", "Calling channel: make contact, then move elsewhere"),
    ("SMPLX", "Simplex: direct radio-to-radio"),
    ("ISS", "International Space Station, audible on some passes"),
]

DEFAULTS = {
    "title": "UV-5R Radio Guide",
    "subtitle": "",
    "lede": "How to use your programmed UV-5R, and what's on every channel.",
    "emergency": "Call 911 first if you can.",
    "keypad_example": ["001", "channel 1"],
    "groups": [{"id": "all", "from": 0, "to": 127, "label": "Channels"}],
    "glossary": [],
    "notes": [],
    "print_foot": "",
    "footer": "",
}


def fmt_freq(f):
    f = float(f)
    return "%.4f" % f if round(f * 10000) % 10 else "%.3f" % f


def clean_note(c):
    c = c.replace(" (license to TX)", "")
    if "listen only: " in c:          # "Marine VHF, listen only: Distress"
        c = c.split("listen only: ", 1)[1]
    return re.sub(r",? (listen|receive) only", "", c)


def talk_kind(row):
    """ham = needs a license to transmit, frs = transmits on FRS,
    listen = receive only."""
    if row["Duplex"] == "off":
        return "listen"
    f = round(float(row["Frequency"]), 4)
    if f in FRS_FREQS and row["Duplex"] == "":
        return "frs"
    return "ham"


def load(list_path):
    with open(list_path, newline="", encoding="utf-8-sig") as f:
        rows = [r for r in csv.DictReader(f) if r.get("Name", "").strip()]
    cfg = dict(DEFAULTS)
    side = os.path.splitext(list_path)[0] + ".json"
    if os.path.exists(side):
        with open(side, encoding="utf-8") as f:
            cfg.update(json.load(f))
    groups = cfg["groups"]
    for g in groups:
        g.setdefault("print_label", g["label"])
        g.setdefault("print_note", "")
        g.setdefault("blurb", "")
        g.setdefault("map", g["label"])

    def group_of(n):
        for g in groups:
            if g["from"] <= n <= g["to"]:
                return g["id"]
        return groups[-1]["id"]

    chans = []
    for r in rows:
        n = int(r["Location"])
        rpt = r["Duplex"] in ("+", "-")
        chans.append({
            "n": n, "name": r["Name"], "freq": fmt_freq(r["Frequency"]),
            "g": group_of(n), "talk": talk_kind(r),
            "shift": ("%s%.1f" % (r["Duplex"], float(r["Offset"])))
            if rpt else "",
            "tone": ("%.1f" % float(r["rToneFreq"]))
            if r.get("Tone") == "Tone" else "",
            "note": clean_note(r.get("Comment", "")),
        })
    chans.sort(key=lambda c: c["n"])
    used = [g for g in groups if any(c["g"] == g["id"] for c in chans)]
    for g in used:
        ns = [c["n"] for c in chans if c["g"] == g["id"]]
        g["range"] = ("%d" % ns[0]) if len(ns) == 1 or ns[0] == ns[-1] \
            else "%d&ndash;%d" % (ns[0], ns[-1])
    names = [c["name"] for c in chans]
    gloss = [(k, v) for k, v in GLOSSARY
             if any(n.startswith(k) for n in names)] + \
        [tuple(x) for x in cfg["glossary"]]
    return chans, used, gloss, cfg
