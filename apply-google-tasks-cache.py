from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")


def replace_once(relative_path: str, old: str, new: str) -> None:
    path = root / relative_path
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{relative_path}: expected one source block, found {count}: {old[:120]!r}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")


STORE = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/entities/GoogleTasksEventsStore.kt"
BANNER = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/GoogleTasksConnectionBanner.kt"
CALENDAR = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/CalendarScreen.kt"
SELECTED_DAY_EVENTS = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/SelectedDayEvents.kt"
CALENDAR = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/CalendarScreen.kt"
SELECTED_DAY_EVENTS = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/SelectedDayEvents.kt"

store_source = '''package com.byagowi.persiancalendar.entities

import android.content.Context
import androidx.core.content.edit
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import io.github.persiancalendar.calendar.CivilDate
import org.json.JSONArray
import org.json.JSONObject

private const val GOOGLE_TASKS_CACHE_PREFERENCES = "GoogleTasksCache"
private const val GOOGLE_TASKS_CACHE_EVENTS_KEY = "dated_tasks_v1"
private const val GOOGLE_TASKS_CACHE_SYNC_KEY = "last_sync_v1"

/** Read-only snapshot of dated Google Tasks, persisted only in this app's private storage. */
object GoogleTasksEventsStore {
    var events: List<CalendarEvent.GoogleTaskCalendarEvent> by mutableStateOf(emptyList())
        private set

    var hasCachedSnapshot by mutableStateOf(false)
        private set

    var lastSyncedAt by mutableStateOf<Long?>(null)
        private set

    var isUsingCachedSnapshot by mutableStateOf(false)
        private set

    /** Restore the last successful response before attempting a network refresh. */
    fun restore(context: Context) {
        val preferences = context.applicationContext.getSharedPreferences(
            GOOGLE_TASKS_CACHE_PREFERENCES,
            Context.MODE_PRIVATE,
        )
        val raw = preferences.getString(GOOGLE_TASKS_CACHE_EVENTS_KEY, null)
        if (raw == null) {
            events = emptyList()
            hasCachedSnapshot = false
            lastSyncedAt = null
            isUsingCachedSnapshot = false
            return
        }

        val restored = runCatching {
            val array = JSONArray(raw)
            buildList {
                for (index in 0 until array.length()) {
                    val item = array.optJSONObject(index) ?: continue
                    val title = item.optString("title").takeIf { it.isNotBlank() && it != "null" }
                        ?: continue
                    val taskId = item.optString("taskId").takeIf { it.isNotBlank() && it != "null" }
                        ?: continue
                    val taskListTitle = item.optString("taskListTitle")
                        .takeIf { it.isNotBlank() && it != "null" } ?: "Google Tasks"
                    val date = runCatching {
                        CivilDate(item.getInt("year"), item.getInt("month"), item.getInt("day"))
                    }.getOrNull() ?: continue
                    add(
                        CalendarEvent.GoogleTaskCalendarEvent(
                            title = title,
                            date = date,
                            taskId = taskId,
                            taskListTitle = taskListTitle,
                            isCompleted = item.optBoolean("isCompleted", false),
                        ),
                    )
                }
            }
        }.getOrElse {
            events = emptyList()
            hasCachedSnapshot = false
            lastSyncedAt = null
            isUsingCachedSnapshot = false
            return
        }

        events = restored
        hasCachedSnapshot = true
        lastSyncedAt = preferences.getLong(GOOGLE_TASKS_CACHE_SYNC_KEY, 0L).takeIf { it > 0L }
        isUsingCachedSnapshot = true
    }

    /** Replace the snapshot only after a complete successful API response. */
    fun replace(context: Context, newEvents: List<CalendarEvent.GoogleTaskCalendarEvent>) {
        val now = System.currentTimeMillis()
        val array = JSONArray()
        newEvents.forEach { event ->
            array.put(
                JSONObject()
                    .put("title", event.title)
                    .put("taskId", event.taskId)
                    .put("taskListTitle", event.taskListTitle)
                    .put("year", event.date.year)
                    .put("month", event.date.month)
                    .put("day", event.date.dayOfMonth)
                    .put("isCompleted", event.isCompleted),
            )
        }

        // No access token or account credential is written to disk.
        context.applicationContext.getSharedPreferences(
            GOOGLE_TASKS_CACHE_PREFERENCES,
            Context.MODE_PRIVATE,
        ).edit()
            .putString(GOOGLE_TASKS_CACHE_EVENTS_KEY, array.toString())
            .putLong(GOOGLE_TASKS_CACHE_SYNC_KEY, now)
            .apply()

        events = newEvents
        hasCachedSnapshot = true
        lastSyncedAt = now
        isUsingCachedSnapshot = false
    }

    /** Explicit disconnect revokes the grant and removes the local task snapshot. */
    fun clear(context: Context) {
        context.applicationContext.getSharedPreferences(
            GOOGLE_TASKS_CACHE_PREFERENCES,
            Context.MODE_PRIVATE,
        ).edit().clear().apply()
        events = emptyList()
        hasCachedSnapshot = false
        lastSyncedAt = null
        isUsingCachedSnapshot = false
    }

    fun getEvents(date: CivilDate): List<CalendarEvent.GoogleTaskCalendarEvent> =
        events.filter { it.date == date }
}
'''

