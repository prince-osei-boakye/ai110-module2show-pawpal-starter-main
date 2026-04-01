import pytest
from datetime import date, timedelta
from pawpal_system import Owner, Pet, Task, Scheduler


# --- Fixtures ---

@pytest.fixture
def basic_owner():
    return Owner(name="Jordan", available_minutes=60)

@pytest.fixture
def dog():
    pet = Pet(name="Mochi", species="dog")
    pet.add_task(Task("Morning walk",   duration_minutes=30, frequency="daily"))
    pet.add_task(Task("Feed breakfast", duration_minutes=10, frequency="daily"))
    pet.add_task(Task("Brush coat",     duration_minutes=15, frequency="weekly"))
    return pet

@pytest.fixture
def cat():
    pet = Pet(name="Luna", species="cat")
    pet.add_task(Task("Clean litter box", duration_minutes=10, frequency="daily"))
    pet.add_task(Task("Feed breakfast",   duration_minutes=5,  frequency="daily"))
    return pet


# --- Task tests ---

def test_task_defaults():
    t = Task("Bath time", duration_minutes=20, frequency="weekly")
    assert t.completed is False
    assert t.frequency == "weekly"

def test_task_mark_complete():
    t = Task("Feed", duration_minutes=5, frequency="daily")
    t.mark_complete()
    assert t.completed is True

def test_task_reset():
    t = Task("Feed", duration_minutes=5, frequency="daily")
    t.mark_complete()
    t.reset()
    assert t.completed is False

def test_task_invalid_frequency():
    with pytest.raises(ValueError):
        Task("Bad task", duration_minutes=10, frequency="hourly")

def test_task_frequency_normalized():
    t = Task("Walk", duration_minutes=20, frequency="Daily")
    assert t.frequency == "daily"

def test_task_is_due_today_daily_incomplete():
    t = Task("Walk", duration_minutes=20, frequency="daily")
    assert t.is_due_today() is True

def test_task_is_due_today_daily_completed():
    t = Task("Walk", duration_minutes=20, frequency="daily")
    t.mark_complete()
    assert t.is_due_today() is False

def test_task_is_due_today_weekly():
    t = Task("Brush", duration_minutes=15, frequency="weekly")
    assert t.is_due_today() is False


# --- Pet tests ---

def test_pet_add_and_get_tasks(dog):
    assert len(dog.get_tasks()) == 3

def test_pet_get_pending_tasks(dog):
    dog.get_tasks()[0].mark_complete()
    pending = dog.get_pending_tasks()
    assert len(pending) == 2


# --- Owner tests ---

def test_owner_add_pets(basic_owner, dog, cat):
    basic_owner.add_pet(dog)
    basic_owner.add_pet(cat)
    assert len(basic_owner.pets) == 2

def test_owner_get_all_tasks(basic_owner, dog, cat):
    basic_owner.add_pet(dog)
    basic_owner.add_pet(cat)
    all_tasks = basic_owner.get_all_tasks()
    assert len(all_tasks) == 5  # 3 dog + 2 cat

def test_owner_get_all_pending_tasks(basic_owner, dog, cat):
    basic_owner.add_pet(dog)
    basic_owner.add_pet(cat)
    dog.get_tasks()[0].mark_complete()
    pending = basic_owner.get_all_pending_tasks()
    assert len(pending) == 4  # 1 dog task completed


# --- Scheduler tests ---

def test_schedule_fits_within_time(basic_owner, dog):
    basic_owner.add_pet(dog)
    scheduler = Scheduler(basic_owner)
    plan = scheduler.generate_schedule()
    assert plan.total_duration <= basic_owner.get_available_time()

def test_schedule_skips_completed_tasks(basic_owner, dog):
    dog.get_tasks()[0].mark_complete()  # complete Morning walk (30 min)
    basic_owner.add_pet(dog)
    scheduler = Scheduler(basic_owner)
    plan = scheduler.generate_schedule()
    scheduled_descriptions = [t.description for _, t, _ in plan.scheduled_items]
    assert "Morning walk" not in scheduled_descriptions

