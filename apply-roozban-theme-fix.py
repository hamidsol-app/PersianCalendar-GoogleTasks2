from pathlib import Path
import re
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")

def edit(path, old, new, label):
    p = root / path
    s = p.read_text(encoding="utf-8")
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{path}: {label}: expected one match, got {n}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")

fa = "shared/src/androidMain/res/values-fa/strings.xml"
en = "shared/src/androidMain/res/values/strings.xml"
theme = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/theme/Theme.kt"
app_theme = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/theme/AppTheme.kt"
global_kt = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/global/Global.kt"
main = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/MainActivity.kt"
calendar = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/CalendarScreen.kt"
app = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/App.kt"

# Restore the original aqua theme label and add a separate gradient theme label.
for path, label, new in [
    (fa, '<string name="theme_aqua">گرادیان آبی فیروزه</string>', '<string name="theme_aqua">فیروزه‌ای روزبان</string>\n    <string name="theme_gradient">گرادیان آبی فیروزه</string>'),
    (en, '<string name="theme_aqua">Turquoise Blue Gradient</string>', '<string name="theme_aqua">Roozban Teal</string>\n    <string name="theme_gradient">Turquoise Blue Gradient</string>'),
]:
    p = root / path
    s = p.read_text(encoding="utf-8")
    if 'name="theme_gradient"' not in s:
        if label not in s:
            raise SystemExit(f"{path}: theme resource insertion point missing")
        p.write_text(s.replace(label, new, 1), encoding="utf-8")

edit(theme,
    'import com.byagowi.persiancalendar.shared.generated.resources.theme_light\n',
    'import com.byagowi.persiancalendar.shared.generated.resources.theme_light\nimport com.byagowi.persiancalendar.shared.generated.resources.theme_gradient\n',
    "theme resource import")
edit(theme,
    '    AQUA("BlueTheme"/*legacy*/, Res.string.theme_aqua, lackDynamicColors = true),\n    DARK("DarkTheme", Res.string.theme_dark, isDark = true),',
    '    AQUA("BlueTheme"/*legacy*/, Res.string.theme_aqua, lackDynamicColors = true),\n    GRADIENT("GradientTheme", Res.string.theme_gradient, lackDynamicColors = true),\n    DARK("DarkTheme", Res.string.theme_dark, isDark = true),',
    "separate gradient enum")

# Fresh installs use the new preset; existing user-selected theme preferences remain intact.
p = root / global_kt
s = p.read_text(encoding="utf-8")
s2, n = re.subn(r'(systemLightTheme_\.value = run \{.*?\} \?: )Theme\.AQUA', r'\1Theme.GRADIENT', s, count=1, flags=re.S)
if n != 1:
    raise SystemExit("Global.kt: could not set fresh-install light theme to GRADIENT")
p.write_text(s2, encoding="utf-8")

# Revert all accidental modifications to the legacy aqua palette and give the new theme its own colors.
p = root / app_theme
s = p.read_text(encoding="utf-8")
s = s.replace('Theme.AQUA -> Color.Transparent', 'Theme.AQUA -> Color(0xFF1A237E)')
s = s.replace('Theme.AQUA -> Color(0xFF16877A)', 'Theme.AQUA -> Color(0xFF00838F)')
s = s.replace('Theme.AQUA -> Color(0xFF063B38)', 'Theme.AQUA -> Color(0xFF1A237E)')
# Undo the global color-scheme override that made content white even on white surfaces.
s2, n = re.subn(r'    val brandedColorScheme = if \(theme == Theme\.AQUA\) colorScheme\.copy\(.*?\n    return brandedColorScheme\.copy\(', '    return colorScheme.copy(', s, count=1, flags=re.S)
if n:
    s = s2
