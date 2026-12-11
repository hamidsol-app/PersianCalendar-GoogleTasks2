from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{path}: expected one {label} block, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")


store = root / "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/entities/GoogleTasksEventsStore.kt"
source = store.read_text(encoding="utf-8")

anchor = """    /** Restore the last successful response before attempting a network refresh. */
"""
helper = """    /**
     * The calendar is a date/title view, not a task-list view. Google can expose
     * visually identical copies from separate task lists with different IDs.
     * Keep one visible row for the same normalized title and due date. The same title on another date remains visible.
     */
    private fun deduplicateForCalendar(
        source: List<CalendarEvent.GoogleTaskCalendarEvent>,
    ): List<CalendarEvent.GoogleTaskCalendarEvent> = source.distinctBy { event ->
        event.title.trim().replace(Regex("\\\\s+"), " ").lowercase() to event.date
    }

"""
replace_once(store, anchor, helper + anchor, "calendar deduplication helper")

replace_once(
    store,
    "events = restored.distinctBy { it.taskListTitle to it.taskId }",
    "events = deduplicateForCalendar(restored)",
    "restored task deduplication",
)
replace_once(
    store,
    "val uniqueEvents = newEvents.distinctBy { it.taskListTitle to it.taskId }",
    "val uniqueEvents = deduplicateForCalendar(newEvents)",
    "fresh task deduplication",
)

week = root / "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/WeekScreen.kt"
old_week_block = """        // Google Tasks have a due date but no native time-of-day. Add them to
        // the date's header/all-day collection, never to the timed event grid.
        val events = (0..<days).map { index ->
            val day = startingDay + index
            readEventsWithEquinox(day, deviceEvents) +
                GoogleTasksEventsStore.getEvents(day.toCivilDate())
        }
"""
new_week_block = """        // readEventsWithEquinox already includes date-bearing Google Tasks
        // through EventsRepository; do not append the same task snapshot again.
        val events = (0..<days).map { index ->
            readEventsWithEquinox(startingDay + index, deviceEvents)
        }
"""
replace_once(week, old_week_block, new_week_block, "duplicate WeekScreen task injection")

source = week.read_text(encoding="utf-8")
source = source.replace(
    "import com.byagowi.persiancalendar.entities.GoogleTasksEventsStore\n",
    "",
)
week.write_text(source, encoding="utf-8")

print("Applied calendar-level deduplication for identical normalized title/date rows; identical titles on different dates remain visible.")
print("Removed the second Google Tasks append from WeekScreen; EventsRepository already supplies them.")
