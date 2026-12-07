from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")

def replace_once(path: str, old: str, new: str) -> None:
    file = root / path
    source = file.read_text(encoding="utf-8")
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"{path}: expected one target block, found {count}: {old[:90]!r}")
    file.write_text(source.replace(old, new, 1), encoding="utf-8")

replace_once(
    "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/Constants.kt",
    'const val PREF_SHIFT_WORK_RECURS = "ShiftWorkRecurs"\n',
    'const val PREF_SHIFT_WORK_RECURS = "ShiftWorkRecurs"\n'
    'const val PREF_SHIFT_WORK_GROUP = "ShiftWorkGroup"\n',
)

settings_path = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/utils/ShiftWorkSettings.kt"
settings = r'''package com.byagowi.persiancalendar.utils

import android.content.SharedPreferences
import androidx.compose.runtime.Composable
import androidx.compose.runtime.Stable
import com.byagowi.persiancalendar.PREF_SHIFT_WORK_GROUP
import com.byagowi.persiancalendar.PREF_SHIFT_WORK_RECURS
import com.byagowi.persiancalendar.PREF_SHIFT_WORK_SETTING
import com.byagowi.persiancalendar.PREF_SHIFT_WORK_STARTING_JDN
import com.byagowi.persiancalendar.entities.Jdn
import com.byagowi.persiancalendar.entities.ShiftWorkRecord
import com.byagowi.persiancalendar.global.numeral
import com.byagowi.persiancalendar.global.shiftWorkTitles
import com.byagowi.persiancalendar.global.spacedColon
import com.byagowi.persiancalendar.global.spacedComma
import com.byagowi.persiancalendar.shared.generated.resources.Res
import com.byagowi.persiancalendar.shared.generated.resources.days
import com.byagowi.persiancalendar.shared.generated.resources.days_distance
import org.jetbrains.compose.resources.pluralStringResource
import org.jetbrains.compose.resources.stringResource

private fun String?.asShiftGroupCode(): String? =
    this?.takeIf { it == "A" || it == "B" || it == "C" || it == "D" }

private val fourTeamShiftRecords = listOf(
    ShiftWorkRecord(type = "d", length = 1),
    ShiftWorkRecord(type = "n", length = 1),
    ShiftWorkRecord(type = "r", length = 2),
)

@Stable
data class ShiftWorkSettings(
    val recurs: Boolean,
    val startingJdn: Jdn?,
    val records: List<ShiftWorkRecord>,
    val groupCode: String? = null,
) {
    constructor(preferences: SharedPreferences) : this(
        recurs = preferences.getString(PREF_SHIFT_WORK_GROUP, null).asShiftGroupCode() != null ||
            preferences.getBoolean(PREF_SHIFT_WORK_RECURS, true),
        startingJdn = preferences.getJdnOrNull(PREF_SHIFT_WORK_STARTING_JDN),
        records = if (preferences.getString(PREF_SHIFT_WORK_GROUP, null).asShiftGroupCode() != null) {
            fourTeamShiftRecords
        } else {
            preferences.getString(PREF_SHIFT_WORK_SETTING, null)
                .orEmpty().splitFilterNotEmpty(",").map { it.splitFilterNotEmpty("=") }
                .filter { it.size == 2 }
                .map { ShiftWorkRecord(type = it[0], length = it[1].toIntOrNull() ?: 1) }
        },
        groupCode = preferences.getString(PREF_SHIFT_WORK_GROUP, null).asShiftGroupCode(),
    )

    private val totalDays: Int = records.sumOf { it.length }

    fun workTitle(jdn: Jdn, abbreviated: Boolean = false): String? {
        val shiftWorkStartingJdn = startingJdn ?: return null
        if (totalDays == 0) return null

        val passedDays = jdn - shiftWorkStartingJdn
        if (groupCode == null && passedDays < 0) return null
        if (!recurs && passedDays >= totalDays) return null

        // On 16 Azar 1405 the reference is A=day, B=rest, C=night, D=rest.
        // Base cycle: day, night, rest, rest; group offsets follow the 1401 roster.
        val groupOffset = when (groupCode) {
            "B" -> 2
            "C" -> 1
            "D" -> 3
            else -> 0
        }
        val rawDayInPeriod = passedDays + groupOffset
        val dayInPeriod = ((rawDayInPeriod % totalDays) + totalDays) % totalDays

        var accumulation = 0
        val type = records.firstOrNull {
            accumulation += it.length
            accumulation > dayInPeriod
        }?.type ?: return null

        if (groupCode == null && recurs && abbreviated &&
            (type == "r" || type == shiftWorkTitles["r"])
        ) return null

        val title = shiftWorkTitles[type] ?: type
        if (groupCode != null) {
            val shiftCode = when (type) {
                "d" -> "1"
                "n" -> "2"
                "r" -> "R"
                else -> title.take(1)
            }
            return if (abbreviated) "$groupCode$shiftCode" else "$groupCode · $title"
        }
        return if (abbreviated && title.length > 2) {
            title.split('/').mapNotNull { it.trim().firstOrNull() }.joinToString("/")
        } else title
    }

    @Composable
    fun getShiftWorksInDaysDistance(today: Jdn, jdn: Jdn): String? {
        if (records.isEmpty()) return null
        if ((jdn - today) !in 1..365) return null
        val shiftWorksInDaysDistance = (today + 1..jdn).groupBy(::workTitle)
        if (shiftWorksInDaysDistance.size < 2 || null in shiftWorksInDaysDistance) return null
        @Suppress("SimplifiableCallChain") return stringResource(Res.string.days_distance) + spacedColon + shiftWorksInDaysDistance.entries.map { (title, days) ->
            pluralStringResource(
                Res.plurals.days, days.size, numeral.format(days.size),
            ) + " " + title
        }.joinToString(spacedComma)
    }

    companion object {
        val empty = ShiftWorkSettings(true, null, emptyList())
    }
}
'''
(root / settings_path).write_text(settings, encoding="utf-8")

