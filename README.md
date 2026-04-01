# PawPal+

A daily pet care scheduler built with Python and Streamlit. Enter your pet's tasks, set a time budget, and PawPal+ generates a prioritized schedule — sorted by start time, checked for conflicts, and explained in plain English.

---

## 📸 Demo

<a href="/course_images/ai110/demo_screenshot.png" target="_blank"><img src='/course_images/ai110/demo_screenshot.png' title='PawPal App' width='' alt='PawPal App' class='center-block' /></a>

---

## Features

- **Greedy priority scheduling** — `Scheduler.generate_schedule()` ranks all pending tasks by frequency urgency (`daily → weekly → monthly → as-needed`) and, within the same tier, by shortest duration first. Tasks are then fitted one-by-one into the owner's time budget; a task is scheduled if its duration fits in the remaining time, otherwise it is skipped. The algorithm never backtracks.

- **Sorting by time** — `Scheduler.sort_by_time()` orders the task list chronologically by `HH:MM` start time. Internally, start times are compared as zero-padded strings (e.g. `"08:00" < "18:30"`), which sort correctly as plain text without any date parsing. Tasks with no start time are placed last using the sentinel value `"99:99"`.

- **Conflict warnings** — `Scheduler.detect_conflicts()` detects overlapping time windows using a sweep-line algorithm. Each task's `start_time` is converted to `start_minutes` (minutes since midnight) once at construction. The method sorts timed tasks by `start_minutes`, then for each task checks only the tasks that follow it — breaking out of the inner loop as soon as a task starts at or after the current task's end time, since no later task can overlap either.

- **Daily recurrence** — `Task.next_occurrence()` returns a new `Task` instance due on the next date based on frequency: `+1 day` for daily, `+7 days` for weekly, `+30 days` for monthly. The original task is never mutated. `Scheduler.mark_task_complete(pet, task)` calls this in one step — marking the task done and appending the follow-up to the pet's task list. `as-needed` tasks return `None` and are not re-queued.

- **Pet and status filtering** — `Scheduler.filter_by_pet(name)` returns all tasks belonging to a named pet (case-insensitive match). `Scheduler.filter_by_status(completed)` splits tasks into done or pending. `Scheduler.get_tasks_by_pet()` groups all pending tasks into a `dict` keyed by pet name — used by the UI to display per-pet workloads.

- **Clear schedule output** — `DailyPlan.display()` formats scheduled and skipped tasks as labelled lists with per-task reasoning. `DailyPlan.get_summary()` returns a `dict` with `tasks_scheduled`, `tasks_skipped`, and `total_duration` — used by the UI to populate the three summary metric tiles.

---

## Project structure

```
pawpal_system.py      # Core classes: Task, Pet, Owner, DailyPlan, Scheduler
app.py                # Streamlit UI
tests/
  test_pawpal.py      # 47-test pytest suite
uml_final.png         # Class diagram (rendered)
uml_final.mmd         # Class diagram (Mermaid source)
```

---

## Setup

**Requirements:** Python 3.10+

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

---

## Running the app

```bash
streamlit run app.py
```

The app opens in your browser at `http://localhost:8501`.

---

## How to use

### 1. Owner & Pet Setup
Enter your name, how many minutes you have available today, your pet's name, and species. These are set once per session.

### 2. Add tasks
Fill in the task form:

| Field | Description | Example |
|---|---|---|
| Task title | What needs to happen | `Morning walk` |
| Duration (min) | How long it takes | `30` |
| Frequency | How often it recurs | `daily` |
| Start time | Optional `HH:MM` window | `08:00` |

Click **Add task**. The task list below updates immediately, sorted by start time.

> If two tasks have overlapping time windows, a conflict warning appears above the table. Edit one task's start time to resolve it before generating a schedule.

### 3. Generate a schedule
Click **Generate schedule**. PawPal+ will:

1. Filter out completed tasks
2. Sort remaining tasks by frequency urgency, then shortest-first within each tier
3. Fit tasks into your available time budget in that order
4. Display scheduled tasks (green) and skipped tasks (red) with a reason for each decision

---

## Scheduling logic

PawPal+ uses a **greedy first-fit algorithm**:

- Tasks are sorted by `FREQUENCY_ORDER`: `daily → weekly → monthly → as-needed`
- Within the same frequency, shorter tasks are scheduled first
- A task is scheduled if `task.duration_minutes <= time_remaining`; otherwise it is skipped
- The scheduler never backtracks — once time runs out, later tasks are skipped even if a different combination would fit

This approach is fast, predictable, and matches real-world pet care priorities: urgent short tasks are never bumped by a long low-priority one.

---

## Class overview

| Class | Responsibility |
|---|---|
| `Task` | Stores one care activity; tracks completion, recurrence, and time window |
| `Pet` | Owns a list of tasks; filters pending vs. completed |
| `Owner` | Holds the time budget; aggregates tasks across all pets |
| `Scheduler` | Sorts, filters, schedules, and detects conflicts |
| `DailyPlan` | Holds the output of a scheduling run; formats display and summary |

See [uml_final.png](uml_final.png) for the full class diagram.

---

## Testing PawPal+

```bash
python -m pytest tests/test_pawpal.py -v
```

### What the tests cover

| Area | What is verified |
|---|---|
| **Task** | Defaults, `mark_complete`, `reset`, invalid frequency raises `ValueError`, case normalization, `is_due_today`, `start_minutes` parsing |
| **Recurrence** | `next_occurrence()` for daily / weekly / monthly; `as-needed` returns `None`; `start_time` is preserved |
| **Pet / Owner** | Task lists, pending filtering, multi-pet aggregation |
| **Sorting** | `sort_by_time()` is chronological with untimed tasks last; `prioritize_tasks()` breaks ties by duration |
| **Scheduling** | Fits within budget; exact-fit scheduled; zero minutes skips all; no pets = empty plan; completed tasks excluded |
| **Recurrence (scheduler)** | `mark_task_complete()` appends a dated follow-up; `as-needed` does not recur |
| **Filtering** | `filter_by_pet()` is case-insensitive; `filter_by_status()` splits correctly; `get_tasks_by_pet()` excludes completed |
| **Conflict detection** | Overlaps flagged; same start time flagged; adjacent windows not flagged; single task = no warnings |
| **DailyPlan** | `get_summary()` counts are accurate; `display()` handles empty plan |

### Confidence level

**★★★★☆ (4 / 5)**

All 47 tests pass, covering the core scheduling loop, sorting, recurrence, and conflict detection — including boundary cases (zero time, exact fit, duplicate start times). One star withheld: the Streamlit UI layer (`app.py`) has no automated tests, so end-to-end rendering paths are verified manually only.

---

## Smarter scheduling — implementation notes

**`Scheduler.sort_by_time()`** — sorts by `HH:MM` string directly; no date parsing needed because zero-padded 24-hour strings sort correctly as plain text. Tasks with no `start_time` sort as `"99:99"` and fall to the end.

**`Scheduler.detect_conflicts()`** — converts start times to `start_minutes` (stored on `Task` at construction time), sorts by that value, then runs a sweep-line with an early `break`: once a task starts at or after the current task's end, no later task can overlap it either.

**`Task.next_occurrence()`** — returns a new `Task` instance with `due_date = self.due_date + timedelta(days)`. The original task is not mutated. `as-needed` tasks return `None` because they have no defined cadence.

**Conflict boundary rule** — two tasks that *touch* (task A ends at `09:00`, task B starts at `09:00`) are **not** flagged. Only true overlaps (`start_b < end_a`) produce a warning.
