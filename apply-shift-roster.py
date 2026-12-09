from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")


def replace_once(relative_path: str, old: str, new: str) -> None:
    path = root / relative_path
    source = path.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(
            f"{relative_path}: expected exactly one source block, found {count}: {old[:100]!r}"
        )
    path.write_text(source.replace(old, new, 1), encoding="utf-8")


SETTINGS = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/utils/ShiftWorkSettings.kt"
DIALOG = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/shiftwork/ShiftWorkDialog.kt"
PAINTER = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/calendarpager/DayPainter.kt"
CALENDAR = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/CalendarScreen.kt"

# Keep the new preferences in the shift-work module instead of Constants.kt so
# this patch stays independent of unrelated Google Tasks constants.
replace_once(
    SETTINGS,
    'import org.jetbrains.compose.resources.stringResource\n\n@Stable\n',
    'import org.jetbrains.compose.resources.stringResource\n\n'
    'internal const val PREF_SHIFT_GROUP_ENABLED = "ShiftGroupEnabled"\n'
    'internal const val PREF_SHIFT_GROUP_NAME = "ShiftGroupName"\n'
    'internal const val PREF_SHIFT_GROUP_ANCHOR_JDN = "ShiftGroupAnchorJdn"\n\n'
    'private fun SharedPreferences.isFourTeamShiftEnabled() =\n'
    '    getBoolean(PREF_SHIFT_GROUP_ENABLED, false)\n\n'
    'private fun SharedPreferences.fourTeamShiftGroup() =\n'
    '    getString(PREF_SHIFT_GROUP_NAME, "A")?.takeIf { it in setOf("A", "B", "C", "D") } ?: "A"\n\n'
    '@Stable\n',
)

replace_once(
    SETTINGS,
    '    val records: List<ShiftWorkRecord>,\n) {\n'
    '    constructor(preferences: SharedPreferences) : this(\n'
    '        recurs = preferences.getBoolean(PREF_SHIFT_WORK_RECURS, true),\n'
    '        startingJdn = preferences.getJdnOrNull(PREF_SHIFT_WORK_STARTING_JDN),\n'
    '        records = (preferences.getString(PREF_SHIFT_WORK_SETTING, null)\n'
    '            .orEmpty()).splitFilterNotEmpty(",").map { it.splitFilterNotEmpty("=") }\n'
    '            .filter { it.size == 2 }\n'
    '            .map { ShiftWorkRecord(type = it[0], length = it[1].toIntOrNull() ?: 1) },\n'
    '    )\n',
    '    val records: List<ShiftWorkRecord>,\n'
    '    private val cyclesBackward: Boolean = false,\n'
    '    val groupCode: String? = null,\n'
    ') {\n'
    '    constructor(preferences: SharedPreferences) : this(\n'
    '        recurs = preferences.isFourTeamShiftEnabled() ||\n'
    '            preferences.getBoolean(PREF_SHIFT_WORK_RECURS, true),\n'
    '        startingJdn = if (preferences.isFourTeamShiftEnabled()) {\n'
    '            preferences.getJdnOrNull(PREF_SHIFT_GROUP_ANCHOR_JDN)?.let { anchor ->\n'
    '                anchor + when (preferences.fourTeamShiftGroup()) {\n'
    '                    "B" -> 2\n'
    '                    "C" -> -1\n'
    '                    "D" -> 1\n'
    '                    else -> 0\n'
    '                }\n'
    '            }\n'
    '        } else preferences.getJdnOrNull(PREF_SHIFT_WORK_STARTING_JDN),\n'
    '        records = if (preferences.isFourTeamShiftEnabled()) {\n'
    '            listOf(ShiftWorkRecord("d", 1), ShiftWorkRecord("n", 1), ShiftWorkRecord("r", 2))\n'
    '        } else {\n'
    '            (preferences.getString(PREF_SHIFT_WORK_SETTING, null)\n'
    '                .orEmpty()).splitFilterNotEmpty(",").map { it.splitFilterNotEmpty("=") }\n'
    '                .filter { it.size == 2 }\n'
    '                .map { ShiftWorkRecord(type = it[0], length = it[1].toIntOrNull() ?: 1) }\n'
    '        },\n'
    '        cyclesBackward = preferences.isFourTeamShiftEnabled(),\n'
    '        groupCode = preferences.fourTeamShiftGroup().takeIf { preferences.isFourTeamShiftEnabled() },\n'
    '    )\n',
)