store_path = root / STORE
store_path.write_text(store_source, encoding="utf-8")

banner_path = root / BANNER
banner = banner_path.read_text(encoding="utf-8")


def banner_replace(old: str, new: str, label: str) -> None:
    global banner
    count = banner.count(old)
    if count != 1:
        raise SystemExit(f"{BANNER}: expected one {label} block, found {count}")
    banner = banner.replace(old, new, 1)


banner_replace(
    "import android.app.PendingIntent\n",
    "import android.app.PendingIntent\nimport android.text.format.DateFormat\n",
    "DateFormat import",
)
banner_replace(
    "import kotlinx.coroutines.launch\n",
    "import kotlinx.coroutines.launch\nimport java.util.Date\n",
    "Date import",
)
banner_replace(
    "private enum class GoogleTasksConnectionStatus { Checking, NeedsAuthorization, Loading, Connected, Error }",
    "private enum class GoogleTasksConnectionStatus { Checking, NeedsAuthorization, Loading, Connected, Offline, Error }",
    "connection status enum",
)

banner_replace(
    """    fun loadTasks(accessToken: String) {
        GoogleTasksConnectionState.pendingIntent = null
        GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.Loading
        GoogleTasksConnectionState.errorMessage = null
        coroutineScope.launch {
            try {
                GoogleTasksEventsStore.replace(GoogleTasksApi.readDatedTasks(accessToken))
                GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.Connected
            } catch (exception: Exception) {
                GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.Error
                GoogleTasksConnectionState.errorMessage = when {
                    exception.message?.contains("HTTP 401") == true || exception.message?.contains("HTTP 403") == true ->
                        "دسترسی گوگل تأیید نشد؛ اتصال را دوباره انجام دهید."
                    exception.message?.contains("HTTP 404") == true ->
                        "سرویس Google Tasks در پروژه Google Cloud فعال نیست."
                    else -> "دریافت وظایف انجام نشد؛ اتصال اینترنت و تنظیمات Google Tasks را بررسی کنید."
                }
            }
        }
    }
""",
    """    fun reportFailure(message: String) {
        GoogleTasksConnectionState.status = if (GoogleTasksEventsStore.hasCachedSnapshot) {
            GoogleTasksConnectionStatus.Offline
        } else {
            GoogleTasksConnectionStatus.Error
        }
        GoogleTasksConnectionState.errorMessage = message
    }

    fun loadTasks(accessToken: String) {
        GoogleTasksConnectionState.pendingIntent = null
        GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.Loading
        GoogleTasksConnectionState.errorMessage = null
        coroutineScope.launch {
            try {
                val freshEvents = GoogleTasksApi.readDatedTasks(accessToken)
                GoogleTasksEventsStore.replace(context, freshEvents)
                GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.Connected
                GoogleTasksConnectionState.errorMessage = null
            } catch (exception: Exception) {
                val message = when {
                    exception.message?.contains("HTTP 401") == true || exception.message?.contains("HTTP 403") == true ->
                        "دسترسی گوگل تأیید نشد؛ برای دریافت اطلاعات جدید دوباره اتصال را بررسی کنید."
                    exception.message?.contains("HTTP 404") == true ->
                        "سرویس Google Tasks در پروژه Google Cloud فعال نیست."
                    else -> "دریافت اطلاعات جدید ممکن نشد؛ آخرین اطلاعات ذخیره‌شده حفظ شده است. اتصال اینترنت را بررسی کنید."
                }
                reportFailure(message)
            }
        }
    }
""",
    "loadTasks network/cache behaviour",
)

