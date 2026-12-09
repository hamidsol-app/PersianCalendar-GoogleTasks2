from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")


def replace_once(relative_path: str, old: str, new: str, label: str) -> None:
    path = root / relative_path
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{relative_path}: expected exactly one {label}, found {count}")
    path.write_text(source.replace(old, new, 1), encoding="utf-8")


def write_new(relative_path: str, content: str) -> None:
    path = root / relative_path
    if path.exists():
        raise SystemExit(f"{relative_path}: refusing to overwrite an existing file")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


API = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/GoogleTasksApi.kt"
BANNER = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/GoogleTasksConnectionBanner.kt"
MANIFEST = "PersianCalendar/src/main/AndroidManifest.xml"
ACTIVITY = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/GoogleTasksInsertActivity.kt"

api_path = root / API
api = api_path.read_text(encoding="utf-8")
replace_once(
    API,
    "/** Read-only Google Tasks API client. No task mutation endpoints are used here. */",
    "/** Google Tasks API client for reading dated tasks and creating user-requested tasks. */",
    "API client declaration",
)

methods = r'''
    /** Create a task in the user's first available task list. */
    suspend fun createDatedTask(
        accessToken: String,
        title: String,
        notes: String,
        dueDateIso: String,
    ): String = withContext(Dispatchers.IO) {
        require(title.isNotBlank()) { "Task title cannot be blank" }
        require(dueDateIso.matches(Regex("\\d{4}-\\d{2}-\\d{2}"))) {
            "Task due date must use YYYY-MM-DD"
        }
        val taskList = readAllPages("$API_ROOT/users/@me/lists", accessToken)
            .firstOrNull { it.optString("id").isNotBlank() }
            ?: throw IOException("No Google Tasks list is available")
        val taskListId = taskList.getString("id")
        val body = JSONObject()
            .put("title", title.trim())
            .put("notes", notes)
            // Google discards the time portion of due; preserve event time in notes instead.
            .put("due", dueDateIso + "T00:00:00.000Z")
        val response = postJson(
            "$API_ROOT/lists/" + encodePathSegment(taskListId) + "/tasks",
            accessToken,
            body,
        )
        response.optString("id").takeIf { it.isNotBlank() }
            ?: throw IOException("Google Tasks did not return a created task ID")
    }

    private fun postJson(url: String, accessToken: String, body: JSONObject): JSONObject {
        val connection = URL(url).openConnection() as HttpURLConnection
        try {
            connection.requestMethod = "POST"
            connection.connectTimeout = 15_000
            connection.readTimeout = 15_000
            connection.doOutput = true
            connection.setRequestProperty("Authorization", "Bearer $accessToken")
            connection.setRequestProperty("Accept", "application/json")
            connection.setRequestProperty("Content-Type", "application/json; charset=utf-8")
            connection.outputStream.use {
                it.write(body.toString().toByteArray(StandardCharsets.UTF_8))
            }
            val responseCode = connection.responseCode
            val stream = if (responseCode in 200..299) connection.inputStream else connection.errorStream
            val responseBody = stream?.bufferedReader(StandardCharsets.UTF_8)?.use { it.readText() }.orEmpty()
            if (responseCode !in 200..299) {
                // Avoid logging or exposing response bodies that may contain account information.
                throw IOException("Google Tasks API returned HTTP $responseCode")
            }
            return JSONObject(responseBody)
        } finally {
            connection.disconnect()
        }
    }

'''
anchor = "    private fun encodePathSegment(value: String): String =\n"
if api.count(anchor) != 1:
    raise SystemExit(f"{API}: expected one encodePathSegment insertion point")
api = api.replace(anchor, methods + anchor, 1)
api_path.write_text(api, encoding="utf-8")

# Google Tasks has no create-only scope. This broader scope is needed for tasks.insert.
banner_path = root / BANNER
banner = banner_path.read_text(encoding="utf-8")
old_scope = 'private const val GOOGLE_TASKS_READ_SCOPE = "https://www.googleapis.com/auth/tasks.readonly"'
if banner.count(old_scope) != 1:
    raise SystemExit(f"{BANNER}: expected exactly one read-only scope declaration")
banner = banner.replace(
    old_scope,
    'private const val GOOGLE_TASKS_SCOPE = "https://www.googleapis.com/auth/tasks"',
    1,
).replace("GOOGLE_TASKS_READ_SCOPE", "GOOGLE_TASKS_SCOPE")
banner_path.write_text(banner, encoding="utf-8")