dialog_path = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/shiftwork/ShiftWorkDialog.kt"
dialog_file = root / dialog_path
dialog = dialog_file.read_text(encoding="utf-8")

def dialog_replace(old: str, new: str) -> None:
    global dialog
    count = dialog.count(old)
    if count != 1:
        raise SystemExit(f"{dialog_path}: expected one target block, found {count}: {old[:90]!r}")
    dialog = dialog.replace(old, new, 1)

dialog_replace(
    "import com.byagowi.persiancalendar.PREF_SHIFT_WORK_RECURS\n",
    "import com.byagowi.persiancalendar.PREF_SHIFT_WORK_GROUP\n"
    "import com.byagowi.persiancalendar.PREF_SHIFT_WORK_RECURS\n",
)
dialog_replace(
    "import com.byagowi.persiancalendar.entities.Jdn\n",
    "import com.byagowi.persiancalendar.entities.Calendar\n"
    "import com.byagowi.persiancalendar.entities.Jdn\n",
)
dialog_replace(
    "    var recurs by rememberSaveable { mutableStateOf(shiftWorkSettings.recurs) }\n",
    "    var recurs by rememberSaveable { mutableStateOf(shiftWorkSettings.recurs) }\n"
    "    var groupCode by rememberSaveable { mutableStateOf(shiftWorkSettings.groupCode) }\n",
)

date_text = '''        Text(
            stringResource(
                if (isFirstSetup) Res.string.shift_work_starting_date
                else Res.string.shift_work_starting_date_edit,
                formatDate(startingDate on mainCalendar),
            ),
            modifier = Modifier.padding(horizontal = 24.dp),
        )
'''
selector = date_text + '''        Row(
            Modifier
                .fillMaxWidth()
                .padding(horizontal = 12.dp),
            verticalAlignment = Alignment.CenterVertically,
        ) {
            Text("گروه:")
            Spacer(Modifier.width(4.dp))
            listOf("A", "B", "C", "D").forEach { group ->
                TextButton(
                    onClick = {
                        if (groupCode == null && shiftWorkSettings.groupCode == null) {
                            startingDate = Jdn(Calendar.SHAMSI, 1405, 9, 16)
                        }
                        groupCode = group
                    },
                ) { Text(if (groupCode == group) "✓ $group" else group) }
            }
            if (groupCode != null) {
                TextButton(onClick = { groupCode = null }) { Text("دستی") }
            }
        }
'''
dialog_replace(date_text, selector)

