#!/usr/bin/env python3
"""Build the quick start guides for a channel list.

  make_guides.py                       channels.csv and every list in lists/
  make_guides.py lists/my-area.csv     just that list

Writes to out/<list name>/:
  quickstart-letter-4up.pdf   letter paper, four cards per side. Print
                              double-sided (flip on long edge), cut in quarters.
  quickstart-quarter.pdf      one 4.25 x 5.5 in card, front = how-to,
                              back = channels
  radio-guide.html            web page with a searchable channel list

PDFs need Chrome or Chromium installed; without it you get the .html
versions, which you can print from any browser.
"""
import glob
import os
import sys

from guides import common, printable, web

HERE = os.path.dirname(os.path.abspath(__file__))


def build(list_path):
    chans, groups, gloss, cfg = common.load(list_path)
    name = os.path.splitext(os.path.basename(list_path))[0]
    out_dir = os.path.join(HERE, "out", name)
    os.makedirs(out_dir, exist_ok=True)
    files = printable.write(chans, groups, cfg, out_dir)
    files += web.write(chans, groups, gloss, cfg, out_dir)
    print("%s (%d channels):" % (name, len(chans)))
    for f in files:
        print("  " + os.path.relpath(f, HERE))


def main():
    main_list = os.path.join(HERE, "channels.csv")
    paths = sys.argv[1:] or (
        ([main_list] if os.path.exists(main_list) else []) +
        sorted(glob.glob(os.path.join(HERE, "lists", "*.csv"))))
    if not paths or paths[0] in ("-h", "--help"):
        print(__doc__)
        return
    for p in paths:
        build(p)


if __name__ == "__main__":
    main()