# Solid background color for gradient preset; aqua remains the original deep blue.
s = s.replace('        Theme.AQUA -> Color(0xFF1A237E)\n        Theme.MODERN', '        Theme.AQUA -> Color(0xFF1A237E)\n        Theme.GRADIENT -> Color.Transparent\n        Theme.MODERN', 1)
s = s.replace('            Theme.AQUA -> Color(0xFF00838F)\n', '            Theme.AQUA -> Color(0xFF00838F)\n            Theme.GRADIENT -> Color(0xFF00C6FF)\n', 1)
s = s.replace('            Theme.AQUA -> Color(0xFF1A237E)\n', '            Theme.AQUA -> Color(0xFF1A237E)\n            Theme.GRADIENT -> Color(0xFF8E2DE2)\n', 1)
# Holiday, appointment, translucent date discs and selected-day outline.
s = s.replace('            Theme.AQUA -> Color(0xFF74BBEF)\n', '            Theme.AQUA -> Color(0xFF74BBEF)\n            Theme.GRADIENT -> Color(0xFFFFE66D)\n', 1)
s = s.replace('        Theme.AQUA -> Color(0xFFFF8A65)\n', '        Theme.AQUA -> Color(0xFFFF8A65)\n        Theme.GRADIENT -> Color(0xFFFFE66D)\n', 1)
s = s.replace('        Theme.AQUA -> .15f\n', '        Theme.AQUA -> .15f\n        Theme.GRADIENT -> .15f\n', 1)
# Give date circles a subtle frosted-glass fill on the gradient theme.
s = s.replace(
    '    val holidaysFillColor = colorHolidays.copy(\\n        alpha = if (isHighTextContrastEnabled) .2f else holidayCircleAlpha,\\n    )',
    '    val holidaysFillColor = if (theme == Theme.GRADIENT) Color.White.copy(alpha = .15f) else colorHolidays.copy(\\n        alpha = if (isHighTextContrastEnabled) .2f else holidayCircleAlpha,\\n    )',
    1,
)
s = s.replace(
    '    val indicatorFillColor =\\n        LocalContentColor.current.copy(alpha = if (theme.isDark == true) AppBlendAlpha else 1f)',
    '    val indicatorFillColor = if (theme == Theme.GRADIENT) Color.White.copy(alpha = .15f)\\n'
    '        else LocalContentColor.current.copy(alpha = if (theme.isDark == true) AppBlendAlpha else 1f)',
    1,
)
s = s.replace('        Theme.AQUA -> Color(0xFFFF7043)\n', '        Theme.AQUA -> Color(0xFFFF7043)\n        Theme.GRADIENT -> Color.White\n', 1)
p.write_text(s, encoding="utf-8")

# Remove the root-level white content override. AppTheme owns the gradient and surfaces keep their own foregrounds.
p = root / main
s = p.read_text(encoding="utf-8")
for line in [
    'import androidx.compose.material3.LocalContentColor\n',
    'import androidx.compose.foundation.background\n',
    'import androidx.compose.foundation.layout.Box\n',
    'import androidx.compose.foundation.layout.fillMaxSize\n',
    'import androidx.compose.runtime.CompositionLocalProvider\n',
    'import androidx.compose.ui.Modifier\n',
    'import androidx.compose.ui.graphics.Brush\n',
    'import androidx.compose.ui.graphics.Color as ComposeColor\n',
]:
    s = s.replace(line, '')
block = '''                Box(
                    Modifier.fillMaxSize().background(
                        Brush.horizontalGradient(
                            listOf(ComposeColor(0xFF00C6FF), ComposeColor(0xFF8E2DE2)),
                        ),
                    ),
                ) {
                    CompositionLocalProvider(LocalContentColor provides ComposeColor.White) {
                        App(intent?.action, initialJdn, newIntentCount.intValue, ::finish)
                    }
                }'''
if block in s:
    s = s.replace(block, '                App(intent?.action, initialJdn, newIntentCount.intValue, ::finish)', 1)
else:
    block2 = '''                Box(
                    Modifier.fillMaxSize().background(
                        Brush.horizontalGradient(
                            listOf(Color(0xFF00C6FF), Color(0xFF8E2DE2)),
                        ),
                    ),
                ) {
                    CompositionLocalProvider(LocalContentColor provides Color.White) {
                        App(intent?.action, initialJdn, newIntentCount.intValue, ::finish)
                    }
                }'''
    if block2 not in s:
        raise SystemExit("MainActivity.kt: gradient wrapper not found")
    s = s.replace(block2, '                App(intent?.action, initialJdn, newIntentCount.intValue, ::finish)', 1)
p.write_text(s, encoding="utf-8")

# Restore the app bar's theme-aware colors (already transparent in the upstream implementation).
p = root / calendar
s = p.read_text(encoding="utf-8")
s = s.replace('import androidx.compose.material3.TopAppBarDefaults\n', '')
s = s.replace('import com.byagowi.persiancalendar.ui.theme.appTopAppBarColors\n', 'import com.byagowi.persiancalendar.ui.theme.appTopAppBarColors\n') if 'appTopAppBarColors' not in s else s
custom = '''        colors = TopAppBarDefaults.topAppBarColors(
            containerColor = Color.Transparent,
            scrolledContainerColor = Color.Transparent,
            titleContentColor = Color.White,
            navigationIconContentColor = Color.White,
            actionIconContentColor = Color.White,
        ),'''
if custom in s:
    s = s.replace(custom, '        colors = appTopAppBarColors(),', 1)
    if 'import com.byagowi.persiancalendar.ui.theme.appTopAppBarColors' not in s:
        anchor = 'import androidx.compose.material3.TopAppBar\n'
        if anchor not in s:
            raise SystemExit("CalendarScreen.kt: app bar import anchor missing")
        s = s.replace(anchor, anchor + 'import com.byagowi.persiancalendar.ui.theme.appTopAppBarColors\n', 1)
p.write_text(s, encoding="utf-8")

# Correct the exact public-facing initials.
p = root / app
s = p.read_text(encoding="utf-8").replace("H. S.A.", "H  S  A").replace("H. S. A.", "H  S  A")
p.write_text(s, encoding="utf-8")

print("Restored the original aqua preset; added a distinct gradient preset; fixed contrast and calendar markers.")
