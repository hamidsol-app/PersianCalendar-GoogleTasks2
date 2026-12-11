from pathlib import Path
import base64
import re
import shutil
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


def write_new(relative_path: str, content: str) -> None:
    path = root / relative_path
    if path.exists():
        raise SystemExit(f"{relative_path}: refusing to overwrite an existing file")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


FA_STRINGS = "shared/src/androidMain/res/values-fa/strings.xml"
EN_STRINGS = "shared/src/androidMain/res/values/strings.xml"
GLOBAL = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/global/Global.kt"
APP_THEME = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/theme/AppTheme.kt"
APP = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/App.kt"
MAIN = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/MainActivity.kt"
STYLES = "PersianCalendar/src/main/res/values/styles.xml"
ABOUT = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/about/AboutScreen.kt"
ICON = "PersianCalendar/src/main/res/mipmap-anydpi-v26/ic_launcher.xml"
ICON_ROUND = "PersianCalendar/src/main/res/mipmap-anydpi-v26/ic_launcher_round.xml"
THEMED_ICON = "PersianCalendar/src/main/res/drawable/ic_launcher_themed.xml"
SPLASH_SCREEN = "PersianCalendar/src/main/res/drawable/splash_screen.xml"
LOGO_DIR = Path(__file__).resolve().parent / "assets"
LOGO_DEST = "PersianCalendar/src/main/res/drawable-nodpi/ic_roozban_logo.webp"

# Decode the source artwork assembled from versioned base64 chunks in this repository.
logo_parts = [
    LOGO_DIR / "roozban-logo.webp.b64.part1",
    LOGO_DIR / "roozban-logo.webp.b64.part2",
    LOGO_DIR / "roozban-logo.webp.b64.part3",
]
try:
    encoded_logo = "".join(part.read_text(encoding="ascii").strip() for part in logo_parts)
    logo_bytes = base64.b64decode(encoded_logo, validate=True)
except (OSError, ValueError) as error:
    raise SystemExit(f"Could not read or decode the Roozban logo: {error}") from error

logo_destination = root / LOGO_DEST
logo_destination.parent.mkdir(parents=True, exist_ok=True)
logo_destination.write_bytes(logo_bytes)

# Remove upstream density-specific launcher artwork to prevent it overriding the new icon.
for density in ("mdpi", "hdpi", "xhdpi", "xxhdpi", "xxxhdpi"):
    density_dir = root / "PersianCalendar/src/main/res" / f"mipmap-{density}"
    for icon_name in ("ic_launcher.webp", "ic_launcher_round.webp", "ic_launcher_foreground.webp"):
        old_icon = density_dir / icon_name
        if old_icon.exists():
            old_icon.unlink()

# Legacy Android uses density-independent launcher resources.
legacy_icons = root / "PersianCalendar/src/main/res/mipmap-nodpi"
legacy_icons.mkdir(parents=True, exist_ok=True)
for icon_name in ("ic_launcher.webp", "ic_launcher_round.webp", "ic_launcher_foreground.webp"):
    (legacy_icons / icon_name).write_bytes(logo_bytes)

# Store/listing artwork uses the same master image.
(root / "PersianCalendar/src/main/ic_launcher-web.webp").write_bytes(logo_bytes)

# Distinct Roozban identity. Original project attribution and developer credits are preserved.
def replace_xml_string(relative_path: str, name: str, new_value: str) -> None:
    path = root / relative_path
    source = path.read_text(encoding="utf-8")
    pattern = rf'(<string\s+name="{re.escape(name)}">).*?(</string>)'
    updated, count = re.subn(
        pattern,
        lambda match: match.group(1) + new_value + match.group(2),
        source,
        count=1,
        flags=re.DOTALL,
    )
    if count != 1:
        raise SystemExit(f"{relative_path}: expected one string resource named {name}, found {count}")
    path.write_text(updated, encoding="utf-8")


for name, value in [
    ("app_name", "روزبان"),
    ("widget_name", "روزبان"),
    ("widget_mini_name", "روزبان (کوچک)"),
    ("widget_age_name", "روزبان (سن)"),
    ("theme_aqua", "گرادیان آبی فیروزه"),
]:
    replace_xml_string(FA_STRINGS, name, value)

for name, value in [
    ("app_name", "Roozban"),
    ("widget_name", "Roozban"),
    ("widget_mini_name", "Roozban (mini)"),
    ("widget_age_name", "Roozban (age)"),
    ("theme_aqua", "Turquoise Blue Gradient"),
]:
    replace_xml_string(EN_STRINGS, name, value)