replace_once(
    SETTINGS,
    '        if (jdn < shiftWorkStartingJdn || totalDays == 0) return null\n\n'
    '        val passedDays = jdn - shiftWorkStartingJdn\n'
    '        if (!recurs && passedDays >= totalDays) return null\n\n'
    '        val dayInPeriod = passedDays % totalDays\n',
    '        if (totalDays == 0 || (jdn < shiftWorkStartingJdn && !cyclesBackward)) return null\n\n'
    '        val passedDays = jdn - shiftWorkStartingJdn\n'
    '        if (!recurs && passedDays >= totalDays) return null\n\n'
    '        val dayInPeriod = ((passedDays % totalDays) + totalDays) % totalDays\n',
)

replace_once(
    SETTINGS,
    '        // Skip rests on abbreviated mode\n'
    '        if (recurs && abbreviated && (type == "r" || type == shiftWorkTitles["r"])) return null\n',
    '        // Month cells show only the selected team letter on working days.\n'
    '        if (abbreviated && groupCode != null) {\n'
    '            return groupCode.takeUnless { type == "r" || type == shiftWorkTitles["r"] }\n'
    '        }\n\n'
    '        // Skip rests on abbreviated mode\n'
    '        if (recurs && abbreviated && (type == "r" || type == shiftWorkTitles["r"])) return null\n',
)

replace_once(
    DIALOG,
    'import androidx.compose.foundation.layout.Box\n',
    'import androidx.compose.foundation.layout.Arrangement\n'
    'import androidx.compose.foundation.layout.Box\n',
)

replace_once(
    DIALOG,
    'import com.byagowi.persiancalendar.utils.formatDate\n',
    'import com.byagowi.persiancalendar.utils.PREF_SHIFT_GROUP_ANCHOR_JDN\n'
    'import com.byagowi.persiancalendar.utils.PREF_SHIFT_GROUP_ENABLED\n'
    'import com.byagowi.persiancalendar.utils.PREF_SHIFT_GROUP_NAME\n'
    'import com.byagowi.persiancalendar.utils.formatDate\n'
    'import com.byagowi.persiancalendar.utils.getJdnOrNull\n',
)

replace_once(
    DIALOG,
    'import com.byagowi.persiancalendar.entities.Jdn\n',
    'import com.byagowi.persiancalendar.entities.Calendar\n'
    'import com.byagowi.persiancalendar.entities.Jdn\n',
)

