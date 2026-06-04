# Alarm Clock CLI – Design Thinking & Approach

## 1. Problem Understanding

Build a **CLI-based alarm clock in Python** with no UI framework and no database.

Key expectations:

- Add alarms
- Persist alarms across runs
- Trigger alarms at correct time
- Allow snooze and dismiss
- Simple CLI interaction
- Demonstrate engineering judgment, not feature volume

---

## 2. Requirements (Self-defined)

Since the spec is open-ended, I defined the following:

### Functional Requirements

- Create alarm with time + optional label
- Store alarms persistently
- Display upcoming alarms
- Trigger alarm at correct time
- Snooze alarm (reschedule)
- Dismiss alarm (mark done)
- Delete / clear alarms

### Non-Functional Requirements

- Runs in terminal only
- Cross-session persistence using file storage
- Low latency alarm checking
- Non-blocking user experience
- No external dependencies or services

---

## 3. Design Options Considered

### Option A — Simple Polling Loop (Single Thread)

**Idea:** Main loop continuously checks time every second and fires alarms when due.

**Pros:**

- Very simple to implement
- Easy to debug
- No concurrency complexity

**Cons:**

- Blocks UI responsiveness
- Poor user experience for interaction
- Hard to manage snooze/dismiss cleanly

---

### Option B — Scheduler Thread + CLI Loop _(Chosen)_

**Idea:** Main thread handles CLI while a background thread monitors alarms.

**Pros:**

- Responsive CLI
- Separation of concerns
- Supports multiple alarms cleanly
- Better UX

**Cons:**

- Requires thread synchronization
- Slightly more complex state handling

---

### Option C — OS Scheduler (cron-like approach)

**Idea:** Delegate scheduling to OS-level scheduler.

**Pros:**

- Very reliable
- Minimal Python logic

**Cons:**

- Not portable
- Cannot support dynamic snooze updates
- Not suitable for interactive CLI

---

### Option D — Priority Queue / Heap Scheduler

**Idea:** Use min-heap sorted by alarm time.

**Pros:**

- Efficient scheduling
- Clean algorithmic structure

**Cons:**

- Still needs threading for CLI interaction
- More complexity than needed for this exercise

---

## 4. Final Architecture

```
CLI Loop (User Input)
         |
         v
Alarm Manager (JSON file storage)
         |
         v
Background Scheduler Thread (1s polling)
         |
         v
Alarm Trigger Engine  →  snooze / dismiss handling
```

---

## 5. Key Design Decisions

### 1. JSON File Storage

- Simple persistence layer
- Human-readable and easy to debug
- No DB overhead required

### 2. Threading Model

- One thread for UI interaction
- One daemon thread for alarm checking
- Prevents blocking during user input

### 3. Alarm State Model

```json
{
  "id": 1,
  "time": "ISO-8601 datetime",
  "label": "string",
  "status": "pending | firing | done | cancelled",
  "snooze": 5
}
```

### 4. Time Handling

- All inputs converted to `datetime`
- Stored in ISO format
- Compared using `datetime.now()`

### 5. CLI Interaction Model

- Keyboard-driven navigation
- Menu-based interface
- Minimal typing required during runtime

### 6. Why Option B Was Chosen

This approach was selected because it:

- Balances simplicity and functionality
- Keeps UI responsive
- Demonstrates concurrency understanding
- Avoids over-engineering
- Fits well within a 30-minute build constraint

---

## 6. Trade-offs

| Decision     | Alternative             | Reason for Choice           |
| ------------ | ----------------------- | --------------------------- |
| Threading    | Single-loop simplicity  | UI responsiveness           |
| JSON storage | Database                | No overhead, human-readable |
| Polling      | Event-driven scheduling | Simpler implementation      |

These trade-offs were intentional to prioritize **clarity, correctness, and practical engineering judgment** under time constraints.

---

## 7. Future Improvements

- Replace JSON with SQLite for scalability
- Use heap-based scheduler for efficiency
- Add recurring alarms
- Cross-platform keyboard input handling
- Add unit tests for time parsing logic
- Improve logging and observability
- Add sound customization per alarm

---

## 8. Final Decision

**Implemented: Option B — Threaded Scheduler + CLI Loop with JSON persistence**

This provides the best balance between usability, simplicity, and engineering rigor within the constraints of the assignment.