banner_replace(
    """        if (result.hasResolution()) {
            GoogleTasksConnectionState.pendingIntent = result.pendingIntent
            GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.NeedsAuthorization
            return
        }
""",
    """        if (result.hasResolution()) {
            GoogleTasksConnectionState.pendingIntent = result.pendingIntent
            if (GoogleTasksEventsStore.hasCachedSnapshot) {
                reportFailure("برای دریافت تغییرات جدید باید اتصال گوگل و اینترنت برقرار باشد؛ نسخه ذخیره‌شده همچنان قابل مشاهده است.")
            } else {
                GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.NeedsAuthorization
            }
            return
        }
""",
    "authorization resolution with cache",
)

banner_replace(
    """        if (accessToken.isNullOrBlank()) {
            GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.Error
            GoogleTasksConnectionState.errorMessage = "گوگل مجوز خواندن وظایف را صادر نکرد."
        } else loadTasks(accessToken)
""",
    """        if (accessToken.isNullOrBlank()) {
            reportFailure("گوگل مجوز خواندن وظایف را صادر نکرد؛ اطلاعات ذخیره‌شده پاک نشده است.")
        } else loadTasks(accessToken)
""",
    "missing access token",
)

banner_replace(
    """            .addOnFailureListener {
                busy = false
                GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.Error
                GoogleTasksConnectionState.errorMessage = "اتصال مجوز گوگل در دسترس نیست؛ Google Play services را بررسی کنید."
            }
""",
    """            .addOnFailureListener {
                busy = false
                reportFailure("اتصال مجوز گوگل انجام نشد؛ Google Play services و اینترنت را بررسی کنید. اطلاعات ذخیره‌شده حفظ شده است.")
            }
""",
    "authorization failure",
)

banner_replace(
    """            }.onSuccess { handleAuthorizationResult(it) }.onFailure {
                GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.Error
                GoogleTasksConnectionState.errorMessage = "تأیید دسترسی Google Tasks کامل نشد."
            }
""",
    """            }.onSuccess { handleAuthorizationResult(it) }.onFailure {
                reportFailure("تأیید دسترسی Google Tasks کامل نشد؛ اطلاعات قبلی حفظ شده است.")
            }
""",
    "authorization intent failure",
)

banner_replace(
    """        } else {
            GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.NeedsAuthorization
        }
    }

    LaunchedEffect(authorizationClient) {
""",
    """        } else {
            if (GoogleTasksEventsStore.hasCachedSnapshot) {
                reportFailure("اتصال گوگل برقرار نشد؛ آخرین وظایف ذخیره‌شده همچنان نمایش داده می‌شوند.")
            } else {
                GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.NeedsAuthorization
            }
        }
    }

    LaunchedEffect(authorizationClient) {
""",
    "preserve offline state when consent is dismissed",
)

banner_replace(
    """    LaunchedEffect(authorizationClient) {
        // A previously approved grant returns an access token without displaying another prompt.
        // A first-time user receives a PendingIntent and must tap the button below to consent.
        requestAuthorization()
    }
""",
    """    LaunchedEffect(authorizationClient) {
        // Restore the last successful snapshot immediately; the network refresh can fail offline.
        GoogleTasksEventsStore.restore(context)
        if (GoogleTasksEventsStore.hasCachedSnapshot) {
            GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.Offline
        }
        // A previously approved grant returns an access token without displaying another prompt.
        // A first-time user receives a PendingIntent and must tap the button below to consent.
        requestAuthorization()
    }
""",
    "restore cached snapshot before refresh",
)

banner_replace(
    """                GoogleTasksConnectionStatus.Error -> {
                    Text(GoogleTasksConnectionState.errorMessage.orEmpty())
                    Button(onClick = { requestAuthorization() }, enabled = !busy) { Text("تلاش مجدد") }
                }
""",
    """                GoogleTasksConnectionStatus.Offline -> {
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(GoogleTasksConnectionState.errorMessage.orEmpty())
                        Text("آخرین وظایف دریافت‌شده از حافظه گوشی نمایش داده می‌شوند؛ برای دریافت تغییرات جدید اینترنت لازم است.")
                        GoogleTasksEventsStore.lastSyncedAt?.let { syncedAt ->
                            Text(
                                "آخرین همگام‌سازی: ${DateFormat.getTimeFormat(context).format(Date(syncedAt))}",
                                style = MaterialTheme.typography.bodySmall,
                            )
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Button(
                                onClick = {
                                    val pendingIntent = GoogleTasksConnectionState.pendingIntent
                                    if (pendingIntent != null) {
                                        authorizationLauncher.launch(
                                            IntentSenderRequest.Builder(pendingIntent.intentSender).build(),
                                        )
                                    } else requestAuthorization()
                                },
                                enabled = !busy,
                            ) { Text("تلاش برای بروزرسانی") }
                            TextButton(
                                onClick = {
                                    val request = RevokeAccessRequest.builder()
                                        .setScopes(listOf(Scope(GOOGLE_TASKS_READ_SCOPE)))
                                        .build()
                                    authorizationClient.revokeAccess(request).addOnCompleteListener {
                                        GoogleTasksEventsStore.clear(context)
                                        GoogleTasksConnectionState.pendingIntent = null
                                        GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.NeedsAuthorization
                                        GoogleTasksConnectionState.errorMessage = null
                                    }
                                },
                            ) { Text("قطع اتصال") }
                        }
                    }
                }

                GoogleTasksConnectionStatus.Error -> {
                    Text(GoogleTasksConnectionState.errorMessage.orEmpty())
                    Button(onClick = { requestAuthorization() }, enabled = !busy) { Text("تلاش مجدد") }
                }
""",
    "offline cached state UI",
)