replace_once(
    DIALOG,
    '    val shiftWorks = rememberSaveable {\n'
    '        val items = shiftWorkSettings.records.takeIf { it.isNotEmpty() } ?: listOf(\n'
    '            ShiftWorkRecord(shiftWorkKeyToString("d"), 1),\n'
    '        )\n'
    '        mutableStateListOf<ShiftWorkRecord>().apply { addAll(items) }\n'
    '    }\n'
    '    var isFirstSetup by rememberSaveable { mutableStateOf(shiftWorkSettings.startingJdn == null) }\n'
    '    var startingDate by rememberSaveable {\n'
    '        mutableStateOf(shiftWorkSettings.startingJdn ?: selectedJdn)\n'
    '    }\n'
    '    var recurs by rememberSaveable { mutableStateOf(shiftWorkSettings.recurs) }\n\n'
    '    val context = LocalContext.current\n'
    '    Column(modifier) {\n',
    '    val context = LocalContext.current\n'
    '    val preferences = context.preferences\n'
    '    var fourTeamMode by rememberSaveable {\n'
    '        mutableStateOf(preferences.getBoolean(PREF_SHIFT_GROUP_ENABLED, false))\n'
    '    }\n'
    '    var selectedGroup by rememberSaveable {\n'
    '        mutableStateOf(preferences.getString(PREF_SHIFT_GROUP_NAME, "A") ?: "A")\n'
    '    }\n'
    '    val shiftWorks = rememberSaveable {\n'
    '        val storedManualRecords = preferences.getString(PREF_SHIFT_WORK_SETTING, null)\n'
    '            .orEmpty().split(",").mapNotNull { row ->\n'
    '                val parts = row.split("=")\n'
    '                if (parts.size != 2) null\n'
    '                else ShiftWorkRecord(parts[0], parts[1].toIntOrNull() ?: 1)\n'
    '            }\n'
    '        val items = (if (fourTeamMode) storedManualRecords else shiftWorkSettings.records)\n'
    '            .takeIf { it.isNotEmpty() } ?: listOf(ShiftWorkRecord(shiftWorkKeyToString("d"), 1))\n'
    '        mutableStateListOf<ShiftWorkRecord>().apply { addAll(items) }\n'
    '    }\n'
    '    var isFirstSetup by rememberSaveable {\n'
    '        mutableStateOf(!fourTeamMode && shiftWorkSettings.startingJdn == null)\n'
    '    }\n'
    '    var startingDate by rememberSaveable {\n'
    '        mutableStateOf(\n'
    '            if (fourTeamMode) {\n'
    '                preferences.getJdnOrNull(PREF_SHIFT_GROUP_ANCHOR_JDN)\n'
    '                    ?: Jdn(Calendar.SHAMSI, 1405, 9, 16)\n'
    '            } else shiftWorkSettings.startingJdn ?: selectedJdn,\n'
    '        )\n'
    '    }\n'
    '    var recurs by rememberSaveable {\n'
    '        mutableStateOf(preferences.getBoolean(PREF_SHIFT_WORK_RECURS, true))\n'
    '    }\n\n'
    '    Column(modifier) {\n'
    '        Row(\n'
    '            Modifier\n'
    '                .fillMaxWidth()\n'
    '                .toggleable(fourTeamMode, role = Role.Checkbox) {\n'
    '                    fourTeamMode = it\n'
    '                    if (it) {\n'
    '                        startingDate = preferences.getJdnOrNull(PREF_SHIFT_GROUP_ANCHOR_JDN)\n'
    '                            ?: Jdn(Calendar.SHAMSI, 1405, 9, 16)\n'
    '                        isFirstSetup = false\n'
    '                    } else {\n'
    '                        startingDate = preferences.getJdnOrNull(PREF_SHIFT_WORK_STARTING_JDN) ?: selectedJdn\n'
    '                        isFirstSetup = preferences.getJdnOrNull(PREF_SHIFT_WORK_STARTING_JDN) == null\n'
    '                    }\n'
    '                }\n'
    '                .padding(horizontal = SettingsHorizontalPaddingItem.dp)\n'
    '                .defaultMinSize(minHeight = SettingsItemHeight.dp),\n'
    '            verticalAlignment = Alignment.CenterVertically,\n'
    '        ) {\n'
    '            Checkbox(checked = fourTeamMode, onCheckedChange = null)\n'
    '            Spacer(Modifier.width(SettingsHorizontalPaddingItem.dp))\n'
    '            Text("شیفت ۱۲ ساعته چهارگروهی")\n'
    '        }\n',
)

date_block = '''        Text(
            stringResource(
                if (isFirstSetup) Res.string.shift_work_starting_date
                else Res.string.shift_work_starting_date_edit,
                formatDate(startingDate on mainCalendar),
            ),
            modifier = Modifier.padding(horizontal = 24.dp),
        )
'''
team_block = date_block + '''        if (fourTeamMode) {
            Text(
                "گروه کاری خود را انتخاب کنید",
                modifier = Modifier.padding(horizontal = 24.dp, vertical = 8.dp),
            )
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 12.dp),
                horizontalArrangement = Arrangement.SpaceEvenly,
            ) {
                listOf("A", "B", "C", "D").forEach { group ->
                    TextButton(onClick = { selectedGroup = group }) {
                        Text(if (selectedGroup == group) "✓ $group" else group)
                    }
                }
            }
            Text(
                "الگوی چرخش: دو روز کار و دو روز استراحت. حرف گروه فقط زیر تاریخ‌های کاری نمایش داده می‌شود.",
                modifier = Modifier.padding(horizontal = 24.dp, vertical = 4.dp),
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
'''
replace_once(DIALOG, date_block, team_block)

