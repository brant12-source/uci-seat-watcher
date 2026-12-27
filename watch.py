#!/usr/bin/env python3
"""UCI Seat Watcher for macOS."""
import datetime
import email.utils
import fcntl
from html.parser import HTMLParser
import os
from pathlib import Path
import re
import subprocess
import time
from urllib.error import HTTPError
from urllib.request import Request, urlopen

TERM = "2027-03"
CODE = "05685"
INTERVAL = 10
URL = f"https://www.reg.uci.edu/perl/WebSoc?YearTerm={TERM}&CourseCodes={CODE}&Submit=Display+Web+Results"
WEBREG = "https://www.reg.uci.edu/registrar/soc/webreg.html"


class Rows(HTMLParser):
    def __init__(self):
        super().__init__()
        self.rows = []
        self.row = None
        self.cell = None

    def handle_starttag(self, tag, attrs):
        if tag == "tr":
            self.row = []
            self.rows.append(self.row)
            self.cell = None
        elif tag in ("th", "td") and self.row is not None:
            self.cell = []
            self.row.append(self.cell)
        elif tag == "br" and self.cell is not None:
            self.cell.append(" ")

    def handle_endtag(self, tag):
        if tag in ("tr", "td", "th"):
            self.cell = None
        if tag == "tr":
            self.row = None

    def handle_data(self, data):
        if self.cell is not None:
            self.cell.append(data)


def status(page):
    parser = Rows()
    parser.feed(page)
    for raw in parser.rows:
        row = [" ".join("".join(cell).upper().split()) for cell in raw]
        if len(row) >= 5 and row[0].split()[:1] == [CODE]:
            value = row[-1].replace(" ", "")
            if value in {"OPEN", "FULL", "WAITL", "NEWONLY", "CANCELLED"}:
                return value
    raise ValueError(f"Could not confirm section {CODE} and its status")


def announce():
    message = f"UCI course {CODE} is OPEN."
    print("\a" + message, flush=True)
    subprocess.Popen(["open", WEBREG])
    subprocess.Popen(["say", message])
    subprocess.Popen(["osascript", "-e", f'display notification "{message}" with title "UCI Seat Watcher" sound name "Glass"'])


def retry_delay(error, fallback):
    value = error.headers.get("Retry-After", "")
    if value.isdigit():
        return max(fallback, int(value))
    try:
        until = email.utils.parsedate_to_datetime(value).timestamp()
        return max(fallback, until - time.time())
    except (ValueError, TypeError, OverflowError):
        return fallback


def main():
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", TERM) or not re.fullmatch(r"[0-9]{5}", CODE):
        raise ValueError("Use a YYYY-MM term and five-digit course code")
    folder = Path.home() / "Library" / "Caches" / "uci-seat-watcher"
    folder.mkdir(parents=True, exist_ok=True)
    lock = (folder / f"{TERM}-{CODE}.lock").open("a")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("Already watching this section.")
        return
    print(f"{TERM} | {CODE} | checking every {INTERVAL} seconds. Ctrl+C to stop.")
    subprocess.Popen(["caffeinate", "-i", "-w", str(os.getpid())])
    last = None
    failures = 0
    while True:
        started = time.monotonic()
        try:
            request = Request(URL, headers={"Cache-Control": "no-cache"})
            with urlopen(request, timeout=8) as response:
                current = status(response.read(2000000).decode("utf-8", "replace"))
            print(f"{datetime.datetime.now():%H:%M:%S}  {CODE}  {current}", flush=True)
            if current == "OPEN" and last != "OPEN":
                announce()
            last, failures = current, 0
            delay = max(0, INTERVAL - (time.monotonic() - started))
        except (OSError, ValueError) as error:
            failures += 1
            delay = min(300, INTERVAL * 2 ** min(failures, 5))
            if isinstance(error, HTTPError):
                if error.code in (401, 403):
                    print("WebSOC denied access. Monitoring stopped.")
                    return
                delay = retry_delay(error, delay)
            print(f"Check failed: {error}. Retrying in {delay:.0f}s.", flush=True)
        time.sleep(delay)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("Watcher stopped.")
