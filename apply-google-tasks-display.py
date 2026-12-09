from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")
path = root / "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/WeekScreen.kt"
source = path.read_text(encoding="utf-8")

old_import = "import com.byagowi.persiancalendar.entities.DeviceCalendarEventsStore\n"
new_import = old_import + "import com.byagowi.persiancalendar.entities.GoogleTasksEventsStore\n"
if source.count(old_import) != 1:
    raise SystemExit("WeekScreen.kt: expected one DeviceCalendarEventsStore import")
source = source.replace(old_import, new_import, 1)

old_events = """        val events = (0..<days).map { index ->
            readEventsWithEquinox(startingDay + index, deviceEvents)
        }
"""
new_events = """        // Google Tasks have a due date but no native time-of-day. Add them to
        // the date's header/all-day collection, never to the timed event grid.
        val events = (0..<days).map { index ->
            val day = startingDay + index
            readEventsWithEquinox(day, deviceEvents) +
                GoogleTasksEventsStore.getEvents(day.toCivilDate())
        }
"""
if source.count(old_events) != 1:
    raise SystemExit("WeekScreen.kt: expected one DaysView event collection block")
source = source.replace(old_events, new_events, 1)
path.write_text(source, encoding="utf-8")
print("Google Tasks due-date items are now included in the day/week event header.")
print("They remain date-only and are not fabricated as timed Calendar events.")