recurs_block = '''        Row(
            Modifier
                .fillMaxWidth()
                .toggleable(recurs, role = Role.Checkbox) { recurs = it }
                .padding(horizontal = SettingsHorizontalPaddingItem.dp)
                .defaultMinSize(minHeight = SettingsItemHeight.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Checkbox(checked = recurs, onCheckedChange = null)
            Spacer(Modifier.width(SettingsHorizontalPaddingItem.dp))
            Text(stringResource(Res.string.recurs))
        }
'''
replace_once(DIALOG, recurs_block, '        if (!fourTeamMode) {\n' + recurs_block + '        }\n')
replace_once(DIALOG, '        val lazyListState = rememberLazyListState()\n',
             '        if (!fourTeamMode) {\n        val lazyListState = rememberLazyListState()\n')
replace_once(DIALOG, '            ScrollShadow(lazyListState)\n        }\n\n        Spacer(Modifier.height(8.dp))\n',
             '            ScrollShadow(lazyListState)\n        }\n        }\n\n        Spacer(Modifier.height(8.dp))\n')
replace_once(
    DIALOG,
    '            TextButton(\n'
    '                onClick = { shiftWorks += ShiftWorkRecord(shiftWorkKeyToString("r"), 1) },\n'
    '            ) { Text(stringResource(Res.string.add)) }\n',
    '            if (!fourTeamMode) TextButton(\n'
    '                onClick = { shiftWorks += ShiftWorkRecord(shiftWorkKeyToString("r"), 1) },\n'
    '            ) { Text(stringResource(Res.string.add)) }\n',
)
replace_once(
    DIALOG,
    '                startingDate = selectedJdn\n'
    '                isFirstSetup = true\n'
    '                shiftWorks.clear()\n',
    '                startingDate = selectedJdn\n'
    '                isFirstSetup = !fourTeamMode\n'
    '                if (!fourTeamMode) shiftWorks.clear()\n',
)

replace_once(
    DIALOG,
    '                    context.preferences.edit {\n'
    '                        val result = shiftWorks.filter { it.length != 0 }.joinToString(",") {\n'
    '                            "${it.type.replace("=", "").replace(",", "")}=${it.length}"\n'
    '                        }\n'
    '                        if (result.isEmpty()) remove(PREF_SHIFT_WORK_STARTING_JDN)\n'
    '                        else putJdn(PREF_SHIFT_WORK_STARTING_JDN, startingDate)\n'
    '                        putString(PREF_SHIFT_WORK_SETTING, result)\n'
    '                        putBoolean(PREF_SHIFT_WORK_RECURS, recurs)\n'
    '                    }\n',
    '                    preferences.edit {\n'
    '                        if (fourTeamMode) {\n'
    '                            putBoolean(PREF_SHIFT_GROUP_ENABLED, true)\n'
    '                            putString(PREF_SHIFT_GROUP_NAME, selectedGroup)\n'
    '                            putJdn(PREF_SHIFT_GROUP_ANCHOR_JDN, startingDate)\n'
    '                        } else {\n'
    '                            putBoolean(PREF_SHIFT_GROUP_ENABLED, false)\n'
    '                            val result = shiftWorks.filter { it.length != 0 }.joinToString(",") {\n'
    '                                "${it.type.replace("=", "").replace(",", "")}=${it.length}"\n'
    '                            }\n'
    '                            if (result.isEmpty()) remove(PREF_SHIFT_WORK_STARTING_JDN)\n'
    '                            else putJdn(PREF_SHIFT_WORK_STARTING_JDN, startingDate)\n'
    '                            putString(PREF_SHIFT_WORK_SETTING, result)\n'
    '                            putBoolean(PREF_SHIFT_WORK_RECURS, recurs)\n'
    '                        }\n'
    '                    }\n',
)

