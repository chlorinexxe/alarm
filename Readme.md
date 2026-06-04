# alarm.py — how it works

A terminal alarm clock for Windows. No GUI, no dependencies beyond the standard library. Just run `python alarm.py` and you get a little clock on your screen that beeps at you when it's time.

---

## The big picture

There are two things happening at once when this runs:

1. **The UI loop** — redraws the home screen every second, waits for you to press a key, and routes you into whichever screen you picked (add, view, delete, clear).
2. **The background thread** — quietly checks every second whether any alarm is due. When one fires, it hijacks the terminal and shows the alarm banner until you snooze or dismiss it.

These two run in parallel using Python's `threading` module. The background thread is a daemon, meaning it dies automatically when you quit the main program — no cleanup needed.

---

## How alarms are stored

Alarms live in a file called `alarms.json` in the same folder as the script. It's just a list of objects, each looking like this:

```json
{
  "id": 3,
  "time": "2024-01-15T07:30:00",
  "label": "morning standup",
  "snooze": 5,
  "status": "pending"
}
```

Every alarm has a **status** — `pending`, `firing`, `done`, or `cancelled`. The status is the backbone of the whole system. The background thread only looks at `pending` alarms. When one fires, it flips to `firing` (so it doesn't fire twice), then becomes `done` after you dismiss it, or back to `pending` with a new time if you snooze.

Old `done` alarms are kept for 24 hours and then quietly filtered out on the next load. This is so recent history doesn't completely vanish.

---

## Parsing time input

This is one of the trickier parts. People type time in all kinds of ways — `7:30`, `730`, `07:30`, `7:30am`, `7.30pm` — and `parse_time` tries to handle all of them.

The logic goes roughly:

- Strip whitespace, lowercase everything, replace `.` with `:` (so `7.30` becomes `7:30`)
- Pull off `am`/`pm` suffix if present
- If there's a `:`, split on it to get hours and minutes
- If it's a plain number, zero-pad it to 4 digits and split in half (`730` → `0730` → `07:30`)
- Apply AM/PM correction — notably, `12am` becomes midnight (hour 0) and `12pm` stays as noon
- If the resulting time has already passed today, schedule it for tomorrow

If anything doesn't parse, it raises a `ValueError` with a human-readable message that shows up in the UI.

---

## The home screen

`draw_home` is called every second from the main loop. It:

- Clears the terminal completely (using the ANSI escape `\033[H\033[J`)
- Prints the current time and date in a little box
- Shows a countdown to the next pending alarm
- Prints the menu

The countdown is just: take the alarm's scheduled datetime, subtract `datetime.now()`, and format the remaining seconds as `HH:MM:SS`. If there are no alarms, it says "no alarms set" instead.

The menu is minimal on purpose — just key hints on a single line.

---

## The four screens

Each screen follows the same pattern: clear, show content, wait for a keypress, clear again before returning. That last clear is important — without it, leftover text from the screen bleeds into the home display.

**Add (`screen_add`)** — prompts for a time string and an optional label, parses the time, and appends a new alarm object to the JSON file. If parsing fails, it shows the error and waits for a keypress rather than crashing.

**View (`screen_view`)** — lists all pending alarms with their countdown. The color changes based on urgency: cyan normally, yellow under 5 minutes, red under 1 minute.

**Delete (`screen_delete`)** — shows the list with IDs, asks you to type an ID, and removes that alarm from the file. If the ID doesn't exist, it tells you rather than silently doing nothing.

**Clear (`screen_clear`)** — asks for confirmation (`y/n`), then marks all pending alarms as `cancelled`. Cancelled alarms are effectively dead — `pending()` ignores them.

---

## When an alarm fires

`check_and_fire` runs in the background thread forever. Every second it loads the alarm file, checks if any pending alarm's time has passed, and if so calls `fire_alarm`.

`fire_alarm` takes over the terminal:

- Clears the screen
- Draws a big red alarm banner with the label and current time
- Beeps — it tries `winsound.Beep` first (a proper Windows beep at 1000 Hz), and falls back to writing `\a` (the ASCII bell character) if that fails
- Starts _another_ thread (`_read_keys`) that listens for keypresses
- Loops, printing an animated "ringing..." line, until either snooze or dismiss is pressed

The keypress detection uses three `threading.Event` objects — `_snooze`, `_dismiss`, and `_stop`. The `_read_keys` thread sets one of the first two when it sees the right key, and the main ringing loop is checking both in its condition. `_stop` tells `_read_keys` to exit cleanly once the loop ends.

After you respond:

- **Dismiss** → status becomes `done`, alarm is gone
- **Snooze** → time is pushed forward by 5 minutes (the default), status goes back to `pending`, label gets `[snoozed]` prepended

---

## Reading keypresses

There are two different keypress functions:

`getch()` — blocks until a key is pressed. Used inside interactive screens where you want to wait. Special keys (arrows, function keys) send two characters starting with `\x00` or `\xe0`; the second character is discarded.

`getch_timeout(timeout=1)` — polls for a keypress but gives up after `timeout` seconds. Used in the main loop so the home screen still redraws every second even when you're not pressing anything.

Both use `msvcrt` — the Windows-specific C runtime module. This is why the script is Windows-only. On Linux/Mac you'd use `termios` instead.

---

## ANSI colors

The color codes at the top are just shortcuts:

| Variable | Meaning                                           |
| -------- | ------------------------------------------------- |
| `R`      | Red — errors, urgent countdowns, alarm banner     |
| `Y`      | Yellow — warnings, "scheduling for tomorrow" note |
| `G`      | Green — success messages                          |
| `C`      | Cyan — normal countdowns, "next alarm" line       |
| `B`      | Bold — labels, menu keys                          |
| `D`      | Dim — secondary info, IDs, "press any key"        |
| `X`      | Reset — always put this after a colored string    |

Windows doesn't support ANSI codes in the terminal by default, so `enable_ansi()` calls the Windows API to switch on that mode before anything is printed.

---

## One subtle thing worth noting

The file is reloaded from disk every time `check_and_fire` runs its loop. This means if you add or delete an alarm through the UI, the background thread picks up the change automatically on its next tick — no inter-thread communication needed. The file on disk is the shared state. It's simple and it works.