banner_replace(
    "GoogleTasksEventsStore.replace(emptyList())",
    "GoogleTasksEventsStore.clear(context)",
    "clear cache on disconnect",
)


# Replace the expanded connection card with a compact status/action control.
banner_replace(
    "import androidx.compose.material3.CircularProgressIndicator\n",
    "import androidx.compose.material3.CircularProgressIndicator\n"
    "import androidx.compose.material3.DropdownMenu\n"
    "import androidx.compose.material3.DropdownMenuItem\n"
    "import androidx.compose.material3.IconButton\n",
    "compact sync control imports",
)
banner_replace(
    "import androidx.compose.foundation.layout.fillMaxWidth\n",
    "import androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.size\n",
    "sync spinner size import",
)
banner_replace(
    "import androidx.compose.ui.unit.dp\n",
    "import androidx.compose.ui.unit.dp\n"
    "import androidx.compose.ui.semantics.contentDescription\n"
    "import androidx.compose.ui.semantics.semantics\n",
    "sync indicator semantics imports",
)

old_banner_ui = """    val status = GoogleTasksConnectionState.status
    Card(modifier.fillMaxWidth()) {
        Column(
            Modifier.padding(horizontal = 12.dp, vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            when (status) {
                GoogleTasksConnectionStatus.Checking -> Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    CircularProgressIndicator()
                    Text("در حال بررسی اتصال وظایف گوگل…")
                }

                GoogleTasksConnectionStatus.Loading -> Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    CircularProgressIndicator()
                    Text("در حال دریافت وظایف Google Tasks…")
                }

                GoogleTasksConnectionStatus.NeedsAuthorization -> {
                    Text("برای نمایش وظایف گوگل در تقویم، حساب Google را متصل کن.")
                    Button(
                        onClick = {
                            val pendingIntent = GoogleTasksConnectionState.pendingIntent
                            if (pendingIntent != null) {
                                authorizationLauncher.launch(
                                    IntentSenderRequest.Builder(pendingIntent.intentSender).build(),
                                )
                            } else requestAuthorization()
                        },
                        enabled = !busy,
                    ) { Text("اتصال Google Tasks") }
                }

                GoogleTasksConnectionStatus.Connected -> Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(4.dp),
                ) {
                    Text(
                        "__EVENTS_SIZE_INTERPOLATION__",
                        modifier = Modifier.weight(1f),
                        style = MaterialTheme.typography.bodySmall,
                    )
                    TextButton(onClick = { requestAuthorization() }, enabled = !busy) { Text("بروزرسانی") }
                    TextButton(
                        onClick = {
                            val request = RevokeAccessRequest.builder()
                                .setScopes(listOf(Scope(GOOGLE_TASKS_READ_SCOPE)))
                                .build()
                            authorizationClient.revokeAccess(request)
                                .addOnCompleteListener {
                                    GoogleTasksEventsStore.clear(context)
                                    GoogleTasksConnectionState.pendingIntent = null
                                    GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.NeedsAuthorization
                                }
                        },
                    ) { Text("قطع اتصال") }
                }

                GoogleTasksConnectionStatus.Offline -> {
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(GoogleTasksConnectionState.errorMessage.orEmpty())
                        Text("آخرین وظایف دریافت‌شده از حافظه گوشی نمایش داده می‌شوند؛ برای دریافت تغییرات جدید اینترنت لازم است.")
                        GoogleTasksEventsStore.lastSyncedAt?.let { syncedAt ->
                            Text(
                                "__SYNC_TIME_INTERPOLATION__",
                                style = MaterialTheme.typography.bodySmall,
                            )
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Button(
                                onClick = {
                                    val pendingIntent = GoogleTasksConnectionState.pendingIntent
                                    if (pendingIntent != null) {
                                        authorizationLauncher.launch(
                                            IntentSenderRequest.Builder(pendingIntent.intentSender).build(),
                                        )
                                    } else requestAuthorization()
                                },
                                enabled = !busy,
                            ) { Text("تلاش برای بروزرسانی") }
                            TextButton(
                                onClick = {
                                    val request = RevokeAccessRequest.builder()
                                        .setScopes(listOf(Scope(GOOGLE_TASKS_READ_SCOPE)))
                                        .build()
                                    authorizationClient.revokeAccess(request).addOnCompleteListener {
                                        GoogleTasksEventsStore.clear(context)
                                        GoogleTasksConnectionState.pendingIntent = null
                                        GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.NeedsAuthorization
                                        GoogleTasksConnectionState.errorMessage = null
                                    }
                                },
                            ) { Text("قطع اتصال") }
                        }
                    }
                }

                GoogleTasksConnectionStatus.Error -> {
                    Text(GoogleTasksConnectionState.errorMessage.orEmpty())
                    Button(onClick = { requestAuthorization() }, enabled = !busy) { Text("تلاش مجدد") }
                }
            }
        }
    }
"""
old_banner_ui=old_banner_ui.replace(
    "__EVENTS_SIZE_INTERPOLATION__",
    "وظایف گوگل متصل است ($" + "{GoogleTasksEventsStore.events.size})",
)
old_banner_ui=old_banner_ui.replace(
    "__SYNC_TIME_INTERPOLATION__",
    "آخرین همگام‌سازی: $" + "{DateFormat.getTimeFormat(context).format(Date(syncedAt))}",
)
new_banner_ui = """    val status = GoogleTasksConnectionState.status
    val statusDescription = when (status) {
        GoogleTasksConnectionStatus.Checking -> "در حال بررسی اتصال Google Tasks"
        GoogleTasksConnectionStatus.NeedsAuthorization -> "اتصال Google Tasks لازم است"
        GoogleTasksConnectionStatus.Loading -> "در حال همگام‌سازی Google Tasks"
        GoogleTasksConnectionStatus.Connected -> "همگام‌سازی موفق؛ Google Tasks متصل است"
        GoogleTasksConnectionStatus.Offline -> "آفلاین؛ اطلاعات ذخیره‌شده در دسترس است"
        GoogleTasksConnectionStatus.Error -> "خطا در اتصال Google Tasks"
    }
    var menuExpanded by remember { mutableStateOf(false) }
    val canDisconnect = GoogleTasksEventsStore.hasCachedSnapshot ||
        status == GoogleTasksConnectionStatus.Connected

    IconButton(
        onClick = { menuExpanded = true },
        modifier = modifier.semantics { contentDescription = statusDescription },
        enabled = status != GoogleTasksConnectionStatus.Loading &&
            status != GoogleTasksConnectionStatus.Checking,
    ) {
        when (status) {
            GoogleTasksConnectionStatus.Checking,
            GoogleTasksConnectionStatus.Loading -> CircularProgressIndicator(
                modifier = Modifier.size(18.dp),
                strokeWidth = 2.dp,
            )
            GoogleTasksConnectionStatus.Connected -> Text(
                "✓",
                color = MaterialTheme.colorScheme.primary,
                style = MaterialTheme.typography.titleLarge,
            )
            GoogleTasksConnectionStatus.Offline,
            GoogleTasksConnectionStatus.Error -> Text(
                "!",
                color = MaterialTheme.colorScheme.error,
                style = MaterialTheme.typography.titleLarge,
            )
            GoogleTasksConnectionStatus.NeedsAuthorization -> Text(
                "↻",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.titleLarge,
            )
        }
    }

    DropdownMenu(
        expanded = menuExpanded,
        onDismissRequest = { menuExpanded = false },
    ) {
        val statusText = when (status) {
            GoogleTasksConnectionStatus.Checking -> "در حال بررسی اتصال…"
            GoogleTasksConnectionStatus.NeedsAuthorization -> "اتصال Google Tasks لازم است"
            GoogleTasksConnectionStatus.Loading -> "در حال همگام‌سازی…"
            GoogleTasksConnectionStatus.Connected -> "وظایف گوگل همگام‌سازی شد"
            GoogleTasksConnectionStatus.Offline -> GoogleTasksConnectionState.errorMessage
                ?: "آفلاین؛ دادهٔ ذخیره‌شده نمایش داده می‌شود"
            GoogleTasksConnectionStatus.Error -> GoogleTasksConnectionState.errorMessage
                ?: "خطا در اتصال Google Tasks"
        }
        DropdownMenuItem(
            text = { Text(statusText) },
            onClick = { menuExpanded = false },
            enabled = false,
        )
        GoogleTasksEventsStore.lastSyncedAt?.let { syncedAt ->
            val syncTime = DateFormat.getTimeFormat(context).format(Date(syncedAt))
            DropdownMenuItem(
                text = { Text("آخرین همگام‌سازی: $syncTime") },
                onClick = { menuExpanded = false },
                enabled = false,
            )
        }
        DropdownMenuItem(
            text = {
                Text(
                    if (status == GoogleTasksConnectionStatus.NeedsAuthorization) {
                        "اتصال Google Tasks"
                    } else "به‌روزرسانی"
                )
            },
            onClick = {
                menuExpanded = false
                val pendingIntent = GoogleTasksConnectionState.pendingIntent
                if (pendingIntent != null) {
                    authorizationLauncher.launch(
                        IntentSenderRequest.Builder(pendingIntent.intentSender).build(),
                    )
                } else requestAuthorization()
            },
            enabled = !busy && status != GoogleTasksConnectionStatus.Loading &&
                status != GoogleTasksConnectionStatus.Checking,
        )
        DropdownMenuItem(
            text = { Text("قطع اتصال") },
            onClick = {
                menuExpanded = false
                val request = RevokeAccessRequest.builder()
                    .setScopes(listOf(Scope(GOOGLE_TASKS_READ_SCOPE)))
                    .build()
                authorizationClient.revokeAccess(request).addOnCompleteListener {
                    GoogleTasksEventsStore.clear(context)
                    GoogleTasksConnectionState.pendingIntent = null
                    GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.NeedsAuthorization
                    GoogleTasksConnectionState.errorMessage = null
                }
            },
            enabled = canDisconnect && !busy,
        )
    }
"""
banner_replace(old_banner_ui, new_banner_ui, "compact Google Tasks toolbar indicator")

