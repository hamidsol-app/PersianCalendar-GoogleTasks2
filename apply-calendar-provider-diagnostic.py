from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")
banner_path = root / "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/GoogleTasksConnectionBanner.kt"
diagnostic_path = root / "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/GoogleTasksCalendarProviderDiagnostic.kt"

def replace_once(source: str, old: str, new: str, label: str) -> str:
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"GoogleTasksConnectionBanner.kt: expected one {label} block, found {count}")
    return source.replace(old, new, 1)

source = banner_path.read_text(encoding="utf-8")
source = replace_once(
    source,
    "    var menuExpanded by remember { mutableStateOf(false) }\n",
    "    var menuExpanded by remember { mutableStateOf(false) }\n"
    "    var calendarProviderDiagnosticOpen by remember { mutableStateOf(false) }\n",
    "menu state",
)
source = replace_once(
    source,
    '''        DropdownMenuItem(
            text = { Text("قطع اتصال") },
''',
    '''        DropdownMenuItem(
            text = { Text("آزمایش تسک‌ها در تقویم اندروید") },
            onClick = {
                menuExpanded = false
                calendarProviderDiagnosticOpen = true
            },
        )
        DropdownMenuItem(
            text = { Text("قطع اتصال") },
''',
    "diagnostic menu item",
)
source = replace_once(
    source,
    '''            enabled = canDisconnect && !busy,
        )
    }
}
''',
    '''            enabled = canDisconnect && !busy,
        )
    }
    if (calendarProviderDiagnosticOpen) {
        GoogleTasksCalendarProviderDiagnostic(
            onDismiss = { calendarProviderDiagnosticOpen = false },
        )
    }
}
''',
    "diagnostic dialog call",
)
banner_path.write_text(source, encoding="utf-8")