replace_once(
    GLOBAL,
    '    systemLightTheme_.value = run {\n'
    '        val key = preferences.getString(PREF_SYSTEM_LIGHT_THEME, null)\n'
    '        Theme.entries.find { it.key == key }.takeIf { it != Theme.SYSTEM_DEFAULT }\n'
    '    } ?: Theme.LIGHT\n',
    '    systemLightTheme_.value = run {\n'
    '        val key = preferences.getString(PREF_SYSTEM_LIGHT_THEME, null)\n'
    '        Theme.entries.find { it.key == key }.takeIf { it != Theme.SYSTEM_DEFAULT }\n'
    '    } ?: Theme.AQUA\n',
)

replace_once(
    APP_THEME,
    '        Theme.BLACK -> Color.Black\n'
    '        Theme.AQUA -> Color(0xFF1A237E)\n'
    '        Theme.MODERN -> Color(0xFFFAFAFA)\n',
    '        Theme.BLACK -> Color.Black\n'
    '        Theme.AQUA -> Color.Transparent\n'
    '        Theme.MODERN -> Color(0xFFFAFAFA)\n',
)
replace_once(
    APP_THEME,
    '            Theme.AQUA -> Color(0xFF00838F)\n',
    '            Theme.AQUA -> Color(0xFF16877A)\n',
)
replace_once(
    APP_THEME,
    '            Theme.AQUA -> Color(0xFF1A237E)\n',
    '            Theme.AQUA -> Color(0xFF063B38)\n',
)
replace_once(
    APP_THEME,
    '    return colorScheme.copy(\n        background = backgroundColor,\n',
    '    val brandedColorScheme = if (theme == Theme.AQUA) colorScheme.copy(\n'
    '        primary = Color.White,\n'
    '        onPrimary = Color(0xFF35205F),\n'
    '        primaryContainer = Color.White.copy(alpha = 0.24f),\n'
    '        onPrimaryContainer = Color.White,\n'
    '        secondary = Color(0xFFFFE082),\n'
    '        onSecondary = Color(0xFF35205F),\n'
    '        secondaryContainer = Color.White.copy(alpha = 0.18f),\n'
    '        onSecondaryContainer = Color.White,\n'
    '        tertiary = Color(0xFFB8F3FF),\n'
    '        onTertiary = Color(0xFF152A52),\n'
    '        onSurface = Color(0xFF202124),\n'
    '        onSurfaceVariant = Color(0xFF50545A),\n'
    '        onBackground = Color.White,\n'
    '    ) else colorScheme\n'
    '    return brandedColorScheme.copy(\n'
    '        background = backgroundColor,\n',
)

replace_once(
    APP,
    'import androidx.compose.foundation.layout.padding\n',
    'import androidx.compose.foundation.layout.padding\n'
    'import androidx.compose.foundation.layout.size\n',
)
replace_once(
    APP,
    'import androidx.compose.ui.unit.dp\n',
    'import androidx.compose.ui.unit.dp\n'
    'import androidx.compose.ui.res.painterResource\n',
)
replace_once(
    APP,
    'import com.byagowi.persiancalendar.PREF_ATHAN_ALARM\n',
    'import com.byagowi.persiancalendar.R\n'
    'import com.byagowi.persiancalendar.PREF_ATHAN_ALARM\n',
)
replace_once(
    APP,
    'import androidx.compose.foundation.layout.Column\n',
    'import androidx.compose.foundation.layout.Column\n'
    'import androidx.compose.foundation.layout.Row\n',
)
replace_once(
    APP,
    'import androidx.compose.foundation.layout.padding\n',
    'import androidx.compose.foundation.layout.padding\n'
    'import androidx.compose.foundation.layout.height\n',
)
replace_once(
    APP,
    'import androidx.compose.ui.unit.dp\n',
    'import androidx.compose.ui.unit.dp\n'
    'import androidx.compose.ui.text.font.FontWeight\n',
)
replace_once(
    APP,
    '            ) {\n'
    '                Box(\n'
    '                    Modifier\n'
    '                        .semantics(mergeDescendants = true) { this.hideFromAccessibility() }\n',
    '            ) {\n'
    '                Column(\n'
    '                    Modifier.fillMaxWidth().padding(horizontal = 20.dp, vertical = 14.dp),\n'
    '                ) {\n'
    '                    Image(\n'
    '                        painter = painterResource(R.drawable.ic_roozban_logo),\n'
    '                        contentDescription = "لوگوی روزبان",\n'
    '                        modifier = Modifier.size(72.dp),\n'
    '                        contentScale = ContentScale.Fit,\n'
    '                    )\n'
    '                    Text(\n'
    '                        "روزبان",\n'
    '                        style = MaterialTheme.typography.titleLarge,\n'
    '                        fontWeight = FontWeight.Bold,\n'
    '                        color = MaterialTheme.colorScheme.onSurface,\n'
    '                    )\n'
    '                    Text(\n'
    '                        "H  S  A",\n'
    '                        style = MaterialTheme.typography.bodySmall,\n'
    '                        color = MaterialTheme.colorScheme.onSurfaceVariant,\n'
    '                    )\n'
    '                }\n'
    '                Box(\n'
    '                    Modifier\n'
    '                        .height(48.dp)\n'
    '                        .semantics(mergeDescendants = true) { this.hideFromAccessibility() }\n',
)
replace_once(
    APP,
    '                    NavigationRailSeasonsPager(now)\n',
    '',
)

