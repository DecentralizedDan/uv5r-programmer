#!/usr/bin/env python3
"""One-click programmer for Baofeng UV-5R radios, built on CHIRP.

Pick a channel list from lists/ (CHIRP CSV format), then for each radio:
  1. reads the radio and saves a backup in backups/
  2. clears all 128 channels and writes the ones from the list
  3. sets the display (top line names, bottom line frequencies)
  4. writes it back to the radio

Run with no arguments for the window, or:
  program_radios.py --cli [--list FILE] [--port PORT] [--listen-only]
  program_radios.py --selftest [--list FILE]   check a list without a radio
"""
import argparse
import datetime
import glob
import logging
import os
import queue
import sys
import threading
import time


def _use_chirp_python():
    """CHIRP is usually installed with pipx in its own Python. If we were
    started with a Python that can't see it, restart under CHIRP's."""
    try:
        import chirp  # noqa: F401
        return
    except ImportError:
        pass
    home = os.path.expanduser("~")
    for cand in (os.environ.get("CHIRP_PYTHON", ""),
                 home + "/.local/pipx/venvs/chirp/bin/python",
                 home + "/.local/share/pipx/venvs/chirp/bin/python"):
        if cand and os.path.exists(cand) and \
                not os.environ.get("_UV5R_REEXEC"):
            os.environ["_UV5R_REEXEC"] = "1"
            os.execv(cand, [cand] + sys.argv)
    sys.exit("CHIRP isn't installed. See README.md, section Install.")


_use_chirp_python()

import serial  # noqa: E402
from chirp import chirp_common, directory, errors, import_logic, memmap
from chirp.drivers import generic_csv, uv5r

HERE = os.path.dirname(os.path.abspath(__file__))
LIST_DIR = os.path.join(HERE, "lists")
BACKUP_DIR = os.path.join(HERE, "backups")
LAST_LIST_FILE = os.path.join(HERE, ".last-list")


MAIN_LIST = os.path.join(HERE, "channels.csv")


def find_lists():
    """channels.csv (your own list) first, then any lists in lists/."""
    extra = sorted(glob.glob(os.path.join(LIST_DIR, "*.csv")))
    return ([MAIN_LIST] if os.path.exists(MAIN_LIST) else []) + extra


def default_list():
    try:
        with open(LAST_LIST_FILE) as f:
            last = f.read().strip()
        if os.path.exists(last):
            return last
    except OSError:
        pass
    lists = find_lists()
    if not lists:
        sys.exit("No channel lists found in %s" % LIST_DIR)
    return lists[0]


def remember_list(path):
    try:
        with open(LAST_LIST_FILE, "w") as f:
            f.write(os.path.abspath(path))
    except OSError:
        pass


def list_label(path):
    if os.path.abspath(path) == MAIN_LIST:
        return "channels (my list)"
    return os.path.splitext(os.path.basename(path))[0]


class UV5R(uv5r.BaofengUV5RGeneric):
    # Newer UV-5Rs (BFB291+ firmware, i.e. nearly all of them) answer the
    # "291" hello. Sending the older-firmware hello after a missed one can
    # leave these radios ignoring us, so it's only used as a last resort.
    _idents = [uv5r.UV5R_MODEL_291]


class UV5ROld(uv5r.BaofengUV5RGeneric):
    _idents = [uv5r.UV5R_MODEL_ORIG]


RADIO_CLASS = UV5R
TRIES = 12         # attempts per read/write (radio ignores us ~10-15 s after a session)
RETRY_WAIT = 2     # seconds between attempts
SETTLE_WAIT = 8    # pause between reading and writing the radio

logging.getLogger().setLevel(logging.WARNING)


def find_ports():
    try:
        from serial.tools import list_ports
        ports = sorted(p.device for p in list_ports.comports()
                       if "USB" in (p.hwid or "").upper() or
                       "USB" in p.device.upper())
    except Exception:
        ports = []
    ports = ports or sorted(glob.glob("/dev/ttyUSB*") +
                            glob.glob("/dev/ttyACM*"))
    return ports or ["/dev/ttyUSB0" if os.name != "nt" else "COM3"]


def load_channels(path):
    src = generic_csv.CSVRadio(None)
    src.load(path)
    lo, hi = src.get_features().memory_bounds
    mems = []
    for n in range(lo, hi + 1):
        try:
            m = src.get_memory(n)
        except (errors.InvalidMemoryLocation, IndexError):
            continue
        if not m.empty:
            mems.append(m)
    return src, mems