replace_once(
    PAINTER,
    '    private var isMoonInScorpio = false\n    private var header = ""\n',
    '    private var isMoonInScorpio = false\n    private var header = ""\n    private var subscriptHeader = ""\n',
)
replace_once(
    PAINTER,
    '        drawIndicators(canvas) // whether a day has event or appointment\n'
    '        drawHeader(canvas) // shift work header\n'
    '        drawCircle(canvas) // background circle, if is needed\n',
    '        drawIndicators(canvas) // whether a day has event or appointment\n'
    '        drawHeader(canvas) // secondary calendar and zodiac header\n'
    '        drawSubscriptHeader(canvas) // shift group letter beneath the date\n'
    '        drawCircle(canvas) // background circle, if is needed\n',
)
replace_once(
    PAINTER,
    '    private fun drawHeader(canvas: Canvas) {\n',
    '    private fun drawSubscriptHeader(canvas: Canvas) {\n'
    '        if (subscriptHeader.isNotEmpty()) canvas.drawText(\n'
    '            subscriptHeader,\n'
    '            width / 2f,\n'
    '            height / 2f + paints.subscriptHeaderYOffset,\n'
    '            paints.subscriptHeaderTextPaint,\n'
    '        )\n'
    '    }\n\n'
    '    private fun drawHeader(canvas: Canvas) {\n',
)
replace_once(
    PAINTER,
    '        this.header = listOfNotNull(\n'
    '            if (secondaryCalendar == null || jdn == null) null\n'
    '            else getSecondaryCalendarNumeral(secondaryCalendar).format(\n'
    '                (jdn on secondaryCalendar).dayOfMonth,\n'
    '            ),\n'
    '            header,\n'
    '//            if (BuildConfig.DEVELOPMENT && isAstronomicalExtraFeaturesEnabled && eventsRepository.iranAncient && language.isPersian) {\n'
    '//                jdn?.toPersianDate()?.let { HistoricalPersianDate(it).extraTitle }\n'
    '//            } else null,\n'
    '        ).joinToString(" ")\n',
    '        this.header = if (secondaryCalendar == null || jdn == null) ""\n'
    '        else getSecondaryCalendarNumeral(secondaryCalendar).format(\n'
    '            (jdn on secondaryCalendar).dayOfMonth,\n'
    '        )\n'
    '        this.subscriptHeader = header.orEmpty()\n',
)
replace_once(
    PAINTER,
    '    val headerScorpioYOffset = -diameter * 10 / 40\n\n'
    '    val dayOfMonthNumberTextHolidayPaint',
    '    val headerScorpioYOffset = -diameter * 10 / 40\n'
    '    val subscriptHeaderYOffset = diameter * 16 / 40\n'
    '    val subscriptHeaderTextPaint = Paint(Paint.ANTI_ALIAS_FLAG).also {\n'
    '        it.textAlign = Paint.Align.CENTER\n'
    '        it.textSize = diameter * 6 / 40\n'
    '        it.color = colors.colorTextDayName.toArgb()\n'
    '        if (isWidget) addShadowIfNeeded(it)\n'
    '        if (typeface != null) it.typeface = typeface\n'
    '    }\n\n'
    '    val dayOfMonthNumberTextHolidayPaint',
)


# Calibrate the four-team cycle from a known real-world day.
replace_once(
    SETTINGS,
    'internal const val PREF_SHIFT_GROUP_ANCHOR_JDN = "ShiftGroupAnchorJdn"\n',
    'internal const val PREF_SHIFT_GROUP_ANCHOR_JDN = "ShiftGroupAnchorJdn"\n'
    'internal const val PREF_SHIFT_GROUP_DAY_GROUP = "ShiftGroupDayGroup"\n',
)