def test_schedule_skips_tasks_that_dont_fit():
    owner = Owner(name="Alex", available_minutes=10)
    pet = Pet(name="Rex", species="dog")
    pet.add_task(Task("Long walk", duration_minutes=60, frequency="daily"))
    pet.add_task(Task("Feed",      duration_minutes=5,  frequency="daily"))
    owner.add_pet(pet)
    scheduler = Scheduler(owner)
    plan = scheduler.generate_schedule()
    assert len(plan.skipped_items) == 1
    assert plan.skipped_items[0][1].description == "Long walk"

def test_schedule_daily_before_weekly(basic_owner, dog):
    basic_owner.add_pet(dog)
    scheduler = Scheduler(basic_owner)
    plan = scheduler.generate_schedule()
    frequencies = [task.frequency for _, task, _ in plan.scheduled_items]
    daily_indices = [i for i, f in enumerate(frequencies) if f == "daily"]
    weekly_indices = [i for i, f in enumerate(frequencies) if f == "weekly"]
    if daily_indices and weekly_indices:
        assert max(daily_indices) < min(weekly_indices)

def test_schedule_empty_no_tasks(basic_owner):
    pet = Pet(name="Empty", species="cat")
    basic_owner.add_pet(pet)
    scheduler = Scheduler(basic_owner)
    plan = scheduler.generate_schedule()
    assert len(plan.scheduled_items) == 0
    assert plan.total_duration == 0

def test_schedule_multiple_pets(basic_owner, dog, cat):
    basic_owner.add_pet(dog)
    basic_owner.add_pet(cat)
    scheduler = Scheduler(basic_owner)
    plan = scheduler.generate_schedule()
    pet_names = {pet.name for pet, _, _ in plan.scheduled_items}
    assert "Mochi" in pet_names
    assert "Luna" in pet_names


# --- Task.next_occurrence tests ---

def test_next_occurrence_daily():
    today = date.today()
    t = Task("Feed", duration_minutes=5, frequency="daily", due_date=today)
    nxt = t.next_occurrence()
    assert nxt is not None
    assert nxt.due_date == today + timedelta(days=1)
    assert nxt.frequency == "daily"
    assert nxt.description == "Feed"

def test_next_occurrence_weekly():
    today = date.today()
    t = Task("Brush", duration_minutes=15, frequency="weekly", due_date=today)
    nxt = t.next_occurrence()
    assert nxt.due_date == today + timedelta(days=7)

def test_next_occurrence_monthly():
    today = date.today()
    t = Task("Vet visit", duration_minutes=60, frequency="monthly", due_date=today)
    nxt = t.next_occurrence()
    assert nxt.due_date == today + timedelta(days=30)

def test_next_occurrence_as_needed_returns_none():
    t = Task("Bath", duration_minutes=20, frequency="as-needed")
    assert t.next_occurrence() is None

def test_next_occurrence_preserves_start_time():
    t = Task("Walk", duration_minutes=30, frequency="daily", start_time="07:00")
    nxt = t.next_occurrence()
    assert nxt.start_time == "07:00"
    assert nxt.start_minutes == 7 * 60


# --- Task start_time / start_minutes tests ---

def test_task_start_minutes_parsed():
    t = Task("Walk", duration_minutes=20, frequency="daily", start_time="08:30")
    assert t.start_minutes == 8 * 60 + 30

def test_task_no_start_time():
    t = Task("Walk", duration_minutes=20, frequency="daily")
    assert t.start_time is None
    assert t.start_minutes is None


# --- Scheduler.sort_by_time tests ---

def test_sort_by_time_orders_correctly():
    owner = Owner("Sam", available_minutes=120)
    pet = Pet("Buddy", "dog")
    pet.add_task(Task("Evening walk", duration_minutes=30, frequency="daily", start_time="18:00"))
    pet.add_task(Task("Morning walk", duration_minutes=30, frequency="daily", start_time="07:00"))
    pet.add_task(Task("Grooming",     duration_minutes=20, frequency="weekly"))  # no start_time
    owner.add_pet(pet)
    scheduler = Scheduler(owner)
    sorted_tasks = scheduler.sort_by_time()
    times = [task.start_time for _, task in sorted_tasks]
    assert times == ["07:00", "18:00", None]