def apply_channels(radio, src, mems, log, listen_only=False):
    """Replace every channel in the radio image with the CSV list.
    listen_only: make every channel receive-only."""
    lo, hi = radio.get_features().memory_bounds
    used = {m.number for m in mems}
    for n in range(lo, hi + 1):
        if n not in used:
            radio.erase_memory(n)
    src_rf = src.get_features()
    problems = []
    for m in mems:
        if not lo <= m.number <= hi:
            problems.append("%s: location %d out of range" % (m.name, m.number))
            continue
        try:
            new = import_logic.import_mem(radio, src_rf, m)
        except import_logic.ImportError as e:
            problems.append("%s: %s" % (m.name, e))
            continue
        msgs = [w for w in radio.validate_memory(new)
                if isinstance(w, chirp_common.ValidationError)]
        if msgs:
            problems.append("%s: %s" % (m.name, "; ".join(map(str, msgs))))
            continue
        if listen_only:
            new.duplex = "off"   # receive on the channel, never transmit
        radio.set_memory(new)
    if problems:
        raise errors.RadioError("Channel list has problems:\n  " +
                                "\n  ".join(problems))
    log("Wrote %d channels%s" % (len(mems),
                                  " (all listen-only)" if listen_only else ""))


def apply_settings(radio, log, listen_only=False):
    s = radio._memobj.settings
    # display mode: 0=channel number, 1=name, 2=frequency
    for key, mode in (("mdfa", 1), ("mdfb", 2)):
        try:
            setattr(s, key, mode)
        except Exception:
            pass
    log("Display: top line shows names, bottom line shows frequencies")

    # Band TX switches: off blocks transmitting everywhere, including
    # frequencies typed in by hand in frequency (VFO) mode.
    limits = getattr(radio._memobj,
                     "limits_old" if radio._is_orig() else "limits_new")
    enable = 0 if listen_only else 1
    limits.vhf.enable = enable
    limits.uhf.enable = enable
    log("Transmit %s on both bands" %
        ("BLOCKED" if listen_only else "allowed"))


def program_one(port, log, progress, list_path, listen_only=False):
    src, mems = load_channels(list_path)
    log("Loaded %d channels from %s" % (len(mems), list_label(list_path)))

    def status(st):
        if st.max:
            progress(st.cur / st.max)

    def talk(radio, action, label):
        """Run sync_in/sync_out on a fresh port, retrying if the radio is
        slow to answer (it ignores us for a few seconds after each session)."""
        for attempt in range(1, TRIES + 1):
            try:
                radio.pipe = serial.Serial(port=port, timeout=0.25,
                                           baudrate=RADIO_CLASS.BAUD_RATE)
            except serial.SerialException as e:
                raise errors.RadioError("Can't open %s: %s" % (port, e))
            try:
                log(label if attempt == 1 else
                    "%s (try %d of %d)" % (label, attempt, TRIES))
                progress(0)
                # last try: also accept very old (pre-291) firmware
                radio._idents = (UV5ROld._idents if attempt == TRIES
                                 else UV5R._idents)
                action()
                progress(1)
                return
            except errors.RadioError:
                if attempt == TRIES:
                    raise
                log("  radio not ready yet, retrying...")
                time.sleep(RETRY_WAIT)
            finally:
                radio.pipe.close()

    radio = RADIO_CLASS(None)
    radio.status_fn = status
    talk(radio, radio.sync_in, "Reading radio...")

    os.makedirs(BACKUP_DIR, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = os.path.join(BACKUP_DIR, "uv5r-%s.img" % stamp)
    radio.save_mmap(backup)
    log("Backup saved: backups/%s" % os.path.basename(backup))

    apply_channels(radio, src, mems, log, listen_only)
    apply_settings(radio, log, listen_only)

    log("Waiting for radio to get ready...")
    time.sleep(SETTLE_WAIT)
    talk(radio, radio.sync_out, "Writing radio...")
    log("DONE. Unplug this radio and plug in the next one.")


def friendly(err):
    msg = str(err)
    if "Errno 5" in msg or "Input/output error" in msg or \
            "No such file" in msg:
        return ("The USB cable stopped responding. Unplug the cable from the "
                "computer's USB port, wait 5 seconds, plug it back in, then "
                "press the button again.")
    if "Radio did not respond" in msg or "Failed to communicate" in msg \
            or "ack" in msg.lower():
        msg += ("\n\nTurn the radio OFF and back ON, then press the button "
                "again. Also check: volume turned up, cable pushed all the "
                "way into the radio (it should click twice), and the radio "
                "is not transmitting or scanning.")
    return msg


# ---------------------------------------------------------------- guides

def build_guides(list_path):
    """Build the printable and web guides; returns the files written."""
    sys.path.insert(0, HERE)
    from guides import common, printable, web
    chans, groups, gloss, cfg = common.load(list_path)
    name = os.path.splitext(os.path.basename(list_path))[0]
    out_dir = os.path.join(HERE, "out", name)
    os.makedirs(out_dir, exist_ok=True)
    return (printable.write(chans, groups, cfg, out_dir) +
            web.write(chans, groups, gloss, cfg, out_dir))


def open_file(path):
    import subprocess
    import webbrowser
    if sys.platform.startswith("linux"):
        subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL,
                         stderr=subprocess.DEVNULL)
    elif sys.platform == "darwin":
        subprocess.Popen(["open", path])
    elif os.name == "nt":
        os.startfile(path)
    else:
        webbrowser.open("file://" + os.path.abspath(path))