replace_once(
    SETTINGS,
    '    getString(PREF_SHIFT_GROUP_NAME, "A")?.takeIf { it in setOf("A", "B", "C", "D") } ?: "A"\n\n',
    '    getString(PREF_SHIFT_GROUP_NAME, "A")?.takeIf { it in setOf("A", "B", "C", "D") } ?: "A"\n\n'
    'private fun SharedPreferences.fourTeamDayGroup() =\n'
    '    getString(PREF_SHIFT_GROUP_DAY_GROUP, "A")?.takeIf { it in setOf("A", "B", "C", "D") } ?: "A"\n\n'
    'private fun fourTeamShiftStartOffset(dayGroup: String, group: String): Int {\n'
    '    val order = listOf("A", "C", "B", "D")\n'
    '    val dayIndex = order.indexOf(dayGroup).takeIf { it >= 0 } ?: 0\n'
    '    val groupIndex = order.indexOf(group).takeIf { it >= 0 } ?: 0\n'
    '    return when ((groupIndex - dayIndex + order.size) % order.size) {\n'
    '        0 -> 0\n'
    '        1 -> -1\n'
    '        2 -> 2\n'
    '        else -> 1\n'
    '    }\n'
    '}\n\n',
)

replace_once(
    SETTINGS,
    '                anchor + when (preferences.fourTeamShiftGroup()) {\n'
    '                    "B" -> 2\n'
    '                    "C" -> -1\n'
    '                    "D" -> 1\n'
    '                    else -> 0\n'
    '                }\n',
    '                anchor + fourTeamShiftStartOffset(\n'
    '                    preferences.fourTeamDayGroup(),\n'
    '                    preferences.fourTeamShiftGroup(),\n'
    '                )\n',
)

replace_once(
    DIALOG,
    'import com.byagowi.persiancalendar.utils.PREF_SHIFT_GROUP_NAME\n',
    'import com.byagowi.persiancalendar.utils.PREF_SHIFT_GROUP_NAME\n'
    'import com.byagowi.persiancalendar.utils.PREF_SHIFT_GROUP_DAY_GROUP\n',
)

replace_once(
    DIALOG,
    '    var selectedGroup by rememberSaveable {\n'
    '        mutableStateOf(preferences.getString(PREF_SHIFT_GROUP_NAME, "A") ?: "A")\n'
    '    }\n',
    '    var selectedGroup by rememberSaveable {\n'
    '        mutableStateOf(preferences.getString(PREF_SHIFT_GROUP_NAME, "A") ?: "A")\n'
    '    }\n'
    '    var dayGroupAtReference by rememberSaveable {\n'
    '        mutableStateOf(preferences.getString(PREF_SHIFT_GROUP_DAY_GROUP, "A") ?: "A")\n'
    '    }\n',
)

replace_once(
    DIALOG,
    '''        Text(
            stringResource(
                if (isFirstSetup) Res.string.shift_work_starting_date
                else Res.string.shift_work_starting_date_edit,
                formatDate(startingDate on mainCalendar),
            ),
            modifier = Modifier.padding(horizontal = 24.dp),
        )
''',
    '''        Text(
            if (fourTeamMode) {
                "تاریخ مبنای الگوی شیفت: " + formatDate(startingDate on mainCalendar)
            } else {
                stringResource(
                    if (isFirstSetup) Res.string.shift_work_starting_date
                    else Res.string.shift_work_starting_date_edit,
                    formatDate(startingDate on mainCalendar),
                )
            },
            modifier = Modifier.padding(horizontal = 24.dp),
        )
''',
)

replace_once(
    DIALOG,
    '''        if (fourTeamMode) {
            Text(
                "گروه کاری خود را انتخاب کنید",
                modifier = Modifier.padding(horizontal = 24.dp, vertical = 8.dp),
            )
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 12.dp),
                horizontalArrangement = Arrangement.SpaceEvenly,
            ) {
                listOf("A", "B", "C", "D").forEach { group ->
                    TextButton(onClick = { selectedGroup = group }) {
                        Text(if (selectedGroup == group) "✓ $group" else group)
                    }
                }
            }
            Text(
                "الگوی چرخش: دو روز کار و دو روز استراحت. حرف گروه فقط زیر تاریخ‌های کاری نمایش داده می‌شود.",
                modifier = Modifier.padding(horizontal = 24.dp, vertical = 4.dp),
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
''',
    '''        if (fourTeamMode) {
            Text(
                "گروه شما در این گوشی",
                modifier = Modifier.padding(horizontal = 24.dp, vertical = 8.dp),
            )
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 12.dp),
                horizontalArrangement = Arrangement.SpaceEvenly,
            ) {
                listOf("A", "B", "C", "D").forEach { group ->
                    TextButton(onClick = { selectedGroup = group }) {
                        Text(if (selectedGroup == group) "✓ $group" else group)
                    }
                }
            }
            Text(
                "در تاریخ مبنا، کدام گروه روزکار است؟",
                modifier = Modifier.padding(horizontal = 24.dp, vertical = 8.dp),
            )
            Row(
                Modifier.fillMaxWidth().padding(horizontal = 12.dp),
                horizontalArrangement = Arrangement.SpaceEvenly,
            ) {
                listOf("A", "B", "C", "D").forEach { group ->
                    TextButton(onClick = { dayGroupAtReference = group }) {
                        Text(if (dayGroupAtReference == group) "✓ $group" else group)
                    }
                }
            }
            Text(
                "تاریخ مبنا را روی روزی بگذارید که از شیفت واقعی آن مطمئن هستید؛ روزبان شیفت هر چهار گروه را بر اساس آن محاسبه می‌کند.",
                modifier = Modifier.padding(horizontal = 24.dp, vertical = 4.dp),
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
        }
''',
)

