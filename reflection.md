# PawPal+ Project Reflection

## 1. System Design

**a. Initial design**

The three core actions a user should be able to perform in PawPal+ are:

1. **Set Up Their Pet Profile** — The user enters basic information about themselves (owner name) and their pet (pet name and species). This is the starting point of the app and provides the context that everything else builds on. Without knowing who the pet is, tasks and schedules have no meaning.

2. **Add and Manage Care Tasks** — The user adds individual care tasks, each with a title (e.g., "Morning walk"), a duration in minutes, and a priority level (low, medium, or high). This builds the list of things that need to happen in a day and gives the scheduler the raw material it needs to make decisions.

3. **Generate and View Today's Schedule** — The user triggers the scheduler to produce an ordered daily plan based on the tasks they entered and any time constraints. The app should display not just what to do and when, but also briefly explain why each task was chosen and placed at that time.

The system is built around five classes, each with a single clear responsibility:

- **Owner** — Represents the pet owner. Holds the owner's name and the total minutes available for pet care in a day. Responsible for registering pets and providing the time budget to the scheduler.

- **Pet** — Represents the pet. Holds the pet's name and species, and owns the list of care tasks. Responsible for adding new tasks and returning the full task list when the scheduler needs it.

- **Task** — Represents a single care activity. Holds the task title, how long it takes (in minutes), its priority (low/medium/high), its category (e.g., walk, feeding, meds), and whether it has been completed. Responsible for tracking completion state and reporting its own priority level.

- **Scheduler** — Contains the planning logic. Holds references to the Owner (for the time budget) and the Pet (for the task list). Responsible for sorting tasks by priority, fitting them within the available time, and producing a DailyPlan.

- **DailyPlan** — Represents the output of the scheduler. Holds an ordered list of (Task, reason) pairs and the total time used. Responsible for formatting the plan for display and returning a summary of how many tasks were scheduled.

**b. Design changes**

Yes, the design changed during the UML review phase before implementation. Two related simplifications were made:

1. **Removed the `Pet.owner` back-reference.** The first draft of the UML had `Pet` holding a reference back to its `Owner`, creating a bidirectional relationship (`Owner → Pet` and `Pet → Owner`). This was removed because the app never needs to navigate from a pet back to its owner — the `Scheduler` already holds the `Owner` directly. The circular reference added coupling without any practical benefit.

2. **Simplified `Scheduler` attributes.** The first draft gave `Scheduler` its own `tasks` list and its own `available_minutes` value, duplicating data that already lived on `Pet` and `Owner`. These were removed so the Scheduler reads tasks via `pet.get_tasks()` and reads the time budget via `owner.get_available_time()`. This made `Owner` and `Pet` the single source of truth for their own data, and kept `Scheduler` focused purely on scheduling logic.

---

## 2. Scheduling Logic and Tradeoffs

**a. Constraints and priorities**