# ---------------------------------------------------------------- GUI

def run_gui():
    import tkinter as tk
    from tkinter import ttk

    root = tk.Tk()
    root.title("UV-5R Programmer")
    root.geometry("600x600")
    root.minsize(420, 400)

    events = queue.Queue()
    state = {"count": 0, "busy": False}

    top = ttk.Frame(root, padding=12)
    top.pack(fill="x")
    ttk.Label(top, text="Cable port:").pack(side="left")
    port_var = tk.StringVar(value=find_ports()[0])
    port_box = ttk.Combobox(top, textvariable=port_var, values=find_ports(),
                            width=16)
    port_box.pack(side="left", padx=6)
    ttk.Button(top, text="Refresh",
               command=lambda: port_box.configure(values=find_ports())
               ).pack(side="left")

    lists = {list_label(p): p for p in find_lists()}
    row2 = ttk.Frame(root, padding=(12, 0))
    row2.pack(fill="x")
    ttk.Label(row2, text="Channel list:").pack(side="left")
    list_var = tk.StringVar(value=list_label(default_list()))
    list_box = ttk.Combobox(row2, textvariable=list_var, state="readonly",
                            values=list(lists), width=28)
    list_box.pack(side="left", padx=6)
    info_lbl = ttk.Label(root, text="", padding=(12, 4))
    info_lbl.pack(anchor="w")

    def selected_list():
        return lists.get(list_var.get(), default_list())

    def show_list_info(*_):
        try:
            _, mems = load_channels(selected_list())
            info_lbl.configure(text="%d channels in this list" % len(mems))
            remember_list(selected_list())
        except Exception as e:
            info_lbl.configure(text="Problem reading this list: %s" % e)
    list_box.bind("<<ComboboxSelected>>", show_list_info)
    show_list_info()

    guide_row = ttk.Frame(root, padding=(12, 0))
    guide_row.pack(fill="x")

    def open_guide(which):
        """Build the guide for the selected list, then open it."""
        def work():
            try:
                log("Building guide for %s..." % list_label(selected_list()))
                files = build_guides(selected_list())
                want = [f for f in files if os.path.basename(f).startswith(which)]
                target = (want or files)[0]
                if target.endswith(".html") and which != "radio-guide":
                    log("No Chrome/Chromium found, opening printable HTML "
                        "instead of PDF")
                open_file(target)
                log("Opened " + os.path.relpath(target, HERE))
            except Exception as e:
                log("Couldn't build the guide: %s" % e)
        threading.Thread(target=work, daemon=True).start()

    ttk.Button(guide_row, text="Printable guide (PDF)",
               command=lambda: open_guide("quickstart-letter-4up")
               ).pack(side="left")
    ttk.Button(guide_row, text="Web guide",
               command=lambda: open_guide("radio-guide")
               ).pack(side="left", padx=6)

    listen_var = tk.BooleanVar(value=False)
    listen_box = ttk.Checkbutton(
        root, variable=listen_var,
        text="Listen-only radio (blocks transmitting on every channel and "
             "frequency)")
    listen_box.pack(anchor="w", padx=12, pady=(8, 0))

    def btn_text():
        return ("PROGRAM LISTEN-ONLY" if listen_var.get()
                else "PROGRAM RADIO")

    def btn_color():
        return "#1565c0" if listen_var.get() else "#2e7d32"

    btn = tk.Button(root, text="PROGRAM RADIO", font=("Sans", 22, "bold"),
                    bg="#2e7d32", fg="white", activebackground="#388e3c",
                    activeforeground="white", height=2)
    btn.pack(fill="x", padx=12, pady=12)

    bar = ttk.Progressbar(root, maximum=1.0)
    bar.pack(fill="x", padx=12)

    status_lbl = tk.Label(root, text="Plug in a radio, turn it on, "
                          "then press the button.", font=("Sans", 12),
                          wraplength=520, justify="left")
    status_lbl.pack(anchor="w", padx=12, pady=8)

    count_lbl = ttk.Label(root, text="Radios programmed this session: 0",
                          font=("Sans", 11, "bold"))
    count_lbl.pack(anchor="w", padx=12)

    logbox = tk.Text(root, height=10, font=("Monospace", 9), state="disabled")
    logbox.pack(fill="both", expand=True, padx=12, pady=12)

    def log(msg):
        events.put(("log", msg))

    def progress(frac):
        events.put(("progress", frac))

    def worker(port, list_path, listen_only):
        try:
            program_one(port, log, progress, list_path,
                        listen_only=listen_only)
            events.put(("ok", None))
        except Exception as e:
            events.put(("fail", friendly(e)))

    def start(_evt=None):
        if state["busy"]:
            return
        state["busy"] = True
        btn.configure(state="disabled", bg="#757575", text="WORKING...")
        status_lbl.configure(text="Programming... don't touch the radio.",
                             fg="black")
        bar["value"] = 0
        threading.Thread(target=worker,
                         args=(port_var.get(), selected_list(),
                               listen_var.get()),
                         daemon=True).start()

    def finish():
        state["busy"] = False
        btn.configure(state="normal", bg=btn_color(), text=btn_text())

    def pump():
        while not events.empty():
            kind, val = events.get()
            if kind == "log":
                logbox.configure(state="normal")
                logbox.insert("end", val + "\n")
                logbox.see("end")
                logbox.configure(state="disabled")
            elif kind == "progress":
                bar["value"] = val
            elif kind == "ok":
                state["count"] += 1
                count_lbl.configure(text="Radios programmed this session: %d"
                                    % state["count"])
                status_lbl.configure(text="Success! Unplug it, plug in the "
                                     "next radio, and press the button.",
                                     fg="#2e7d32")
                root.bell()
                finish()
            elif kind == "fail":
                status_lbl.configure(text="FAILED: " + val, fg="#c62828")
                log("FAILED: " + val.splitlines()[0])
                finish()
        root.after(100, pump)

    btn.configure(command=start)
    listen_var.trace_add("write", lambda *_: None if state["busy"] else
                         btn.configure(bg=btn_color(), text=btn_text()))
    root.bind("<Return>", start)
    root.bind("<space>", start)
    pump()
    root.mainloop()