diagnostic_source = r'''package com.byagowi.persiancalendar.ui.calendar

import android.Manifest
import android.content.ContentUris
import android.content.Context
import android.content.pm.PackageManager
import android.provider.CalendarContract
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.height
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.unit.dp
import androidx.core.content.ContextCompat
import com.byagowi.persiancalendar.entities.CalendarEvent
import com.byagowi.persiancalendar.entities.GoogleTasksEventsStore
import io.github.persiancalendar.calendar.CivilDate
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.launch
import kotlinx.coroutines.withContext
import java.util.Calendar
import java.util.Locale

private data class CalendarProviderTaskRow(
    val title: String,
    val beginMillis: Long,
    val calendarId: Long,
    val eventId: Long,
    val dayKey: String,
)

private data class CalendarProviderTaskMatch(
    val taskId: String,
    val taskListTitle: String,
    val title: String,
    val taskDate: String,
    val providerDate: String,
    val calendarId: Long,
    val isCompleted: Boolean,
    val dayOffset: Int,
)

private fun taskDayCalendar(date: CivilDate, offset: Int): Calendar =
    Calendar.getInstance().apply {
        clear()
        set(date.year, date.month - 1, date.dayOfMonth, 0, 0, 0)
        set(Calendar.MILLISECOND, 0)
        add(Calendar.DAY_OF_MONTH, offset)
    }

private fun calendarDayKey(calendar: Calendar): String = String.format(
    Locale.ROOT,
    "%04d-%02d-%02d",
    calendar.get(Calendar.YEAR),
    calendar.get(Calendar.MONTH) + 1,
    calendar.get(Calendar.DAY_OF_MONTH),
)

private fun normalizedTaskTitle(value: String): String =
    value.trim().replace(Regex("\\s+"), " ").lowercase(Locale.ROOT)

private fun inspectCalendarProvider(
    context: Context,
    tasks: List<CalendarEvent.GoogleTaskCalendarEvent>,
): String {
    if (tasks.isEmpty()) {
        return "هیچ تسک تاریخ‌داری در حافظه برنامه پیدا نشد.\nابتدا Google Tasks را از دکمه همگام‌سازی دریافت کنید و دوباره بررسی را اجرا کنید."
    }

    if (
        ContextCompat.checkSelfPermission(context, Manifest.permission.READ_CALENDAR) !=
        PackageManager.PERMISSION_GRANTED
    ) {
        return "مجوز خواندن تقویم اندروید (READ_CALENDAR) در حال حاضر در دسترس نیست.\nاین آزمایش خودش مجوز تازه‌ای درخواست نمی‌کند؛ ابتدا دسترسی تقویم برنامه را از تنظیمات اندروید فعال کنید."
    }

    return try {
        val uniqueTasks = tasks.distinctBy { it.taskListTitle to it.taskId }
        val providerRows = linkedMapOf<String, CalendarProviderTaskRow>()

        // Query only the due-date windows of the tasks already cached by Roozban.
        // A one-day margin accounts for all-day UTC/local-time conversion by sync adapters.
        uniqueTasks.groupBy { calendarDayKey(taskDayCalendar(it.date, 0)) }
            .values.forEach { tasksOnDay ->
                val dueDate = tasksOnDay.first().date
                val rangeStart = taskDayCalendar(dueDate, -1).timeInMillis
                val rangeEnd = taskDayCalendar(dueDate, 2).timeInMillis
                val uriBuilder = CalendarContract.Instances.CONTENT_URI.buildUpon()
                ContentUris.appendId(uriBuilder, rangeStart)
                ContentUris.appendId(uriBuilder, rangeEnd)

                context.contentResolver.query(
                    uriBuilder.build(),
                    arrayOf(
                        CalendarContract.Instances.TITLE,
                        CalendarContract.Instances.BEGIN,
                        CalendarContract.Instances.CALENDAR_ID,
                        CalendarContract.Instances.EVENT_ID,
                        CalendarContract.Instances.VISIBLE,
                    ),
                    null,
                    null,
                    CalendarContract.Instances.BEGIN + " ASC",
                )?.use { cursor ->
                    while (cursor.moveToNext()) {
                        if (cursor.getString(4) != "1") continue
                        val title = cursor.getString(0)?.trim().orEmpty()
                        if (title.isBlank()) continue
                        val begin = cursor.getLong(1)
                        val calendarId = cursor.getLong(2)
                        val eventId = cursor.getLong(3)
                        val providerCalendar = Calendar.getInstance().apply {
                            timeInMillis = begin
                        }
                        val row = CalendarProviderTaskRow(
                            title = title,
                            beginMillis = begin,
                            calendarId = calendarId,
                            eventId = eventId,
                            dayKey = calendarDayKey(providerCalendar),
                        )
                        val identity = listOf(calendarId, eventId, begin, title).joinToString("|")
                        providerRows[identity] = row
                    }
                }
            }

        val matches = linkedMapOf<String, CalendarProviderTaskMatch>()
        uniqueTasks.forEach { task ->
            val permittedDates = (-1..1).associate { offset ->
                calendarDayKey(taskDayCalendar(task.date, offset)) to offset
            }
            providerRows.values.forEach rowLoop@ { row ->
                if (normalizedTaskTitle(row.title) != normalizedTaskTitle(task.title)) return@rowLoop
                val offset = permittedDates[row.dayKey] ?: return@rowLoop
                val identity = listOf(
                    task.taskListTitle, task.taskId, row.calendarId, row.eventId, row.beginMillis,
                ).joinToString("|")
                matches[identity] = CalendarProviderTaskMatch(
                    taskId = task.taskId,
                    taskListTitle = task.taskListTitle,
                    title = task.title,
                    taskDate = calendarDayKey(taskDayCalendar(task.date, 0)),
                    providerDate = row.dayKey,
                    calendarId = row.calendarId,
                    isCompleted = task.isCompleted,
                    dayOffset = offset,
                )
            }
        }

        val matchedTaskCount = matches.values.map { it.taskListTitle to it.taskId }.distinct().size
        buildString {
            appendLine("تسک‌های تاریخ‌دار بررسی‌شده: ${uniqueTasks.size}")
            appendLine("ردیف‌های رویداد قابل‌خواندن از Android Calendar Provider: ${providerRows.size}")
            appendLine("تسک‌های دارای تطابق عنوان و تاریخ: $matchedTaskCount")
            if (matches.isEmpty()) {
                appendLine()
                append("هیچ رویدادی با عنوان یکسان و تاریخ سررسید یا یک روز اطراف آن پیدا نشد.")
                appendLine()
                append("این نتیجه با جدا بودن منبع Google Tasks از رویدادهای Calendar Provider سازگار است؛ نمایش تسک در برنامه Google Calendar به‌تنهایی به معنی ثبت آن در تقویم اندروید نیست.")
            } else {
                appendLine()
                appendLine("موارد پیدا‌شده:")
                matches.values
                    .distinctBy { it.taskListTitle to it.taskId }
                    .take(12)
                    .forEach { match ->
                        val status = if (match.isCompleted) "تکمیل‌شده" else "باز"
                        val dateNote = when (match.dayOffset) {
                            0 -> "تاریخ یکسان"
                            else -> "اختلاف ${kotlin.math.abs(match.dayOffset)} روز"
                        }
                        appendLine("• ${match.title} — $status؛ ${match.taskDate} / ${match.providerDate}؛ $dateNote؛ تقویم ${match.calendarId}")
                    }
                append("وجود این تطابق‌ها نشان می‌دهد حداقل بخشی از تسک‌ها به‌صورت ردیف رویداد در تقویم اندروید نیز قابل‌خواندن‌اند؛ تعداد تطابق‌ها را با کل تسک‌ها مقایسه کنید.")
            }
        }
    } catch (error: SecurityException) {
        "اندروید اجازه خواندن داده‌های تقویم را نداد (SecurityException).\nجزئیات: ${error.message ?: "بدون توضیح"}"
    } catch (error: Exception) {
        "خواندن Calendar Provider با خطا روبه‌رو شد.\n${error.javaClass.simpleName}: ${error.message ?: "بدون توضیح"}"
    }
}

@Composable
internal fun GoogleTasksCalendarProviderDiagnostic(onDismiss: () -> Unit) {
    val context = LocalContext.current
    val scope = rememberCoroutineScope()
    var running by remember { mutableStateOf(false) }
    var report by remember {
        mutableStateOf("این بررسی فقط داده‌های محلی را می‌خواند؛ هیچ تسکی ایجاد، ویرایش یا حذف نمی‌شود.")
    }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("آزمایش تسک‌ها در تقویم اندروید") },
        text = {
            Column {
                Text(report)
                if (running) {
                    Spacer(Modifier.height(12.dp))
                    CircularProgressIndicator()
                }
            }
        },
        confirmButton = {
            TextButton(
                enabled = !running,
                onClick = {
                    running = true
                    report = "در حال خواندن ردیف‌های تقویم گوشی…"
                    val taskSnapshot = GoogleTasksEventsStore.events
                        .distinctBy { it.taskListTitle to it.taskId }
                    scope.launch {
                        report = withContext(Dispatchers.IO) {
                            inspectCalendarProvider(context, taskSnapshot)
                        }
                        running = false
                    }
                },
            ) {
                Text(if (running) "در حال بررسی…" else "شروع بررسی")
            }
        },
        dismissButton = {
            TextButton(onClick = onDismiss, enabled = !running) { Text("بستن") }
        },
    )
}
'''
diagnostic_path.write_text(diagnostic_source, encoding="utf-8")

print("Added a read-only, on-device Calendar Provider diagnostic.")
print("It uses the existing READ_CALENDAR grant and the locally cached dated Google Tasks snapshot.")
