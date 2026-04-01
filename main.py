from datetime import date
from pawpal_system import Owner, Pet, Task, Scheduler

# --- Create Owner ---
owner = Owner(name="Jordan", available_minutes=90)

# --- Create Pets ---
dog = Pet(name="Mochi", species="dog")
cat = Pet(name="Luna", species="cat")

# --- Add Tasks OUT OF ORDER (later times first) ---
dog.add_task(Task("Evening walk",    duration_minutes=30, frequency="daily",   start_time="18:00"))
dog.add_task(Task("Feed breakfast",  duration_minutes=10, frequency="daily",   start_time="07:30"))
dog.add_task(Task("Brush coat",      duration_minutes=15, frequency="weekly",  start_time="10:00"))
dog.add_task(Task("Morning walk",    duration_minutes=30, frequency="daily",   start_time="08:00"))

cat.add_task(Task("Nail trim",        duration_minutes=20, frequency="weekly", start_time="11:00"))
cat.add_task(Task("Clean litter box", duration_minutes=10, frequency="daily",  start_time="09:00"))
cat.add_task(Task("Feed breakfast",   duration_minutes=5,  frequency="daily",  start_time="07:45"))

# --- Intentional conflicts for detect_conflicts() demo ---
# Mochi's "Evening walk" starts at 18:00 and lasts 30 min (ends 18:30)
# These two tasks overlap with it:
dog.add_task(Task("Playtime",      duration_minutes=20, frequency="daily", start_time="18:15"))  # same pet, overlaps
cat.add_task(Task("Evening feed",  duration_minutes=15, frequency="daily", start_time="18:20"))  # diff pet, overlaps

# --- Register Pets with Owner ---
owner.add_pet(dog)
owner.add_pet(cat)

scheduler = Scheduler(owner)

# ── 0. RECURRENCE DEMO ───────────────────────────────────────────
print("=" * 40)
print("   RECURRENCE: mark_task_complete()")
print("=" * 40)
walk_task = dog.tasks[3]  # "Morning walk"
next_walk = scheduler.mark_task_complete(dog, walk_task)
print(f"  Completed : {walk_task.description} (due {walk_task.due_date})")
if next_walk:
    print(f"  Next due  : {next_walk.description} (due {next_walk.due_date})")

# Mark a weekly task complete to show 7-day offset
brush_task = dog.tasks[2]  # "Brush coat" (weekly)
next_brush = scheduler.mark_task_complete(dog, brush_task)
print(f"  Completed : {brush_task.description} (due {brush_task.due_date})")
if next_brush:
    print(f"  Next due  : {next_brush.description} (due {next_brush.due_date})")

# ── 1. SORT BY TIME ──────────────────────────────────────────────
print("=" * 40)
print("   TASKS SORTED BY START TIME")
print("=" * 40)
for pet, task in scheduler.sort_by_time():
    status = "done" if task.completed else "pending"
    print(f"  {task.start_time or '??:??'}  [{pet.name}] {task.description} ({status})")

# ── 2. FILTER BY PET ─────────────────────────────────────────────
print()
print("=" * 40)
print("   FILTER: Mochi's tasks only")
print("=" * 40)
for pet, task in scheduler.filter_by_pet("Mochi"):
    status = "done" if task.completed else "pending"
    print(f"  [{pet.name}] {task.description} — {status}")

# ── 3. FILTER BY STATUS: completed ───────────────────────────────
print()
print("=" * 40)
print("   FILTER: completed tasks")
print("=" * 40)
completed = scheduler.filter_by_status(completed=True)
if completed:
    for pet, task in completed:
        print(f"  [{pet.name}] {task.description}")
else:
    print("  (none)")

# ── 4. FILTER BY STATUS: pending ─────────────────────────────────
print()
print("=" * 40)
print("   FILTER: pending tasks")
print("=" * 40)
for pet, task in scheduler.filter_by_status(completed=False):
    print(f"  [{pet.name}] {task.description} ({task.frequency})")

# ── 5. CONFLICT DETECTION ────────────────────────────────────────
print()
print("=" * 40)
print("   CONFLICT DETECTION")
print("=" * 40)
conflicts = scheduler.detect_conflicts()
if conflicts:
    for warning in conflicts:
        print(f"  {warning}")
else:
    print("  No conflicts found.")

# ── 6. GENERATE SCHEDULE ─────────────────────────────────────────
print()
print("=" * 40)
print("       TODAY'S SCHEDULE")
print("=" * 40)
print(f"Owner : {owner.name}")
print(f"Pets  : {', '.join(p.name for p in owner.pets)}")
print(f"Budget: {owner.get_available_time()} min")
print("-" * 40)
plan = scheduler.generate_schedule()
print(scheduler.explain_plan(plan))
print("-" * 40)
summary = plan.get_summary()
print(f"Scheduled : {summary['tasks_scheduled']} tasks")
print(f"Skipped   : {summary['tasks_skipped']} tasks")
print(f"Time used : {summary['total_duration']} min")
print("=" * 40)