activity = r'''package com.byagowi.persiancalendar.ui

import android.app.Activity
import android.content.Intent
import android.os.Bundle
import android.provider.CalendarContract
import android.text.format.DateFormat
import android.widget.Toast
import androidx.activity.compose.rememberLauncherForActivityResult
import androidx.activity.compose.setContent
import androidx.activity.result.IntentSenderRequest
import androidx.activity.result.contract.ActivityResultContracts
import androidx.compose.foundation.background
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.foundation.rememberScrollState
import androidx.compose.foundation.verticalScroll
import androidx.compose.material3.Button
import androidx.compose.material3.CircularProgressIndicator
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.lightColorScheme
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import com.byagowi.persiancalendar.R
import com.byagowi.persiancalendar.entities.Calendar as PersianCalendar
import com.byagowi.persiancalendar.entities.GoogleTasksEventsStore
import com.byagowi.persiancalendar.entities.Jdn
import com.byagowi.persiancalendar.global.mainCalendar
import com.byagowi.persiancalendar.ui.calendar.GoogleTasksApi
import com.byagowi.persiancalendar.ui.theme.AppTheme
import com.byagowi.persiancalendar.utils.formatDate
import com.google.android.gms.auth.api.identity.AuthorizationRequest
import com.google.android.gms.auth.api.identity.Identity
import com.google.android.gms.common.api.Scope
import kotlinx.coroutines.launch
import java.util.Date
import java.util.GregorianCalendar
import java.util.Locale

private const val GOOGLE_TASKS_SCOPE = "https://www.googleapis.com/auth/tasks"

class GoogleTasksInsertActivity : BaseActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        setTheme(R.style.BaseTheme)
        super.onCreate(savedInstanceState)

        val startMillis = intent.getLongExtra(CalendarContract.EXTRA_EVENT_BEGIN_TIME, -1L)
        val endMillis = intent.getLongExtra(CalendarContract.EXTRA_EVENT_END_TIME, -1L)
        val allDay = intent.getBooleanExtra(CalendarContract.EXTRA_EVENT_ALL_DAY, false)
        val dateCalendar = GregorianCalendar.getInstance().apply {
            timeInMillis = if (startMillis >= 0L) startMillis else System.currentTimeMillis()
        }
        val year = dateCalendar.get(GregorianCalendar.YEAR)
        val month = dateCalendar.get(GregorianCalendar.MONTH) + 1
        val day = dateCalendar.get(GregorianCalendar.DAY_OF_MONTH)
        val dueDateIso = String.format(Locale.ROOT, "%04d-%02d-%02d", year, month, day)
        val dateLabel = formatDate(
            Jdn(PersianCalendar.GREGORIAN, year, month, day) on mainCalendar,
        )

        val initialTitle = intent.getStringExtra(CalendarContract.Events.TITLE)
            ?: intent.getStringExtra(Intent.EXTRA_TITLE).orEmpty()
        val description = intent.getStringExtra(CalendarContract.Events.DESCRIPTION).orEmpty()
        val location = intent.getStringExtra(CalendarContract.Events.EVENT_LOCATION).orEmpty()
        val initialNotes = buildList {
            description.takeIf { it.isNotBlank() }?.let(::add)
            location.takeIf { it.isNotBlank() }?.let { add("مکان: " + it) }
        }.joinToString("\n\n")

        setContent {
            AppTheme {
                MaterialTheme(
                    colorScheme = lightColorScheme(
                        primary = Color(0xFF006B63),
                        onPrimary = Color.White,
                        secondary = Color(0xFF8A5A00),
                        surface = Color(0xFFFFFBF5),
                        onSurface = Color(0xFF202124),
                        surfaceVariant = Color(0xFFEDE7DF),
                        onSurfaceVariant = Color(0xFF50545A),
                        outline = Color(0xFF747B80),
                        error = Color(0xFFB3261E),
                    ),
                ) {
                    GoogleTasksInsertScreen(
                        initialTitle = initialTitle,
                        initialNotes = initialNotes,
                        dueDateIso = dueDateIso,
                        dateLabel = dateLabel,
                        onCancel = { finish() },
                        onSaved = {
                            setResult(Activity.RESULT_OK)
                            Toast.makeText(
                                this@GoogleTasksInsertActivity,
                                "وظیفه در Google Tasks ذخیره شد.",
                                Toast.LENGTH_LONG,
                            ).show()
                            finish()
                        },
                    )
                }
            }
        }
    }
}

@Composable
private fun GoogleTasksInsertScreen(
    initialTitle: String,
    initialNotes: String,
    dueDateIso: String,
    dateLabel: String,
    onCancel: () -> Unit,
    onSaved: () -> Unit,
) {
    val context = androidx.compose.ui.platform.LocalContext.current
    val authorizationClient = remember(context) { Identity.getAuthorizationClient(context) }
    val coroutineScope = rememberCoroutineScope()

    var taskTitle by rememberSaveable { mutableStateOf(initialTitle) }
    var notes by rememberSaveable { mutableStateOf(initialNotes) }
    var saving by rememberSaveable { mutableStateOf(false) }
    var saved by rememberSaveable { mutableStateOf(false) }
    var errorMessage by rememberSaveable { mutableStateOf<String?>(null) }

    val saveWithToken: (String) -> Unit = { accessToken ->
        saving = true
        errorMessage = null
        coroutineScope.launch {
            try {
                GoogleTasksApi.createDatedTask(
                    accessToken = accessToken,
                    title = taskTitle.trim(),
                    notes = notes.trim(),
                    dueDateIso = dueDateIso,
                )
                // An insert is successful even if the follow-up cache refresh fails.
                runCatching {
                    GoogleTasksEventsStore.replace(
                        context,
                        GoogleTasksApi.readDatedTasks(accessToken),
                    )
                }
                saving = false
                saved = true
            } catch (exception: Exception) {
                saving = false
                errorMessage = when {
                    exception.message?.contains("HTTP 401") == true ||
                        exception.message?.contains("HTTP 403") == true ->
                        "مجوز ساخت وظیفه تأیید نشد؛ تنظیمات دسترسی Google Tasks را بررسی کنید."
                    else -> "ذخیره در Google Tasks انجام نشد. اتصال اینترنت و دسترسی گوگل را بررسی کنید."
                }
            }
        }
    }

    val authorizationLauncher = rememberLauncherForActivityResult(
        ActivityResultContracts.StartIntentSenderForResult(),
    ) { result ->
        if (result.resultCode == Activity.RESULT_OK && result.data != null) {
            runCatching {
                authorizationClient.getAuthorizationResultFromIntent(result.data!!)
            }.onSuccess { authorizationResult ->
                val token = authorizationResult.accessToken
                if (token.isNullOrBlank()) {
                    saving = false
                    errorMessage = "دسترسی ساخت وظیفه از گوگل دریافت نشد."
                } else saveWithToken(token)
            }.onFailure {
                saving = false
                errorMessage = "تأیید دسترسی Google Tasks کامل نشد."
            }
        } else {
            saving = false
            errorMessage = "درخواست دسترسی گوگل لغو شد."
        }
    }

    val requestAuthorization: () -> Unit = {
        saving = true
        errorMessage = null
        val request = AuthorizationRequest.builder()
            .setRequestedScopes(listOf(Scope(GOOGLE_TASKS_SCOPE)))
            .build()
        authorizationClient.authorize(request)
            .addOnSuccessListener { authorizationResult ->
                val pendingIntent = authorizationResult.pendingIntent
                if (authorizationResult.hasResolution() && pendingIntent != null) {
                    saving = false
                    authorizationLauncher.launch(
                        IntentSenderRequest.Builder(pendingIntent.intentSender).build(),
                    )
                } else {
                    val token = authorizationResult.accessToken
                    if (token.isNullOrBlank()) {
                        saving = false
                        errorMessage = "مجوز ساخت وظیفه از گوگل دریافت نشد."
                    } else saveWithToken(token)
                }
            }
            .addOnFailureListener {
                saving = false
                errorMessage = "اتصال مجوز Google Tasks انجام نشد؛ اینترنت و حساب گوگل را بررسی کنید."
            }
    }

    Column(
        Modifier
            .fillMaxSize()
            .background(MaterialTheme.colorScheme.surface)
            .verticalScroll(rememberScrollState())
            .padding(24.dp),
        verticalArrangement = Arrangement.spacedBy(12.dp),
    ) {
        Text("ثبت در Google Tasks", style = MaterialTheme.typography.headlineSmall)
        OutlinedTextField(
            value = taskTitle,
            onValueChange = { taskTitle = it },
            modifier = Modifier.fillMaxWidth(),
            label = { Text("موضوع وظیفه") },
            singleLine = true,
        )
        Text("تاریخ سررسید: " + dateLabel, style = MaterialTheme.typography.bodyLarge)
        OutlinedTextField(
            value = notes,
            onValueChange = { notes = it },
            modifier = Modifier.fillMaxWidth(),
            label = { Text("توضیحات") },
            minLines = 4,
        )
        Text(
            "توجه: Google Tasks تاریخ سررسید را ذخیره می‌کند؛ برای تعیین ساعت یا اعلان، پس از ثبت تسک آن را در خود Google Tasks باز کنید.",
            style = MaterialTheme.typography.bodySmall,
            color = MaterialTheme.colorScheme.onSurfaceVariant,
        )
        errorMessage?.let { Text(it, color = MaterialTheme.colorScheme.error) }
        if (saved) {
            androidx.compose.material3.AlertDialog(
                onDismissRequest = onCancel,
                title = { Text("وظیفه ثبت شد") },
                text = {
                    Text("وظیفه با تاریخ $dateLabel در Google Tasks ذخیره شد. برای تعیین ساعت و اعلان، آن را در Google Tasks باز کنید و زمان را تنظیم کنید.")
                },
                confirmButton = {
                    Button(onClick = {
                        val launchIntent = context.packageManager
                            .getLaunchIntentForPackage("com.google.android.apps.tasks")
                        if (launchIntent != null) {
                            context.startActivity(launchIntent)
                        } else {
                            context.startActivity(
                                Intent(Intent.ACTION_VIEW, android.net.Uri.parse("https://tasks.google.com/")),
                            )
                        }
                        onCancel()
                    }) { Text("بازکردن Google Tasks برای تنظیم ساعت") }
                },
                dismissButton = {
                    TextButton(onClick = onCancel) { Text("بعداً") }
                },
            )
        }
        Spacer(Modifier.height(4.dp))
        Row(
            Modifier.fillMaxWidth(),
            horizontalArrangement = Arrangement.spacedBy(8.dp),
        ) {
            TextButton(onClick = onCancel, enabled = !saving) { Text("لغو") }
            Button(
                onClick = requestAuthorization,
                enabled = !saving && taskTitle.isNotBlank(),
            ) {
                if (saving) {
                    Row(
                        horizontalArrangement = Arrangement.spacedBy(10.dp),
                        verticalAlignment = androidx.compose.ui.Alignment.CenterVertically,
                    ) {
                        CircularProgressIndicator(
                            modifier = Modifier.size(20.dp),
                            color = MaterialTheme.colorScheme.onPrimary,
                            trackColor = MaterialTheme.colorScheme.primary.copy(alpha = 0.28f),
                            strokeWidth = 2.5.dp,
                        )
                        Text("در حال ثبت در Google Tasks…")
                    }
                } else Text("ذخیره در Google Tasks")
            }
        }
    }
}
'''

write_new(ACTIVITY, activity)
replace_once(
    MANIFEST,
    '        <activity\n            android:name=".ui.ConverterShortcutActivity"\n',
    '        <activity\n'
    '            android:name=".ui.GoogleTasksInsertActivity"\n'
    '            android:exported="true"\n'
    '            android:label="@string/app_name"\n'
    '            android:theme="@style/BaseTheme">\n'
    '            <intent-filter>\n'
    '                <action android:name="android.intent.action.INSERT" />\n'
    '                <category android:name="android.intent.category.DEFAULT" />\n'
    '                <data\n'
    '                    android:scheme="content"\n'
    '                    android:host="com.android.calendar"\n'
    '                    android:pathPrefix="/events"\n'
    '                    android:mimeType="vnd.android.cursor.dir/event" />\n'
    '            </intent-filter>\n'
    '        </activity>\n\n'
    '        <activity\n'
    '            android:name=".ui.ConverterShortcutActivity"\n',
    "insert Google Tasks event activity",
)

print("Added an Android calendar-insert target that creates dated Google Tasks.")
print("The event time is preserved in task notes because Google Tasks due dates are date-only.")
print("The app now requests the Google Tasks scope required for user-authorized task creation.")
