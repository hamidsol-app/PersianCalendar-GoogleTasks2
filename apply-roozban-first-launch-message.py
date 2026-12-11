from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")
app = root / "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/App.kt"
source = app.read_text(encoding="utf-8")


def replace_once(old: str, new: str, label: str) -> None:
    global source
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"App.kt: expected exactly one {label} anchor, found {count}")
    source = source.replace(old, new, 1)


replace_once(
    "import androidx.compose.material3.Icon\n",
    "import androidx.compose.material3.AlertDialog\n"
    "import androidx.compose.material3.Icon\n"
    "import androidx.compose.material3.TextButton\n",
    "Material 3 dialog imports",
)

replace_once(
    "    val deviceEventsCache = rememberDeviceCalendarEventsCache()\n",
    "    val deviceEventsCache = rememberDeviceCalendarEventsCache()\n"
    "    RoozbanFirstLaunchNotice()\n",
    "first-launch notice call",
)

replace_once(
    "private sealed interface Screen : NavKey {\n",
    '''private const val PREF_ROOZBAN_FIRST_LAUNCH_NOTICE_SHOWN =
    "RoozbanFirstLaunchNoticeShownV1"

/**
 * Shows one short onboarding message once per installation.
 * The flag is persisted before displaying so recreation/update won't repeat it.
 */
@Composable
private fun RoozbanFirstLaunchNotice() {
    val context = LocalContext.current
    var isVisible by rememberSaveable { mutableStateOf(false) }

    LaunchedEffect(Unit) {
        val preferences = context.preferences
        if (!preferences.getBoolean(PREF_ROOZBAN_FIRST_LAUNCH_NOTICE_SHOWN, false)) {
            preferences.edit {
                putBoolean(PREF_ROOZBAN_FIRST_LAUNCH_NOTICE_SHOWN, true)
            }
            isVisible = true
        }
    }

    if (isVisible) {
        AlertDialog(
            onDismissRequest = { isVisible = false },
            title = {
                Text("برای استفاده بهتر از روزبان")
            },
            text = {
                Text(
                    "پیشنهاد می‌کنیم برنامه Google Tasks را نیز نصب کنید و با همان حساب Google " +
                        "متصل به روزبان وارد شوید تا مدیریت وظایف برایتان آسان‌تر باشد. " +
                        "همچنین می‌توانید ویجت‌های روزبان را به صفحه اصلی گوشی اضافه کنید تا " +
                        "تاریخ و برنامه شیفت را سریع‌تر مشاهده کنید. " +
                        "نصب Google Tasks برای استفاده از تقویم روزبان الزامی نیست."
                )
            },
            confirmButton = {
                TextButton(onClick = { isVisible = false }) {
                    Text("متوجه شدم")
                }
            },
        )
    }
}

private sealed interface Screen : NavKey {
''',
    "first-launch notice helper",
)

app.write_text(source, encoding="utf-8")
print("Added a single, persistent first-launch Roozban notice.")
