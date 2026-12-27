# UCI Seat Watcher

Get a desktop alert when a section opens on [UCI’s Schedule of Classes](https://www.reg.uci.edu/perl/WebSoc). The watcher reads the public status column every 10 seconds. When it first sees **OPEN**, it speaks the course code, shows a notification and opens [WebReg](https://www.reg.uci.edu/registrar/soc/webreg.html). You sign in and enroll yourself.

## Quick start

Choose **Code → Download ZIP**, extract the folder and open it. The example watches **BIO SCI E145 · Color and Vision** in Winter 2027.

| Platform | How to run | Requirements |
| --- | --- | --- |
| macOS | Open Terminal in the extracted folder and run `python3 watch.py` | Python 3.8+ with the standard library |
| Windows | Double-click `Start-Windows.cmd` with `watch.js` in the same folder | Windows Script Host with JScript enabled |

A line like `11:19:05  05685  FULL` confirms a successful check. Leave the window open or minimized and keep the computer awake and online. Press **Ctrl+C** to stop.

## Watch another section

1. Find your section in WebSOC and open **MyWebSocResults** under the results. Copy the term from `YearTerm` in the URL and the five-digit number from the **Code** column. Keep any leading zero.
2. Edit the settings near the top of your platform’s script with a plain text editor. In `watch.py`, change `TERM` and `CODE`. In `watch.js`, change `term` and `code`. Keep the quotes. The example uses `2027-03` and `05685`.
3. Save and restart the watcher. Verify the term and code in the startup line.

## What triggers an alert?

An already-open section triggers an alert on startup. Repeated OPEN results stay quiet until the watcher sees a different status and then OPEN again. Waitlist and new-student-only availability do not trigger alerts.

Checks slow down after errors and stop if WebSOC denies access. If checks keep failing, verify the term and code in WebSOC. Run one copy per section and stop when you are done. Short openings can fall between checks, and enrollment restrictions still apply.

This unofficial utility runs locally and needs no UCI credentials. It cannot reserve seats.