The scheduler considers two constraints: **time budget** (the owner's `available_minutes`) and **task urgency** (derived from frequency). Time budget is the hard constraint — a task that does not fit is skipped with no exceptions. Urgency is the soft ordering constraint — it determines which tasks get first access to the available time.

Frequency was chosen as the proxy for urgency because it directly reflects real-world pet care needs: a daily feeding cannot be skipped the way a monthly grooming can. Explicit owner-assigned priority labels (low/medium/high) were considered in the Phase 1 design but replaced because they require the owner to make a judgment call every time they add a task. Frequency-based urgency is automatic — the owner just sets how often something recurs, and the scheduler handles the rest.

Within the same frequency tier, shorter tasks are scheduled first. This is a secondary tie-breaking rule that maximizes the number of tasks that fit: a 5-minute feeding and a 25-minute walk are both daily, but scheduling the feeding first leaves more remaining time for other tasks regardless of what comes next.

**b. Tradeoffs**

The scheduler uses a **greedy first-fit algorithm**: it sorts all pending tasks by frequency urgency (daily before weekly before monthly) and then by shortest duration, and schedules each task in that order as long as it fits within the remaining time budget. Once a task is skipped because it does not fit, the scheduler moves on — it never backtracks to try a different combination that might pack the day more efficiently.

This means the scheduler can miss a globally better schedule. For example, if a 25-minute task is skipped because only 20 minutes remain, but two 10-minute tasks that come later would have fit, those are also skipped even though together they would have used the time well.

This tradeoff is reasonable for a pet care app because the priority ordering (daily tasks first, shorter tasks first within a priority tier) reflects what actually matters to a pet owner: urgent, quick tasks should always get done before lower-priority long ones. A more optimal bin-packing solution would require exponential search time and could produce schedules that feel counterintuitive — scheduling a monthly grooming appointment before a daily feeding because it fills the time budget more precisely. The greedy approach is fast, predictable, and produces plans that match the owner's real-world priorities even if a few minutes of available time go unused.

---

## 3. AI Collaboration

**a. How you used AI**

AI was used at every phase of the project, but in different roles depending on the task:

- **Design review** — After drafting the initial UML, I used AI to audit the diagram against the final code and produce a precise list of every attribute, method, and relationship that had drifted. This was more reliable than comparing the diagram manually because the AI could cross-reference every class member systematically.

- **Test generation** — I described the edge cases I had identified (zero available time, exact-fit tasks, same start time, adjacent-but-non-overlapping windows) and asked AI to draft test functions for each. This was the most time-saving use: producing 28 well-structured pytest functions with fixtures in one pass, rather than writing each by hand.

- **UI wiring** — I described which `Scheduler` methods existed and asked AI to replace the raw `st.text()` output with `st.success`/`st.warning`/`st.dataframe` calls that used those methods directly. This required reading the existing `app.py` first so the output was a targeted diff, not a rewrite.

- **README writing** — I asked AI to rewrite the README as a product manual rather than assignment instructions, specifying the sections I needed (Features, How to use, Implementation notes). The most useful prompts were ones that named the exact algorithm or method to describe, rather than asking for general documentation.

The most consistently useful prompt pattern was: *"Here is the code. Here is the behavior I want to document/test/display. Write only what is needed to achieve that."* Open-ended prompts like "improve this" produced over-engineered results.

**b. Judgment and verification**

When AI generated the conflict detection test suite, it initially wrote `test_detect_conflicts_adjacent_no_overlap` as an assertion that adjacent tasks *should* be flagged. I recognized this was wrong — the `detect_conflicts()` implementation uses `start_b >= end_a` as the break condition, meaning tasks that touch but don't overlap are explicitly not flagged. The test would have passed for the wrong reason (testing an incorrect expectation that happened to match a bug, not correct behavior).

I verified this by reading the sweep-line loop in `pawpal_system.py` directly, confirming the `>=` operator, and then corrected the test assertion to `assert warnings == []` — documenting the boundary rule as the *intended* design, not a gap to fix.

---

## 4. Testing and Verification

**a. What you tested**

The 47-test suite covers five layers:

1. **Task construction and state** — valid and invalid frequency values, `mark_complete`, `reset`, `is_due_today` for daily vs. non-daily tasks, and `start_minutes` parsing from `HH:MM` strings. These tests matter because `Task` is the data foundation of the entire system — a silent bug here (e.g., `start_minutes` calculated incorrectly) would corrupt both sorting and conflict detection upstream.

2. **Recurrence** — `next_occurrence()` for all three recurring frequencies and `None` for `as-needed`, plus verifying that `start_time` is preserved on the new task instance. Recurrence is the feature most likely to produce subtle off-by-one errors (e.g., returning the same day instead of the next), so the due dates are asserted exactly against `date.today() + timedelta(days=N)`.

3. **Sorting** — `sort_by_time()` returns tasks in chronological order with untimed tasks last, and `prioritize_tasks()` breaks frequency ties by duration. These are correctness tests for the two sort keys the scheduler depends on.

4. **Scheduling boundaries** — exact-fit (duration == available_minutes), zero available minutes, and no-pet owner. These are the boundary conditions where off-by-one errors in the `<=` comparison or empty-list handling would silently produce wrong output.

5. **Conflict detection boundaries** — overlapping windows, same start time, adjacent windows, single task, no timed tasks. The adjacent-window case is the most important: it documents that the `>=` break condition is intentional, so a future maintainer changing it to `>` would immediately see a test failure.

**b. Confidence**

**★★★★☆ (4 / 5)** — High confidence in the backend logic layer. All 47 tests pass and the boundary cases are explicit. The missing star reflects two untested paths:

- The Streamlit UI (`app.py`) has no automated tests. The conflict warning display, dataframe rendering, and metric tiles are verified only by manual inspection.
- Multi-day recurrence chains (e.g., marking a task complete three days in a row and verifying the date sequence) are not tested end-to-end. Each individual `next_occurrence()` call is correct, but a chain of them is not verified.

If given more time, I would test: (1) an invalid `start_time` format like `"8:30"` — the current `int(start_time[:2])` parser will silently misread it; (2) a `duration_minutes=0` task, which the scheduler will always schedule but contributes nothing; and (3) a task whose `duration_minutes` is negative, which would currently cause `time_remaining` to *increase*, scheduling every subsequent task regardless of budget.

---

## 5. Reflection

**a. What went well**

The part I am most satisfied with is the conflict detection implementation. The sweep-line approach in `detect_conflicts()` — pre-computing `start_minutes` at construction time, sorting once, and breaking the inner loop early — is efficient and correct. It handles all the edge cases cleanly (same start time, adjacent windows, no timed tasks, single task) without any special-case branching. The algorithm is also fully covered by five targeted tests that document both what is flagged and what is deliberately not flagged. The implementation, the tests, and the documentation in the README all tell the same consistent story about how it works.

**b. What you would improve**

Two things stand out:

1. **Input validation on `Task`** — `duration_minutes` and `start_time` format have no guards. A negative duration or a non-zero-padded time string (`"8:30"` instead of `"08:30"`) silently produces wrong results. I would add validation in `Task.__init__` and raise `ValueError` with a clear message, the same way invalid `frequency` is handled.

2. **Session state design in `app.py`** — The owner and pet are initialized once into `st.session_state` using the form default values, which means changing the owner name or pet name after the first load has no effect. In a second iteration I would add a **Reset** button that clears session state and re-initializes from the current form values, so the UI accurately reflects what the owner enters.

**c. Key takeaway**

The most important thing I learned is that AI is most useful when given a precise, bounded task — and most likely to produce over-engineered or subtly wrong output when given an open-ended one. "Write tests for the scheduler" produced a reasonable but incomplete suite. "Write a test that verifies `next_occurrence()` on a daily task returns a new Task due exactly one day later, and that the original task is not mutated" produced exactly the right test. The precision of the prompt directly determined the quality of the output. The skill is not in using AI — it is in knowing exactly what you want before you ask.

---

## 6. AI Strategy — VS Code Copilot

**a. Most effective Copilot features**

Three features had the clearest impact on building the scheduler:

- **Inline completions for boilerplate** — Copilot's line-by-line autocomplete was most useful when writing structurally repetitive code: the `FREQUENCY_ORDER` and `FREQUENCY_DAYS` dictionaries, the `__init__` parameter lists, and the list comprehensions in `get_all_pending_tasks()` and `filter_by_status()`. For patterns the codebase had already established, Copilot correctly extrapolated the next line without prompting. This saved time without introducing design decisions.

- **Chat for targeted method drafts** — When I needed a specific algorithm (the sweep-line conflict detector, the `sort_by_time` key function), Copilot Chat was more useful than inline completion because I could describe the invariant I needed ("break as soon as start_b >= end_a") and get a complete draft back. The key was giving it the constraint, not just the goal.

- **Test scaffolding** — Given an existing test as an example, Copilot could generate structurally similar tests for adjacent cases quickly. The fixture reuse pattern (`basic_owner`, `dog`, `cat`) was established once and Copilot correctly applied it to new test functions without being asked to.

**b. One suggestion rejected to keep the design clean**

When drafting `detect_conflicts()`, Copilot suggested storing conflict pairs as tuples `(task_a, task_b)` and letting the caller format the warning string. The idea was that structured data is more reusable than pre-formatted strings.

I rejected this because it would have leaked formatting responsibility into every caller — `app.py`, `explain_plan()`, any future CLI — requiring each one to reconstruct the same `"[pet] task overlaps with [pet] task"` string independently. The `Scheduler` already knows both tasks and both pets at the point of detection; formatting there and returning plain strings keeps the interface simple and consistent with how `DailyPlan.display()` works. Structured data would only be worth the cost if callers needed to filter or sort conflicts programmatically, which this app does not.

**c. How separate chat sessions helped organization**

Each phase of the project — UML design, backend implementation, test writing, UI wiring, documentation — was handled in a focused session rather than one long continuous thread. This had two concrete benefits:

1. **Context stayed relevant.** A session used for test writing only had `pawpal_system.py` and `test_pawpal.py` in context. There was no risk of the model anchoring on earlier UML drafts or half-finished app code when generating assertions. Each session started with a clean, accurate picture of what currently existed.

2. **Decisions were durable.** Because each session ended with committed, working output (passing tests, updated file), the next session could treat that work as a fixed foundation rather than a draft. This prevented the common failure mode of iterating in one long session where early suggestions get revised repeatedly without ever reaching a stable state.

The cost is that context from earlier phases is not automatically available in later ones — I had to explicitly re-share relevant code when asking follow-up questions. That friction was worth it. It forced me to be intentional about what context the AI actually needed, which is a useful discipline on its own.

**d. Being the "lead architect" with powerful AI tools**

The most important shift in mindset is recognizing that AI operates at the level of *implementation*, not *design*. Given a well-specified method signature and a description of its invariants, Copilot can produce a correct implementation quickly. But it cannot decide whether the method should exist on `Scheduler` or `Task`, whether the return type should be a list of strings or a list of tuples, or whether frequency-based urgency is a better model than owner-assigned priority. Those decisions require understanding the system as a whole — the tradeoffs, the use cases, the maintenance cost — which is the architect's job.

In practice, acting as lead architect meant three things:

1. **Deciding before delegating.** I never asked Copilot "how should I model recurrence?" I decided that `Task.next_occurrence()` returns a new instance (not mutating the original) and that `Scheduler.mark_task_complete()` handles both the completion and re-queuing, then asked Copilot to implement that specific contract.

2. **Reading every suggestion before accepting it.** AI-generated code can be locally correct but globally wrong — the adjacent-window test was a clear example. The suggestion looked reasonable in isolation; it was only wrong in the context of the specific operator choice in the implementation. No suggestion went unread.

3. **Owning the gaps.** Copilot never flagged that `start_time` had no format validation, or that negative durations were unguarded. It implemented what was asked. Identifying what was *not* asked — and whether that absence was a bug or an acceptable limitation — was always my responsibility, not the AI's.