foreground = '''<?xml version="1.0" encoding="utf-8"?>
<bitmap xmlns:android="http://schemas.android.com/apk/res/android"
    android:src="@drawable/ic_roozban_logo"
    android:gravity="center" />
'''
write_new("PersianCalendar/src/main/res/drawable/ic_roozban_foreground.xml", foreground)
write_new(
    "PersianCalendar/src/main/res/values/roozban_colors.xml",
    '''<?xml version="1.0" encoding="utf-8"?>
<resources>
    <color name="roozban_launcher_background">#083B94</color>
</resources>
''',
)

for icon_path in (ICON, ICON_ROUND):
    replace_once(
        icon_path,
        '<background android:drawable="@color/ic_launcher_background" />\n'
        '    <foreground android:drawable="@mipmap/ic_launcher_foreground" />',
        '<background android:drawable="@color/roozban_launcher_background" />\n'
        '    <foreground android:drawable="@drawable/ic_roozban_foreground" />',
    )

themed = '''<?xml version="1.0" encoding="utf-8"?>
<vector xmlns:android="http://schemas.android.com/apk/res/android"
    android:width="108dp"
    android:height="108dp"
    android:viewportWidth="108"
    android:viewportHeight="108">
    <path
        android:fillColor="@android:color/white"
        android:pathData="M25,29 L83,29 L83,82 L25,82 Z" />
    <path
        android:fillColor="@android:color/white"
        android:pathData="M34,18 L40,18 L40,36 L34,36 Z M68,18 L74,18 L74,36 L68,36 Z" />
    <path
        android:fillColor="@android:color/white"
        android:pathData="M33,51 L43,51 L43,61 L33,61 Z M49,51 L59,51 L59,61 L49,61 Z M65,51 L75,51 L75,61 L65,61 Z M33,67 L43,67 L43,77 L33,77 Z M49,67 L59,67 L59,77 L49,77 Z M65,67 L75,67 L75,77 L65,77 Z" />
</vector>
'''
(root / THEMED_ICON).write_text(themed, encoding="utf-8")

replace_once(
    ABOUT,
    '        AnimatedVisibility(showMore) { Developers() }\n',
    '        AnimatedVisibility(showMore) { Developers() }\n'
    '        AnimatedVisibility(showMore) { RoozbanProjectDetails() }\n',
)

replace_once(
    ABOUT,
    '@Composable\nprivate fun HelpItems() {\n',
    '''@Composable
private fun RoozbanProjectDetails() {
    val uriHandler = LocalUriHandler.current
    Column(Modifier.padding(horizontal = 24.dp, vertical = 12.dp)) {
        Text(
            "روزبان (Roozban)",
            style = MaterialTheme.typography.bodyLarge,
            fontWeight = FontWeight.Bold,
        )
        Text(
            "یک نسخهٔ مستقل و تغییر‌یافته بر پایهٔ پروژهٔ متن‌باز Persian Calendar است. " +
                "حقوق و اعتبار سازندگان اصلی در بخش توسعه‌دهندگان حفظ شده است.",
            style = MaterialTheme.typography.bodySmall,
        )
        Text(
            "برند و پشتیبانی تغییرات اختصاصی روزبان: HSA",
            style = MaterialTheme.typography.bodySmall,
        )
        TextButton(onClick = {
            runCatching { uriHandler.openUri("mailto:66hamid@gmail.com") }
        }) {
            Text("پشتیبانی روزبان: 66hamid@gmail.com")
        }
        TextButton(onClick = {
            runCatching { uriHandler.openUri("https://rooz-ban.ir/") }
        }) {
            Text("وب‌سایت روزبان: rooz-ban.ir")
        }
    }
}

@Composable
private fun HelpItems() {
''',
)