def test_sort_by_time_no_timed_tasks():
    owner = Owner("Sam", available_minutes=60)
    pet = Pet("Buddy", "dog")
    pet.add_task(Task("Feed", duration_minutes=5, frequency="daily"))
    owner.add_pet(pet)
    scheduler = Scheduler(owner)
    result = scheduler.sort_by_time()
    assert len(result) == 1
    assert result[0][1].start_time is None


# --- Scheduler.prioritize_tasks: duration tiebreak ---

def test_prioritize_shorter_duration_first_within_same_frequency():
    owner = Owner("Sam", available_minutes=120)
    pet = Pet("Buddy", "dog")
    pet.add_task(Task("Long feed",  duration_minutes=20, frequency="daily"))
    pet.add_task(Task("Short feed", duration_minutes=5,  frequency="daily"))
    owner.add_pet(pet)
    scheduler = Scheduler(owner)
    ordered = scheduler.prioritize_tasks()
    durations = [task.duration_minutes for _, task in ordered]
    assert durations == sorted(durations)


# --- Scheduler boundary: available_minutes edge cases ---

def test_schedule_task_fits_exactly():
    """Task duration == available_minutes should be scheduled (uses <= check)."""
    owner = Owner("Sam", available_minutes=30)
    pet = Pet("Rex", "dog")
    pet.add_task(Task("Walk", duration_minutes=30, frequency="daily"))
    owner.add_pet(pet)
    plan = Scheduler(owner).generate_schedule()
    assert len(plan.scheduled_items) == 1
    assert len(plan.skipped_items) == 0

def test_schedule_owner_zero_minutes():
    """Owner with 0 available minutes skips every task."""
    owner = Owner("Sam", available_minutes=0)
    pet = Pet("Rex", "dog")
    pet.add_task(Task("Feed", duration_minutes=5, frequency="daily"))
    owner.add_pet(pet)
    plan = Scheduler(owner).generate_schedule()
    assert len(plan.scheduled_items) == 0
    assert len(plan.skipped_items) == 1

def test_schedule_owner_no_pets():
    """Owner with no pets produces an empty plan without crashing."""
    owner = Owner("Sam", available_minutes=60)
    plan = Scheduler(owner).generate_schedule()
    assert plan.total_duration == 0
    assert len(plan.scheduled_items) == 0


# --- Scheduler.mark_task_complete ---

def test_mark_task_complete_recurring(basic_owner, dog):
    basic_owner.add_pet(dog)
    scheduler = Scheduler(basic_owner)
    task = dog.get_tasks()[0]  # Morning walk, daily
    original_due = task.due_date
    next_task = scheduler.mark_task_complete(dog, task)
    assert task.completed is True
    assert next_task is not None
    assert next_task.due_date == original_due + timedelta(days=1)
    assert next_task in dog.get_tasks()

def test_mark_task_complete_as_needed_no_recurrence(basic_owner):
    pet = Pet("Tweety", "bird")
    t = Task("Wing trim", duration_minutes=15, frequency="as-needed")
    pet.add_task(t)
    basic_owner.add_pet(pet)
    scheduler = Scheduler(basic_owner)
    result = scheduler.mark_task_complete(pet, t)
    assert t.completed is True
    assert result is None
    assert len(pet.get_tasks()) == 1  # no new task added


# --- Scheduler.filter_by_pet ---

def test_filter_by_pet_case_insensitive(basic_owner, dog):
    basic_owner.add_pet(dog)
    scheduler = Scheduler(basic_owner)
    result = scheduler.filter_by_pet("mochi")  # dog.name is "Mochi"
    assert len(result) == 3

def test_filter_by_pet_no_match(basic_owner, dog):
    basic_owner.add_pet(dog)
    scheduler = Scheduler(basic_owner)
    result = scheduler.filter_by_pet("NonExistent")
    assert result == []


# --- Scheduler.filter_by_status ---

def test_filter_by_status_completed(basic_owner, dog):
    basic_owner.add_pet(dog)
    dog.get_tasks()[0].mark_complete()
    scheduler = Scheduler(basic_owner)
    completed = scheduler.filter_by_status(completed=True)
    assert len(completed) == 1
    assert completed[0][1].description == "Morning walk"

def test_filter_by_status_pending(basic_owner, dog):
    basic_owner.add_pet(dog)
    dog.get_tasks()[0].mark_complete()
    scheduler = Scheduler(basic_owner)
    pending = scheduler.filter_by_status(completed=False)
    assert len(pending) == 2


