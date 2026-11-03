# UV-5R Programmer

One-click programming for a stack of Baofeng UV-5R radios, plus printable and
web quick start guides that match the channels you programmed.

Built on [CHIRP](https://chirpmyradio.com). Plug in a radio, press the button,
plug in the next one.

- Reads each radio first and saves a backup in `backups/`
- Replaces all 128 channels with your channel list
- Sets the display: top line shows channel names, bottom line frequencies
- Optional **listen-only** mode that blocks transmitting on every channel and
  frequency (useful for radios handed to people without a license)
- Retries on its own when the radio is slow to answer
- Builds two-sided quarter-sheet guide cards (PDF) and a web page with a
  searchable channel list

## Install

1. **CHIRP.** Follow the Linux install instructions at
   [chirpmyradio.com](https://chirpmyradio.com/projects/chirp/wiki/ChirpOnLinux)
   (the pipx method). This tool finds CHIRP's Python on its own. If CHIRP is
   somewhere unusual, set `CHIRP_PYTHON=/path/to/chirp/python`.
2. **Tkinter** for the window: `sudo apt install python3-tk` on Debian/Ubuntu.
3. **Cable access:** `sudo usermod -aG dialout $USER`, then log out and in.
4. **Chromium or Chrome** (optional) to make PDFs. Without it you get HTML
   versions you can print from any browser.
5. Clone this repo and run `./install.sh` to add a **UV-5R Programmer** icon
   to the app menu and Desktop.

Tested on Linux with a PC03 FTDI cable and UV-5R firmware BFB291+. Windows and
macOS should work (the code uses portable serial and file handling) but are
untested.

## Programming radios

Open **UV-5R Programmer**, then for each radio:

1. Turn the radio off, plug in the cable (push until it clicks twice), turn it
   on, volume up.
2. Pick a channel list, then press **PROGRAM RADIO** (or Enter).
   Each radio takes 45–80 seconds.
3. When it says Success, unplug it and plug in the next one.

"Radio not ready yet, retrying" in the log is normal: the radio ignores the
cable for several seconds after each session.

From a terminal:

```
./program_radios.py --cli                     # program one radio
./program_radios.py --cli --listen-only       # same, with transmit blocked
./program_radios.py --cli --list lists/us-starter.csv
./program_radios.py --selftest                # check a list without a radio
```

To restore a radio's old setup, open its file from `backups/` in CHIRP and
upload it.

## Channel lists

- `channels.csv` is your own list and the default.
- `lists/` holds more lists to choose from. `lists/us-starter.csv` has national
  calling channels, NOAA weather, FRS, MURS and marine, with no local
  repeaters.

Lists use CHIRP's CSV format, so you can edit them in a spreadsheet or in CHIRP
(File > Open, then File > Save As CSV). Columns that matter most:

| Column | Meaning |
|---|---|
| Location | Channel number, 0–127 |
| Name | Up to 7 characters, shown on the radio's screen |
| Frequency | MHz |
| Duplex | `-` or `+` for repeaters, blank for simplex, `off` for receive only |
| Offset | Repeater offset in MHz (usually 0.6 on 2 m, 5.0 on 70 cm) |
| Tone, rToneFreq | `Tone` and the repeater's PL tone |
| Mode | `FM` or `NFM` (narrow) |
| Power | `4.0W` high, `1.0W` low |

The included lists use channel blocks: 1–9 repeaters, 10–19 calling and
emergency, 20–29 ham simplex, 30–39 weather, 40–69 FRS, 70–79 MURS,
80–99 marine.

### Guide settings

Each list can have a settings file with the same name ending in `.json`
(`channels.json`, `lists/us-starter.json`). It sets the guide's title,
the channel blocks and their descriptions, the emergency box, local nets, and
explanations of your channel names. Without one, the guide lists every channel
in one block.

## Quick start guides

Press **Printable guide (PDF)** or **Web guide** in the window, or run:

```
./make_guides.py                    # channels.csv and every list in lists/
./make_guides.py lists/my-area.csv  # one list
```

Files go to `out/<list name>/`:

- `quickstart-letter-4up.pdf`: four cards per letter sheet. Print
  double-sided (flip on long edge), then cut on the dashed lines.
- `quickstart-quarter.pdf`: one 4.25 × 5.5 in card.
- `radio-guide.html`: a web page with filterable, searchable channels.

## Transmitting: what's legal

- **Ham channels** (repeaters, simplex, calling) need an FCC amateur license
  to transmit. A Technician license is one multiple-choice test.
- **FRS, GMRS, MURS and marine:** the UV-5R isn't FCC certified for these
  services, so transmitting on them with it isn't legal. The US starter list
  sets them to receive only. Change `Duplex` from `off` to blank to allow
  transmitting, at your own risk.
- **NOAA weather** is receive only.

Check repeater details on [RepeaterBook](https://www.repeaterbook.com) before
relying on them; they change.

## License

GPL-3.0, the same as CHIRP.
