#!/usr/bin/env python3
"""alarm.py - CLI alarm clock (Windows). Run: python alarm.py"""

import json, sys, time, threading, msvcrt
from datetime import datetime, timedelta
from pathlib import Path

DATA_FILE = Path(__file__).parent / "alarms.json"
DEFAULT_SNOOZE = 5
R,Y,G,C,B,D,X = "\033[91m","\033[93m","\033[92m","\033[96m","\033[1m","\033[2m","\033[0m"
_snooze, _dismiss, _stop = threading.Event(), threading.Event(), threading.Event()


# ── helpers ───────────────────────────────────────────────────────────────────

def clear(): 
    print("\033[H\033[J", end="")

def enable_ansi():
    import ctypes
    k = ctypes.windll.kernel32
    k.SetConsoleMode(k.GetStdHandle(-11), 7)

def getch():
    ch = msvcrt.getwch()
    if ch in ("\x00", "\xe0"): 
        msvcrt.getwch(); 
        return ""
    return ch

def getch_timeout(timeout=1):
    start = time.time()
    while time.time() - start < timeout:
        if msvcrt.kbhit(): 
            return getch()
        time.sleep(0.01)
    return None


# ── time / persistence ────────────────────────────────────────────────────────

def parse_time(raw):
    s = raw.strip().lower().replace(".", ":")
    am_pm = None
    if s.endswith("am"): 
        am_pm, s = "am", s[:-2].strip()
    elif s.endswith("pm"): 
        am_pm, s = "pm", s[:-2].strip()
    
    h = m = None
    if ":" in s:
        try: 
            parts = s.split(":"); 
            h, m = int(parts[0]), int(parts[1])
        except (ValueError, IndexError): 
            pass
    
    elif s.isdigit():
        p = s.zfill(4) 
        h, m = int(p[:2]), int(p[2:])
        if h > 23: 
            h, m = int(s[0]), int(s[1:])

    if h is None: 
        raise ValueError(f"couldn't read '{raw}' — try 07:30 or 7:30am")
    
    if am_pm == "am" and h == 12: 
        h = 0
    elif am_pm == "pm" and h != 12: 
        h += 12
    
    
    if not 0 <= h <= 23: 
        raise ValueError(f"hour {h} out of range")
    
    if not 0 <= m <= 59: 
        raise ValueError(f"minute {m} out of range")
    
    
    dt = datetime.now().replace(hour=h, minute=m, second=0, microsecond=0)
    tomorrow = dt <= datetime.now()
    
    if tomorrow: 
        dt += timedelta(days=1)
    
    return dt, tomorrow

def load():
    if not DATA_FILE.exists(): 
        return []
    try:
        alarms = json.load(open(DATA_FILE))
        cutoff = (datetime.now() - timedelta(days=1)).isoformat()
        return [a for a in alarms if a["status"] != "done" or a["time"] > cutoff]
    except Exception: return []

def save(alarms):
    json.dump(alarms, open(DATA_FILE, "w"), indent=2)

def next_id(alarms): 
    return max((a["id"] for a in alarms), default=0) + 1

def pending(alarms=None):
    if alarms is None: 
        alarms = load()
    return sorted([a for a in alarms if a["status"] == "pending"], key=lambda x: x["time"])


# ── screens ───────────────────────────────────────────────────────────────────

def draw_home():
    clear(); now = datetime.now(); alarms = pending()
    print(f"\n  +{'─'*29}+")
    print(f"  |  {B}{now.strftime('%I:%M:%S %p')}{X}                |")
    print(f"  |  {D}{now.strftime('%A, %b %d')}{X}           |")
    print(f"  +{'─'*29}+\n")

    if alarms:
        dt = datetime.fromisoformat(alarms[0]["time"])
        s = max(int((dt - now).total_seconds()), 0)
        print(f"  {C}next: {alarms[0]['label']} in {s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}{X}")

    else:
        print(f"  {D}no alarms set{X}")
    print(f"\n  {B}[1]{X} add  {B}[2]{X} view  {B}[3]{X} delete  {B}[4]{X} clear  {B}[q]{X} quit\n")

def screen_add():
    clear()
    print(f"\n  {B}add alarm{X}\n")
    try:
        raw = input("  time (e.g. 07:30, 7:30am): ").strip()
        
        if not raw: 
            return
        
        dt, tomorrow = parse_time(raw)
        label = input("  label (optional): ").strip() or "alarm"
        alarms = load()
        
        alarms.append({"id": next_id(alarms), "time": dt.isoformat(),
                        "label": label, "snooze": DEFAULT_SNOOZE, "status": "pending"})
        
        save(alarms)
        
        note = f"  {Y}(scheduling for tomorrow){X}" if tomorrow else ""
        
        print(f"\n  {G}+ alarm set - {dt.strftime('%I:%M %p')}  {label}{X} {note}")
    
    except ValueError as e:
        clear()
        print(f"\n  {B}add alarm{X}\n"); print(f"  {R}x {e}{X}")
    
    except (KeyboardInterrupt, EOFError): 
        pass
    
    print(f"\n  {D}press any key{X}")
    getch()
    clear()