start_marker = '''        Row(
            Modifier
                .fillMaxWidth()
                .toggleable(recurs, role = Role.Checkbox) { recurs = it }'''
start = dialog.find(start_marker)
if start < 0:
    raise SystemExit("Could not locate the manual shift settings block")
end_marker = "            ScrollShadow(lazyListState)\n        }"
end = dialog.find(end_marker, start)
if end < 0:
    raise SystemExit("Could not locate the end of the manual shift settings block")
end += len(end_marker)
manual_block = dialog[start:end]
indented_manual = "\n".join(("    " + line if line else line) for line in manual_block.splitlines())
wrapped = '''        if (groupCode == null) {
''' + indented_manual + '''
        } else {
            Text(
                "1 = روزکار   2 = شب‌کار   R = استراحت",
                modifier = Modifier.padding(horizontal = 24.dp, vertical = 12.dp),
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            Text(
                "چرخه چهارگروهی ۱۲ ساعته: ۱، ۲، R، R",
                modifier = Modifier.padding(horizontal = 24.dp),
                color = MaterialTheme.colorScheme.onSurfaceVariant,
            )
            TextButton(
                onClick = {
                    startingDate = selectedJdn
                    isFirstSetup = true
                },
                modifier = Modifier.fillMaxWidth(),
            ) { Text("تعیین تاریخ انتخاب‌شده به‌عنوان تاریخ مبنا") }
        }'''
dialog = dialog[:start] + wrapped + dialog[end:]

old_save = '''                        val result = shiftWorks.filter { it.length != 0 }.joinToString(",") {
                            "${it.type.replace("=", "").replace(",", "")=${it.length"
                        }
                        if (result.isEmpty()) remove(PREF_SHIFT_WORK_STARTING_JDN)
                        else putJdn(PREF_SHIFT_WORK_STARTING_JDN, startingDate)
                        putString(PREF_SHIFT_WORK_SETTING, result)
                        putBoolean(PREF_SHIFT_WORK_RECURS, recurs)'''
# Match the upstream Kotlin string using a stable prefix/suffix instead of interpolating it here.
old_save_start = '                        val result = shiftWorks.filter { it.length != 0 }.joinToString(",") {'
old_save_end = '                        putBoolean(PREF_SHIFT_WORK_RECURS, recurs)'
save_start = dialog.find(old_save_start)
save_end = dialog.find(old_save_end, save_start)
if save_start < 0 or save_end < 0:
    raise SystemExit("Could not locate save logic")
save_end += len(old_save_end)
old_save_block = dialog[save_start:save_end]
new_save_block = '''                        if (groupCode != null) {
                            putString(PREF_SHIFT_WORK_GROUP, groupCode)
                            putJdn(PREF_SHIFT_WORK_STARTING_JDN, startingDate)
                            putString(PREF_SHIFT_WORK_SETTING, "d=1,n=1,r=2")
                            putBoolean(PREF_SHIFT_WORK_RECURS, true)
                        } else {
                            remove(PREF_SHIFT_WORK_GROUP)
''' + old_save_block + '''
                        }'''
dialog = dialog[:save_start] + new_save_block + dialog[save_end:]

(root / dialog_path).write_text(dialog, encoding="utf-8")

print("Applied 12-hour four-team shift support:")
print("- independent per-device A/B/C/D selection")
print("- 16 Azar 1405 anchor with A on day shift")
print("- 1/2/R cycle with the roster phases for all four groups")
print("- date-cell labels such as A1, A2, AR")
print("- original manual shift editor retained")