# ---------------------------------------------------------------- CLI

def selftest(list_path, listen_only=False):
    """Apply a channel list to a saved radio backup (or a blank image)."""
    src, mems = load_channels(list_path)
    backups = sorted(glob.glob(os.path.join(BACKUP_DIR, "*.img")))
    if backups:
        radio = RADIO_CLASS(backups[-1])
        print("Testing on", os.path.basename(backups[-1]))
    else:
        data = (b"\xff" * 0x1808 + b"\x00" * (0x1948 - 0x1808) +
                b"UV-5R\x00\x00\x00")
        radio = RADIO_CLASS(memmap.MemoryMapBytes(data))
    apply_channels(radio, src, mems, print, listen_only)
    apply_settings(radio, print, listen_only)
    for m in mems:
        r = radio.get_memory(m.number)
        tx = "RX only" if r.duplex == "off" else \
            ("%s%.3f" % (r.duplex, r.offset / 1e6) if r.duplex else "simplex")
        tone = "%s %.1f" % (r.tmode, r.rtone) if r.tmode else ""
        print("%3d  %-7s %10.4f  %-4s %-9s %-10s %s" % (
            r.number, r.name, r.freq / 1e6, r.mode, tx, tone,
            r.power or ""))
    print("Self-test OK")


def main():
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--cli", action="store_true")
    p.add_argument("--selftest", action="store_true")
    p.add_argument("--port", default=None)
    p.add_argument("--list", default=None,
                   help="channel list CSV (default: last one used)")
    p.add_argument("--listen-only", action="store_true",
                   help="block transmitting on every channel and frequency")
    a = p.parse_args()
    list_path = a.list or default_list()
    if a.selftest:
        selftest(list_path, a.listen_only)
    elif a.cli:
        try:
            program_one(a.port or find_ports()[0], print,
                        lambda f: print("\r  %3d%%" % (f * 100), end="",
                                        flush=True),
                        list_path, listen_only=a.listen_only)
        except Exception as e:
            print("\nFAILED:", friendly(e))
            sys.exit(1)
    else:
        run_gui()


if __name__ == "__main__":
    main()