def screen_view():
    clear()
    print(f"\n  {B}alarms{X}\n")
    alarms = pending()
    now = datetime.now()
    
    if not alarms: 
        print(f"  {D}none{X}")
    
    for a in alarms:
        dt = datetime.fromisoformat(a["time"])
        s = max(int((dt - now).total_seconds()), 0)
        col = R if s < 60 else Y if s < 300 else C
        print(f"  {D}#{a['id']}{X}  {dt.strftime('%I:%M %p')}  {a['label']:<24} {col}in {s//3600:02d}:{(s%3600)//60:02d}:{s%60:02d}{X}")
    
    print(f"\n  {D}press any key{X}")
    getch()
    clear()

def screen_delete():
    clear()
    print(f"\n  {B}delete alarm{X}\n")
    alarms = pending()
    
    if not alarms:
        print(f"  {D}nothing to delete{X}\n\n  {D}press any key{X}")
        getch()
        clear()
        return
    
    for a in alarms:
        print(f"  {D}#{a['id']}{X}  {datetime.fromisoformat(a['time']).strftime('%I:%M %p')}  {a['label']}")
    print()
    
    try:
        alarm_id = int(input("  id to delete: ").strip())
        all_alarms = load()
        filtered = [a for a in all_alarms if a["id"] != alarm_id]
        if len(filtered) == len(all_alarms): 
            print(f"\n  {R}no alarm #{alarm_id}{X}")
        else: 
            save(filtered)
            print(f"\n  {G}+ removed{X}")
    except (ValueError, KeyboardInterrupt, EOFError): 
        print(f"\n  {D}cancelled{X}")
    
    print(f"\n  {D}press any key{X}")
    getch()
    clear()

def screen_clear():
    clear()
    alarms = pending()
    
    if not alarms:
        print(f"\n  {D}nothing to clear{X}\n\n  {D}press any key{X}")
        getch()
        clear()
        return
    
    print(f"\n  remove {len(alarms)} alarm(s)? [y/n] ", end="", flush=True)
    ch = getch()
    print(ch)
    
    if ch.lower() == "y":
        all_alarms = load()
        for a in all_alarms:
            if a["status"] == "pending": 
                a["status"] = "cancelled"
        save(all_alarms)
        print(f"\n  {G}+ cleared{X}")
    
    else: 
        print(f"\n  {D}cancelled{X}")
    
    print(f"\n  {D}press any key{X}")
    getch()
    clear()


# ── alarm firing ──────────────────────────────────────────────────────────────

def _read_keys():
    while not _stop.is_set():
        if msvcrt.kbhit():
            
            ch = msvcrt.getwch().lower()
            
            if ch == "s": 
                _snooze.set()
                break
            
            elif ch in ("d", "q", " ", "\r", "\n"): 
                _dismiss.set()
                break
        time.sleep(0.05)

def fire_alarm(alarm):
    clear(); snooze_mins = alarm.get("snooze", DEFAULT_SNOOZE)
    print(f"\n{R}{B}  +{'='*38}+")
    print(f"  |  *** ALARM                            |")
    print(f"  |  {alarm['label']:<36}|")
    print(f"  |  {datetime.now().strftime('%I:%M:%S %p'):<36}|")
    print(f"  +{'='*38}+{X}\n")
    try:
        import winsound
        for _ in range(3): 
            winsound.Beep(1000, 400)
            time.sleep(0.2)
    
    except Exception:
        for _ in range(3): 
            sys.stdout.write("\a")
            sys.stdout.flush()
            time.sleep(0.4)
    
    print(f"  {B}[s]{X} snooze {snooze_mins}min    {B}[d]{X} dismiss\n")
    
    _snooze.clear()
    _dismiss.clear()
    _stop.clear()
    
    threading.Thread(target=_read_keys, daemon=True).start()
    i = 0
    while not _snooze.is_set() and not _dismiss.is_set():
        sys.stdout.write(f"\r  {R}ringing{'.'*(i%4):<4}{X}  [s] snooze  [d] dismiss  ")
        sys.stdout.flush()
        i += 1 
        time.sleep(0.5)
    _stop.set() 
    print()
    clear()
    return "snooze" if _snooze.is_set() else "dismiss"

def check_and_fire():
    while True:
        try:
            alarms = load(); now = datetime.now()
            for a in alarms:
                if a["status"] == "pending" and datetime.fromisoformat(a["time"]) <= now:
                    a["status"] = "firing"; save(alarms)
                    action = fire_alarm(a)
                    alarms = load()
                    for alarm in alarms:
                    
                        if alarm["id"] == a["id"]:
                            if action == "snooze":
                                alarm["time"] = (now + timedelta(minutes=a.get("snooze", DEFAULT_SNOOZE))).isoformat()
                                alarm["status"] = "pending"; alarm["label"] = f"[snoozed] {a['label']}"
                            else: 
                                alarm["status"] = "done"
                    
                    save(alarms)
                    time.sleep(1)
        except Exception: pass
        time.sleep(1)


# ── main ──────────────────────────────────────────────────────────────────────

def main():
    enable_ansi(); clear()
    print("\033[?25l", end="")
    threading.Thread(target=check_and_fire, daemon=True).start()
    while True:
        draw_home()
        ch = getch_timeout(1)
        if ch == "1":        screen_add()
        elif ch == "2":      screen_view()
        elif ch == "3":      screen_delete()
        elif ch == "4":      screen_clear()
        elif ch in ("q","Q"):
            print("\033[?25h", end="")
            print(f"\n  {D}alarms are saved. bye.{X}\n"); break

if __name__ == "__main__":
    clear()
    main()