replace_once(
    DIALOG,
    'Text(stringResource(Res.string.shift_work_reset_button))',
    'Text(if (fourTeamMode) "تعیین این تاریخ به‌عنوان مبنا" else stringResource(Res.string.shift_work_reset_button))',
)

replace_once(
    DIALOG,
    '                            putString(PREF_SHIFT_GROUP_NAME, selectedGroup)\n'
    '                            putJdn(PREF_SHIFT_GROUP_ANCHOR_JDN, startingDate)\n',
    '                            putString(PREF_SHIFT_GROUP_NAME, selectedGroup)\n'
    '                            putString(PREF_SHIFT_GROUP_DAY_GROUP, dayGroupAtReference)\n'
    '                            putJdn(PREF_SHIFT_GROUP_ANCHOR_JDN, startingDate)\n',
)

# Make the team code a true, readable subscript beside the date numeral.
replace_once(
    PAINTER,
    '    private var subscriptHeader = ""\n',
    '    private var subscriptHeader = ""\n'
    '    private var dayNumberRight = width / 2f\n'
    '    private var dayNumberBaseline = height / 2f\n',
)

replace_once(
    PAINTER,
    '        // Draw day number/label\n'
    '        canvas.drawText(text, width / 2f, yPos + paints.dayOffsetY, textPaint)\n',
    '        // Draw day number/label and remember its lower-right corner for the shift subscript.\n'
    '        dayNumberBaseline = yPos + paints.dayOffsetY\n'
    '        dayNumberRight = width / 2f + textPaint.measureText(text) / 2f\n'
    '        canvas.drawText(text, width / 2f, dayNumberBaseline, textPaint)\n',
)

replace_once(
    PAINTER,
    '        if (subscriptHeader.isNotEmpty()) canvas.drawText(\n'
    '            subscriptHeader,\n'
    '            width / 2f,\n'
    '            height / 2f + paints.subscriptHeaderYOffset,\n'
    '            paints.subscriptHeaderTextPaint,\n'
    '        )\n',
    '        if (subscriptHeader.isNotEmpty() && jdn != null) canvas.drawText(\n'
    '            subscriptHeader,\n'
    '            dayNumberRight + paints.subscriptHeaderGap,\n'
    '            dayNumberBaseline + paints.subscriptHeaderYOffset,\n'
    '            paints.subscriptHeaderTextPaint,\n'
    '        )\n',
)

replace_once(
    PAINTER,
    '    val subscriptHeaderYOffset = diameter * 16 / 40\n'
    '    val subscriptHeaderTextPaint = Paint(Paint.ANTI_ALIAS_FLAG).also {\n'
    '        it.textAlign = Paint.Align.CENTER\n'
    '        it.textSize = diameter * 6 / 40\n'
    '        it.color = colors.colorTextDayName.toArgb()\n'
    '        if (isWidget) addShadowIfNeeded(it)\n'
    '        if (typeface != null) it.typeface = typeface\n'
    '    }\n',
    '    val subscriptHeaderYOffset = diameter * 10 / 40\n'
    '    val subscriptHeaderGap = diameter * 12 / 40\n'
    '    val subscriptHeaderTextPaint = Paint(Paint.ANTI_ALIAS_FLAG).also {\n'
    '        it.textAlign = Paint.Align.LEFT\n'
    '        it.textSize = diameter * 8 / 40\n'
    '        it.isFakeBoldText = true\n'
    '        it.color = colors.colorTextDayName.toArgb()\n'
    '        if (isWidget) addShadowIfNeeded(it)\n'
    '        if (typeface != null) it.typeface = typeface\n'
    '    }\n',
)