replace_once(
    ABOUT,
    'import androidx.compose.ui.platform.LocalUriHandler\n',
    'import androidx.compose.ui.platform.LocalUriHandler\n'
    'import androidx.compose.ui.res.painterResource\n',
)
replace_once(
    ABOUT,
    '    var logoAnimationAtEnd by remember { mutableStateOf(false) }\n',
    '',
)
replace_once(
    ABOUT,
    '    LaunchedEffect(Unit) { logoAnimationAtEnd = !logoAnimationAtEnd }\n',
    '',
)
replace_once(
    ABOUT,
    '                    logoAnimationAtEnd = !logoAnimationAtEnd\n',
    '',
)
replace_once(
    ABOUT,
    '                val image =\n'
    '                    AnimatedImageVector.animatedVectorResource(R.drawable.splash_icon_animation)\n'
    '                Image(\n'
    '                    modifier = Modifier\n'
    '                        .graphicsLayer { renderEffect = logoEffect }\n'
    '                        .fillMaxSize(),\n'
    '                    painter = rememberAnimatedVectorPainter(image, logoAnimationAtEnd),\n'
    '                    contentDescription = stringResource(Res.string.app_name),\n'
    '                    contentScale = ContentScale.Fit,\n'
    '                )',
    '                Image(\n'
    '                    modifier = Modifier\n'
    '                        .graphicsLayer { renderEffect = logoEffect }\n'
    '                        .fillMaxSize(),\n'
    '                    painter = painterResource(R.drawable.ic_roozban_logo),\n'
    '                    contentDescription = stringResource(Res.string.app_name),\n'
    '                    contentScale = ContentScale.Fit,\n'
    '                )',
)

replace_once(
    STYLES,
    '        <item name="android:windowSplashScreenAnimatedIcon" tools:targetApi="s">\n'
    '            @drawable/splash_icon_animation\n'
    '        </item>\n',
    '        <item name="android:windowSplashScreenBackground" tools:targetApi="s">#083B94</item>\n'
    '        <item name="android:windowSplashScreenAnimatedIcon" tools:targetApi="s">\n'
    '            @drawable/ic_roozban_logo\n'
    '        </item>\n',
)

replace_once(
    SPLASH_SCREEN,
    'android:drawable="@drawable/splash_icon"',
    'android:drawable="@drawable/ic_roozban_logo"',
)



replace_once(
    MAIN,
    'import androidx.compose.material3.MaterialTheme\n',
    'import androidx.compose.material3.MaterialTheme\n'
    'import androidx.compose.material3.LocalContentColor\n'
    'import androidx.compose.foundation.background\n'
    'import androidx.compose.foundation.layout.Box\n'
    'import androidx.compose.foundation.layout.fillMaxSize\n'
    'import androidx.compose.runtime.CompositionLocalProvider\n'
    'import androidx.compose.ui.Modifier\n'
    'import androidx.compose.ui.graphics.Brush\n'
    'import androidx.compose.ui.graphics.Color as ComposeColor\n',
)
replace_once(
    MAIN,
    '                App(intent?.action, initialJdn, newIntentCount.intValue, ::finish)\n',
    '                Box(\n'
    '                    Modifier.fillMaxSize().background(\n'
    '                        Brush.horizontalGradient(\n'
    '                            listOf(ComposeColor(0xFF00C6FF), ComposeColor(0xFF8E2DE2)),\n'
    '                        ),\n'
    '                    ),\n'
    '                ) {\n'
    '                    CompositionLocalProvider(LocalContentColor provides ComposeColor.White) {\n'
    '                        App(intent?.action, initialJdn, newIntentCount.intValue, ::finish)\n'
    '                    }\n'
    '                }\n',
)


CALENDAR = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/ui/calendar/CalendarScreen.kt"
replace_once(
    CALENDAR,
    'import androidx.compose.material3.TopAppBar\n',
    'import androidx.compose.material3.TopAppBar\n'
    'import androidx.compose.material3.TopAppBarDefaults\n',
)
replace_once(
    CALENDAR,
    'import com.byagowi.persiancalendar.ui.theme.appTopAppBarColors\n',
    '',
)
replace_once(
    CALENDAR,
    '        colors = appTopAppBarColors(),\n',
    '        colors = TopAppBarDefaults.topAppBarColors(\n'
    '            containerColor = Color.Transparent,\n'
    '            scrolledContainerColor = Color.Transparent,\n'
    '            titleContentColor = Color.White,\n'
    '            navigationIconContentColor = Color.White,\n'
    '            actionIconContentColor = Color.White,\n'
    '        ),\n',
)

print("Applied Roozban brand identity:")
print("- Persian and English app/widget names")
print("- teal and warm-gold palette; teal as the fresh-install light theme")
print("- adaptive app icon and themed monochrome icon")
print("- navigation-rail wordmark and tagline")
print("- original developer credits and upstream maintainer contact are preserved")
print("- Roozban/HSA support contact is shown separately")
