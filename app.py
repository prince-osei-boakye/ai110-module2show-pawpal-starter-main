import streamlit as st
from pawpal_system import Owner, Pet, Task, Scheduler

st.set_page_config(page_title="PawPal+", page_icon="🐾", layout="centered")
st.title("🐾 PawPal+")

# ── Owner & Pet Setup ─────────────────────────────────────────────────────────
st.subheader("Owner & Pet Setup")
owner_name        = st.text_input("Owner name", value="Jordan")
available_minutes = st.number_input("Available minutes today", min_value=1, max_value=480, value=60)
pet_name          = st.text_input("Pet name", value="Mochi")
species           = st.selectbox("Species", ["dog", "cat", "other"])

if "owner" not in st.session_state:
    st.session_state.owner = Owner(owner_name, available_minutes=available_minutes)

if "pet" not in st.session_state:
    st.session_state.pet = Pet(pet_name, species)
    st.session_state.owner.add_pet(st.session_state.pet)

# ── Add a Task ────────────────────────────────────────────────────────────────
st.markdown("### Add a Task")

col1, col2, col3, col4 = st.columns([3, 2, 2, 2])
with col1:
    task_title     = st.text_input("Task title", value="Morning walk")
with col2:
    duration       = st.number_input("Duration (min)", min_value=1, max_value=240, value=20)
with col3:
    frequency      = st.selectbox("Frequency", ["daily", "weekly", "monthly", "as-needed"])
with col4:
    start_time_raw = st.text_input("Start time", placeholder="HH:MM (optional)")

if st.button("Add task"):
    raw = start_time_raw.strip() or None
    try:
        new_task = Task(task_title, int(duration), frequency, start_time=raw)
        st.session_state.pet.add_task(new_task)
        st.rerun()
    except ValueError as e:
        st.error(f"Could not add task: {e}")

# ── Task List ─────────────────────────────────────────────────────────────────
st.divider()

scheduler = Scheduler(st.session_state.owner)
pending   = st.session_state.pet.get_pending_tasks()

if pending:
    # ── Conflict warnings — shown FIRST so the owner fixes times before scheduling
    conflicts = scheduler.detect_conflicts()
    if conflicts:
        with st.container(border=True):
            st.markdown("**Fix these conflicts before generating your schedule**")
            st.caption(
                "Two or more tasks are scheduled at overlapping times. "
                "Edit the start time of one task so it begins after the other finishes."
            )
            for w in conflicts:
                # Strip the raw "WARNING: " prefix — replace with a plain label
                readable = w.replace("WARNING: ", "")
                st.warning(f"Overlap — {readable}")

    # ── Sorted task table via Scheduler.sort_by_time()
    st.markdown(f"**Tasks for {st.session_state.pet.name}** — sorted by start time")

    def _end_time_label(task):
        """Return HH:MM end time string, or '—' if no start time."""
        if task.start_minutes is None:
            return "—"
        total = task.start_minutes + task.duration_minutes
        return f"{total // 60:02d}:{total % 60:02d}"

    rows = [
        {
            "Task":        task.description,
            "Start":       task.start_time if task.start_time else "—",
            "End":         _end_time_label(task),
            "Duration":    f"{task.duration_minutes} min",
            "Frequency":   task.frequency,
        }
        for _, task in scheduler.sort_by_time()
    ]
    st.dataframe(rows, use_container_width=True, hide_index=True)

else:
    st.info("No tasks yet. Add one above.")

# ── Build Schedule ────────────────────────────────────────────────────────────
st.divider()
st.subheader("Build Schedule")

if st.button("Generate schedule"):
    plan    = scheduler.generate_schedule()
    summary = plan.get_summary()

    # Summary metrics
    m1, m2, m3 = st.columns(3)
    m1.metric("Tasks scheduled", summary["tasks_scheduled"])
    m2.metric("Tasks skipped",   summary["tasks_skipped"])
    m3.metric("Total time",      f"{summary['total_duration']} min")

    st.divider()

    if plan.scheduled_items:
        st.markdown("**Scheduled:**")
        for i, (pet, task, reason) in enumerate(plan.scheduled_items, 1):
            time_label = f" at {task.start_time}" if task.start_time else ""
            st.success(
                f"**{i}. [{pet.name}] {task.description}**{time_label} "
                f"— {task.duration_minutes} min, {task.frequency}  \n"
                f"_{reason}_"
            )
    else:
        st.info("No tasks could be scheduled with the available time.")

    if plan.skipped_items:
        st.markdown("**Skipped (did not fit):**")
        for pet, task, reason in plan.skipped_items:
            st.error(
                f"[{pet.name}] **{task.description}** — {task.duration_minutes} min  \n"
                f"_{reason}_"
            )