# Keep the selected-day panel uncluttered and put sync beside the search icon.
replace_once(
    SELECTED_DAY_EVENTS,
    '        GoogleTasksConnectionBanner(Modifier.padding(horizontal = 24.dp, vertical = 8.dp))\n',
    '',
)
replace_once(
    CALENDAR,
    '            AnimatedVisibility(!isYearView) {\n'
    '                Menu(\n',
    '            AnimatedVisibility(!isYearView) {\n'
    '                GoogleTasksConnectionBanner()\n'
    '            }\n'
    '            AnimatedVisibility(!isYearView) {\n'
    '                Menu(\n',
)

banner_replace(
    "import androidx.compose.material3.CircularProgressIndicator\n",
    "import androidx.compose.material3.CircularProgressIndicator\n"
    "import androidx.compose.material3.DropdownMenu\n"
    "import androidx.compose.material3.DropdownMenuItem\n"
    "import androidx.compose.material3.IconButton\n",
    "compact sync control imports",
)
banner_replace(
    "import androidx.compose.foundation.layout.fillMaxWidth\n",
    "import androidx.compose.foundation.layout.fillMaxWidth\nimport androidx.compose.foundation.layout.size\n",
    "sync spinner size import",
)
banner_replace(
    "import androidx.compose.ui.unit.dp\n",
    "import androidx.compose.ui.unit.dp\n"
    "import androidx.compose.ui.semantics.contentDescription\n"
    "import androidx.compose.ui.semantics.semantics\n",
    "sync indicator semantics imports",
)

