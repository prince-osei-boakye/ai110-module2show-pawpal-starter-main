from datetime import date, timedelta

VALID_FREQUENCIES = {"daily", "weekly", "monthly", "as-needed"}
FREQUENCY_ORDER = {"daily": 0, "weekly": 1, "monthly": 2, "as-needed": 3}
FREQUENCY_DAYS  = {"daily": 1, "weekly": 7, "monthly": 30}


class Task:
    """Represents a single pet care activity."""

    def __init__(self, description, duration_minutes, frequency="daily", start_time=None, due_date=None):
        """Initialize a task with description, duration, care frequency, optional HH:MM start time, and due date."""
        frequency = frequency.lower()
        if frequency not in VALID_FREQUENCIES:
            raise ValueError(f"frequency must be one of {VALID_FREQUENCIES}, got '{frequency}'")
        self.description = description
        self.duration_minutes = duration_minutes
        self.frequency = frequency
        self.completed = False
        self.start_time = start_time  # optional "HH:MM" string, e.g. "08:30"
        self.start_minutes = (
            int(start_time[:2]) * 60 + int(start_time[3:])
            if start_time is not None else None
        )
        self.due_date = due_date if due_date is not None else date.today()

    def mark_complete(self):
        """Mark this task as completed."""
        self.completed = True

    def next_occurrence(self):
        """Return a new Task instance due on the next date based on this task's frequency, or None for as-needed."""
        days = FREQUENCY_DAYS.get(self.frequency)
        if days is None:
            return None
        return Task(
            self.description,
            self.duration_minutes,
            self.frequency,
            self.start_time,
            due_date=self.due_date + timedelta(days=days),
        )

    def reset(self):
        """Reset this task to incomplete status."""
        self.completed = False

    def is_due_today(self):
        """Return True if this task is daily and not yet completed."""
        return self.frequency == "daily" and not self.completed


class Pet:
    """Stores pet details and a list of care tasks."""

    def __init__(self, name, species):
        """Initialize a pet with a name, species, and empty task list."""
        self.name = name
        self.species = species
        self.tasks = []

    def add_task(self, task):
        """Add a care task to this pet's task list."""
        self.tasks.append(task)

    def get_tasks(self):
        """Return all tasks assigned to this pet."""
        return self.tasks

    def get_pending_tasks(self):
        """Return all incomplete tasks for this pet."""
        return [t for t in self.tasks if not t.completed]


class Owner:
    """Manages multiple pets and provides access to all their tasks."""

    def __init__(self, name, available_minutes):
        """Initialize an owner with a name, available time, and empty pet list."""
        self.name = name
        self.available_minutes = available_minutes
        self.pets = []

    def add_pet(self, pet):
        """Add a pet to this owner's list of pets."""
        self.pets.append(pet)

    def get_available_time(self):
        """Return the number of minutes the owner has available for pet care."""
        return self.available_minutes

    def get_all_tasks(self):
        """Return all tasks across every pet, tagged with the pet they belong to."""
        all_tasks = []
        for pet in self.pets:
            for task in pet.get_tasks():
                all_tasks.append((pet, task))
        return all_tasks

    def get_all_pending_tasks(self):
        """Return only incomplete tasks across every pet."""
        return [(pet, task) for pet, task in self.get_all_tasks() if not task.completed]


class DailyPlan:
    """Holds the output of a scheduling run."""

    def __init__(self):
        """Initialize an empty daily plan with no scheduled or skipped items."""
        self.scheduled_items = []   # list of (pet, task, reason) tuples
        self.skipped_items = []     # list of (pet, task, reason) tuples
        self.total_duration = 0

    def add_item(self, pet, task, reason):
        """Add a task to the scheduled list and increment total duration."""
        self.scheduled_items.append((pet, task, reason))
        self.total_duration += task.duration_minutes

    def skip_item(self, pet, task, reason):
        """Record a task that could not be scheduled and the reason why."""
        self.skipped_items.append((pet, task, reason))

    def display(self):
        """Format and return a human-readable string of scheduled and skipped tasks."""
        lines = []

        if self.scheduled_items:
            lines.append("Scheduled tasks:")
            for i, (pet, task, reason) in enumerate(self.scheduled_items, 1):
                lines.append(
                    f"  {i}. [{pet.name}] {task.description} "
                    f"({task.duration_minutes} min, {task.frequency}) — {reason}"
                )
            lines.append(f"  Total time: {self.total_duration} min")
        else:
            lines.append("No tasks scheduled.")

        if self.skipped_items:
            lines.append("\nSkipped tasks (did not fit):")
            for pet, task, reason in self.skipped_items:
                lines.append(
                    f"  - [{pet.name}] {task.description} "
                    f"({task.duration_minutes} min) — {reason}"
                )

        return "\n".join(lines)

    def get_summary(self):
        """Return a dict with counts of scheduled, skipped, and total duration."""
        return {
            "tasks_scheduled": len(self.scheduled_items),
            "tasks_skipped": len(self.skipped_items),
            "total_duration": self.total_duration,
        }