# Add a compact selected-day shift card and a restrained color legend.
replace_once(
    CALENDAR,
    "import androidx.compose.foundation.layout.fillMaxWidth\n",
    "import androidx.compose.foundation.layout.fillMaxWidth\n"
    "import androidx.compose.foundation.shape.CircleShape\n"
    "import androidx.compose.foundation.shape.RoundedCornerShape\n",
)
replace_once(
    CALENDAR,
    "private fun ShiftWorkView(shiftWorkTitle: String?, today: Jdn, selectedDay: Jdn) {\n"
    "    Column {\n",
    "private fun ShiftWorkView(shiftWorkTitle: String?, today: Jdn, selectedDay: Jdn) {\n"
    "    Column(\n"
    "        Modifier\n"
    "            .fillMaxWidth()\n"
    "            .padding(horizontal = 12.dp, vertical = 6.dp)\n"
    "            .background(MaterialTheme.colorScheme.surfaceContainerLow, RoundedCornerShape(16.dp))\n"
    "            .padding(horizontal = 14.dp, vertical = 10.dp),\n"
    "        verticalArrangement = Arrangement.spacedBy(8.dp),\n"
    "    ) {\n"
    "        Text(\n"
    "            \"وضعیت شیفت تاریخ انتخاب‌شده\",\n"
    "            style = MaterialTheme.typography.labelLarge,\n"
    "            color = MaterialTheme.colorScheme.onSurfaceVariant,\n"
    "            modifier = Modifier.fillMaxWidth(),\n"
    "            textAlign = TextAlign.Center,\n"
    "        )\n"
)
replace_once(
    CALENDAR,
    "        val shiftWorkInDaysDistance =\n"
    "            shiftWorkSettings.getShiftWorksInDaysDistance(today, selectedDay)\n",
    "        Row(\n"
    "            modifier = Modifier.fillMaxWidth(),\n"
    "            horizontalArrangement = Arrangement.SpaceEvenly,\n"
    "            verticalAlignment = Alignment.CenterVertically,\n"
    "        ) {\n"
    "            listOf(\n"
    "                Triple(\"روزکار\", MaterialTheme.colorScheme.primary, 0),\n"
    "                Triple(\"شب‌کار\", MaterialTheme.colorScheme.tertiary, 1),\n"
    "                Triple(\"استراحت\", MaterialTheme.colorScheme.outline, 2),\n"
    "            ).forEach { (label, color, _) ->\n"
    "                Row(verticalAlignment = Alignment.CenterVertically, horizontalArrangement = Arrangement.spacedBy(5.dp)) {\n"
    "                    Box(Modifier.size(8.dp).background(color, CircleShape))\n"
    "                    Text(label, style = MaterialTheme.typography.labelSmall, color = MaterialTheme.colorScheme.onSurfaceVariant)\n"
    "                }\n"
    "            }\n"
    "        }\n"
    "        val shiftWorkInDaysDistance =\n"
    "            shiftWorkSettings.getShiftWorksInDaysDistance(today, selectedDay)\n"
)

print("Added editable shift-cycle calibration and larger lower-right group subscript.")

print("Applied four-team 12-hour roster with editable reference date/day group and readable subscript.")
print("Reference: 16 Azar 1405; A=day, C=night, B/D=rest.")
print("Group offsets: A=0, B=+2, C=-1, D=+1; cycle repeats every four days.")
print("The date-cell abbreviation is only the selected team letter; selected-day details remain day/night/rest.")
print("Existing manual shift settings are preserved when four-team mode is enabled.")