old_banner_ui = """    val status = GoogleTasksConnectionState.status
    Card(modifier.fillMaxWidth()) {
        Column(
            Modifier.padding(horizontal = 12.dp, vertical = 8.dp),
            verticalArrangement = Arrangement.spacedBy(4.dp),
        ) {
            when (status) {
                GoogleTasksConnectionStatus.Checking -> Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    CircularProgressIndicator()
                    Text("در حال بررسی اتصال وظایف گوگل…")
                }

                GoogleTasksConnectionStatus.Loading -> Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(8.dp),
                ) {
                    CircularProgressIndicator()
                    Text("در حال دریافت وظایف Google Tasks…")
                }

                GoogleTasksConnectionStatus.NeedsAuthorization -> {
                    Text("برای نمایش وظایف گوگل در تقویم، حساب Google را متصل کن.")
                    Button(
                        onClick = {
                            val pendingIntent = GoogleTasksConnectionState.pendingIntent
                            if (pendingIntent != null) {
                                authorizationLauncher.launch(
                                    IntentSenderRequest.Builder(pendingIntent.intentSender).build(),
                                )
                            } else requestAuthorization()
                        },
                        enabled = !busy,
                    ) { Text("اتصال Google Tasks") }
                }

                GoogleTasksConnectionStatus.Connected -> Row(
                    verticalAlignment = Alignment.CenterVertically,
                    horizontalArrangement = Arrangement.spacedBy(4.dp),
                ) {
                    Text(
                        "__EVENT_COUNT__",
                        modifier = Modifier.weight(1f),
                        style = MaterialTheme.typography.bodySmall,
                    )
                    TextButton(onClick = { requestAuthorization() }, enabled = !busy) { Text("بروزرسانی") }
                    TextButton(
                        onClick = {
                            val request = RevokeAccessRequest.builder()
                                .setScopes(listOf(Scope(GOOGLE_TASKS_READ_SCOPE)))
                                .build()
                            authorizationClient.revokeAccess(request)
                                .addOnCompleteListener {
                                    GoogleTasksEventsStore.clear(context)
                                    GoogleTasksConnectionState.pendingIntent = null
                                    GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.NeedsAuthorization
                                }
                        },
                    ) { Text("قطع اتصال") }
                }

                GoogleTasksConnectionStatus.Offline -> {
                    Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                        Text(GoogleTasksConnectionState.errorMessage.orEmpty())
                        Text("آخرین وظایف دریافت‌شده از حافظه گوشی نمایش داده می‌شوند؛ برای دریافت تغییرات جدید اینترنت لازم است.")
                        GoogleTasksEventsStore.lastSyncedAt?.let { syncedAt ->
                            Text(
                                "__SYNC_TIME__",
                                style = MaterialTheme.typography.bodySmall,
                            )
                        }
                        Row(horizontalArrangement = Arrangement.spacedBy(4.dp)) {
                            Button(
                                onClick = {
                                    val pendingIntent = GoogleTasksConnectionState.pendingIntent
                                    if (pendingIntent != null) {
                                        authorizationLauncher.launch(
                                            IntentSenderRequest.Builder(pendingIntent.intentSender).build(),
                                        )
                                    } else requestAuthorization()
                                },
                                enabled = !busy,
                            ) { Text("تلاش برای بروزرسانی") }
                            TextButton(
                                onClick = {
                                    val request = RevokeAccessRequest.builder()
                                        .setScopes(listOf(Scope(GOOGLE_TASKS_READ_SCOPE)))
                                        .build()
                                    authorizationClient.revokeAccess(request).addOnCompleteListener {
                                        GoogleTasksEventsStore.clear(context)
                                        GoogleTasksConnectionState.pendingIntent = null
                                        GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.NeedsAuthorization
                                        GoogleTasksConnectionState.errorMessage = null
                                    }
                                },
                            ) { Text("قطع اتصال") }
                        }
                    }
                }

                GoogleTasksConnectionStatus.Error -> {
                    Text(GoogleTasksConnectionState.errorMessage.orEmpty())
                    Button(onClick = { requestAuthorization() }, enabled = !busy) { Text("تلاش مجدد") }
                }
            }
        }
    }
"""
old_banner_ui = old_banner_ui.replace("__EVENT_COUNT__", "وظایف گوگل متصل است ($" + "{GoogleTasksEventsStore.events.size})")
old_banner_ui = old_banner_ui.replace("__SYNC_TIME__", "آخرین همگام‌سازی: $" + "{DateFormat.getTimeFormat(context).format(Date(syncedAt))}")
new_banner_ui = """    val status = GoogleTasksConnectionState.status
    val statusDescription = when (status) {
        GoogleTasksConnectionStatus.Checking -> "در حال بررسی اتصال Google Tasks"
        GoogleTasksConnectionStatus.NeedsAuthorization -> "اتصال Google Tasks لازم است"
        GoogleTasksConnectionStatus.Loading -> "در حال همگام‌سازی Google Tasks"
        GoogleTasksConnectionStatus.Connected -> "همگام‌سازی موفق؛ Google Tasks متصل است"
        GoogleTasksConnectionStatus.Offline -> "آفلاین؛ اطلاعات ذخیره‌شده در دسترس است"
        GoogleTasksConnectionStatus.Error -> "خطا در اتصال Google Tasks"
    }
    var menuExpanded by remember { mutableStateOf(false) }
    val canDisconnect = GoogleTasksEventsStore.hasCachedSnapshot ||
        status == GoogleTasksConnectionStatus.Connected

    IconButton(
        onClick = { menuExpanded = true },
        modifier = modifier.semantics { contentDescription = statusDescription },
        enabled = status != GoogleTasksConnectionStatus.Loading &&
            status != GoogleTasksConnectionStatus.Checking,
    ) {
        when (status) {
            GoogleTasksConnectionStatus.Checking,
            GoogleTasksConnectionStatus.Loading -> CircularProgressIndicator(
                modifier = Modifier.size(18.dp),
                strokeWidth = 2.dp,
            )
            GoogleTasksConnectionStatus.Connected -> Text(
                "✓",
                color = MaterialTheme.colorScheme.primary,
                style = MaterialTheme.typography.titleLarge,
            )
            GoogleTasksConnectionStatus.Offline,
            GoogleTasksConnectionStatus.Error -> Text(
                "!",
                color = MaterialTheme.colorScheme.error,
                style = MaterialTheme.typography.titleLarge,
            )
            GoogleTasksConnectionStatus.NeedsAuthorization -> Text(
                "↻",
                color = MaterialTheme.colorScheme.onSurfaceVariant,
                style = MaterialTheme.typography.titleLarge,
            )
        }
    }

    DropdownMenu(
        expanded = menuExpanded,
        onDismissRequest = { menuExpanded = false },
    ) {
        val statusText = when (status) {
            GoogleTasksConnectionStatus.Checking -> "در حال بررسی اتصال…"
            GoogleTasksConnectionStatus.NeedsAuthorization -> "اتصال Google Tasks لازم است"
            GoogleTasksConnectionStatus.Loading -> "در حال همگام‌سازی…"
            GoogleTasksConnectionStatus.Connected -> "وظایف گوگل همگام‌سازی شد"
            GoogleTasksConnectionStatus.Offline -> GoogleTasksConnectionState.errorMessage
                ?: "آفلاین؛ دادهٔ ذخیره‌شده نمایش داده می‌شود"
            GoogleTasksConnectionStatus.Error -> GoogleTasksConnectionState.errorMessage
                ?: "خطا در اتصال Google Tasks"
        }
        DropdownMenuItem(
            text = { Text(statusText) },
            onClick = { menuExpanded = false },
            enabled = false,
        )
        GoogleTasksEventsStore.lastSyncedAt?.let { syncedAt ->
            val syncTime = DateFormat.getTimeFormat(context).format(Date(syncedAt))
            DropdownMenuItem(
                text = { Text("آخرین همگام‌سازی: $syncTime") },
                onClick = { menuExpanded = false },
                enabled = false,
            )
        }
        DropdownMenuItem(
            text = {
                Text(
                    if (status == GoogleTasksConnectionStatus.NeedsAuthorization) {
                        "اتصال Google Tasks"
                    } else "به‌روزرسانی"
                )
            },
            onClick = {
                menuExpanded = false
                val pendingIntent = GoogleTasksConnectionState.pendingIntent
                if (pendingIntent != null) {
                    authorizationLauncher.launch(
                        IntentSenderRequest.Builder(pendingIntent.intentSender).build(),
                    )
                } else requestAuthorization()
            },
            enabled = !busy && status != GoogleTasksConnectionStatus.Loading &&
                status != GoogleTasksConnectionStatus.Checking,
        )
        DropdownMenuItem(
            text = { Text("قطع اتصال") },
            onClick = {
                menuExpanded = false
                val request = RevokeAccessRequest.builder()
                    .setScopes(listOf(Scope(GOOGLE_TASKS_READ_SCOPE)))
                    .build()
                authorizationClient.revokeAccess(request).addOnCompleteListener {
                    GoogleTasksEventsStore.clear(context)
                    GoogleTasksConnectionState.pendingIntent = null
                    GoogleTasksConnectionState.status = GoogleTasksConnectionStatus.NeedsAuthorization
                    GoogleTasksConnectionState.errorMessage = null
                }
            },
            enabled = canDisconnect && !busy,
        )
    }
"""
banner_replace(old_banner_ui, new_banner_ui, "compact Google Tasks toolbar indicator")
replace_once(
    SELECTED_DAY_EVENTS,
    '        GoogleTasksConnectionBanner(Modifier.padding(horizontal = 24.dp, vertical = 8.dp))\n',
    '',
)
replace_once(
    CALENDAR,
    '            AnimatedVisibility(!isYearView) {\n'
    '                Menu(\n',
    '            AnimatedVisibility(!isYearView) {\n'
    '                GoogleTasksConnectionBanner()\n'
    '            }\n'
    '            AnimatedVisibility(!isYearView) {\n'
    '                Menu(\n',
)
banner_path.write_text(banner, encoding="utf-8")
print("Added private local persistence for dated Google Tasks.")
print("The last successful snapshot is restored before network refresh and kept after failures.")
print("Cache is cleared only when the user explicitly disconnects; OAuth tokens are never cached.")