class Scheduler:
    """The brain — retrieves, organizes, and schedules tasks across all of an owner's pets."""

    def __init__(self, owner):
        """Initialize the scheduler with the owner whose pets will be scheduled."""
        self.owner = owner

    def prioritize_tasks(self):
        """Sort all pending tasks by frequency urgency, then duration (shortest first)."""
        pending = self.owner.get_all_pending_tasks()
        return sorted(
            pending,
            key=lambda pt: (FREQUENCY_ORDER.get(pt[1].frequency, 99), pt[1].duration_minutes),
        )

    def sort_by_time(self):
        """Return all pending tasks sorted by their HH:MM start_time, tasks without a time listed last."""
        pending = self.owner.get_all_pending_tasks()
        return sorted(
            pending,
            key=lambda pt: pt[1].start_time if pt[1].start_time is not None else "99:99",
        )

    def generate_schedule(self):
        """Fit as many tasks as possible into the owner's available time."""
        plan = DailyPlan()
        time_remaining = self.owner.get_available_time()

        for pet, task in self.prioritize_tasks():
            if task.duration_minutes <= time_remaining:
                reason = f"frequency={task.frequency}, {time_remaining} min available"
                plan.add_item(pet, task, reason)
                time_remaining -= task.duration_minutes
            else:
                reason = f"needs {task.duration_minutes} min, only {time_remaining} min left"
                plan.skip_item(pet, task, reason)

        return plan

    def explain_plan(self, plan=None):
        """Generate and return a human-readable explanation of the daily schedule."""
        if plan is None:
            plan = self.generate_schedule()
        return plan.display()

    def get_tasks_by_pet(self):
        """Return a dict mapping each pet's name to its pending tasks."""
        result = {}
        for pet, task in self.owner.get_all_pending_tasks():
            result.setdefault(pet.name, []).append(task)
        return result

    def mark_task_complete(self, pet, task):
        """Mark a task done and auto-schedule the next occurrence for recurring frequencies."""
        task.mark_complete()
        next_task = task.next_occurrence()
        if next_task is not None:
            pet.add_task(next_task)
        return next_task

    def filter_by_pet(self, pet_name):
        """Return all tasks (pet, task) whose pet name matches pet_name (case-insensitive)."""
        return [
            (pet, task)
            for pet, task in self.owner.get_all_tasks()
            if pet.name.lower() == pet_name.lower()
        ]

    def filter_by_status(self, completed):
        """Return all tasks (pet, task) matching the given completion status."""
        return [
            (pet, task)
            for pet, task in self.owner.get_all_tasks()
            if task.completed == completed
        ]

    def detect_conflicts(self):
        """Return a list of warning strings for any tasks whose time windows overlap; empty list means no conflicts."""
        timed = sorted(
            [
                (pet, task, task.start_minutes, task.start_minutes + task.duration_minutes)
                for pet, task in self.owner.get_all_pending_tasks()
                if task.start_minutes is not None
            ],
            key=lambda x: x[2],
        )

        warnings = []
        for i, (pet_a, task_a, _, end_a) in enumerate(timed):
            for pet_b, task_b, start_b, _ in timed[i + 1:]:
                if start_b >= end_a:
                    break  # timed is sorted — no later task can overlap task_a
                warnings.append(
                    f"WARNING: [{pet_a.name}] '{task_a.description}' ({task_a.start_time}, "
                    f"{task_a.duration_minutes} min) overlaps with "
                    f"[{pet_b.name}] '{task_b.description}' ({task_b.start_time}, "
                    f"{task_b.duration_minutes} min)"
                )
        return warnings