# --- Scheduler.get_tasks_by_pet ---

def test_get_tasks_by_pet(basic_owner, dog, cat):
    basic_owner.add_pet(dog)
    basic_owner.add_pet(cat)
    scheduler = Scheduler(basic_owner)
    by_pet = scheduler.get_tasks_by_pet()
    assert set(by_pet.keys()) == {"Mochi", "Luna"}
    assert len(by_pet["Mochi"]) == 3
    assert len(by_pet["Luna"]) == 2

def test_get_tasks_by_pet_all_completed(basic_owner, dog):
    """Completed tasks are excluded from pending; dict entry disappears."""
    basic_owner.add_pet(dog)
    for t in dog.get_tasks():
        t.mark_complete()
    scheduler = Scheduler(basic_owner)
    by_pet = scheduler.get_tasks_by_pet()
    assert by_pet == {}


# --- DailyPlan.get_summary and display ---

def test_plan_get_summary(basic_owner, dog):
    basic_owner.add_pet(dog)
    plan = Scheduler(basic_owner).generate_schedule()
    summary = plan.get_summary()
    assert summary["tasks_scheduled"] == len(plan.scheduled_items)
    assert summary["tasks_skipped"] == len(plan.skipped_items)
    assert summary["total_duration"] == plan.total_duration

def test_plan_display_no_tasks(basic_owner):
    """display() with nothing scheduled returns the 'No tasks scheduled.' message."""
    pet = Pet("Ghost", "cat")
    basic_owner.add_pet(pet)
    plan = Scheduler(basic_owner).generate_schedule()
    output = plan.display()
    assert "No tasks scheduled." in output


# --- Scheduler.detect_conflicts ---

def test_detect_conflicts_overlapping():
    owner = Owner("Sam", available_minutes=120)
    pet = Pet("Buddy", "dog")
    # Walk 08:00–08:30, Feed 08:15 → overlaps
    pet.add_task(Task("Walk", duration_minutes=30, frequency="daily", start_time="08:00"))
    pet.add_task(Task("Feed", duration_minutes=10, frequency="daily", start_time="08:15"))
    owner.add_pet(pet)
    warnings = Scheduler(owner).detect_conflicts()
    assert len(warnings) == 1
    assert "Walk" in warnings[0]
    assert "Feed" in warnings[0]

def test_detect_conflicts_same_start_time():
    """Two tasks at the exact same start time should be flagged as a conflict."""
    owner = Owner("Sam", available_minutes=120)
    pet = Pet("Buddy", "dog")
    pet.add_task(Task("Walk", duration_minutes=30, frequency="daily", start_time="08:00"))
    pet.add_task(Task("Feed", duration_minutes=10, frequency="daily", start_time="08:00"))
    owner.add_pet(pet)
    warnings = Scheduler(owner).detect_conflicts()
    assert len(warnings) == 1

def test_detect_conflicts_adjacent_no_overlap():
    """Task A ends at 08:30, Task B starts at 08:30 — should NOT be flagged."""
    owner = Owner("Sam", available_minutes=120)
    pet = Pet("Buddy", "dog")
    pet.add_task(Task("Walk", duration_minutes=30, frequency="daily", start_time="08:00"))
    pet.add_task(Task("Feed", duration_minutes=10, frequency="daily", start_time="08:30"))
    owner.add_pet(pet)
    warnings = Scheduler(owner).detect_conflicts()
    assert warnings == []

def test_detect_conflicts_no_timed_tasks(basic_owner, dog):
    """Tasks without start_time are ignored; no crash, no false warnings."""
    basic_owner.add_pet(dog)
    warnings = Scheduler(basic_owner).detect_conflicts()
    assert warnings == []

def test_detect_conflicts_one_timed_task():
    """A single timed task can't conflict with itself."""
    owner = Owner("Sam", available_minutes=60)
    pet = Pet("Buddy", "dog")
    pet.add_task(Task("Walk", duration_minutes=30, frequency="daily", start_time="08:00"))
    owner.add_pet(pet)
    warnings = Scheduler(owner).detect_conflicts()
    assert warnings == []
