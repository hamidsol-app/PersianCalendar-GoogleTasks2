from pathlib import Path
import sys

root = Path(sys.argv[1] if len(sys.argv) > 1 else "upstream")

def replace_once(path, old, new):
    p = root / path
    s = p.read_text(encoding="utf-8")
    n = s.count(old)
    if n != 1:
        raise SystemExit(f"{path}: expected one anchor, found {n}: {old[:90]!r}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")

# A dedicated 1x1 widget; it reuses the app's configured four-team roster.
# Its unique launcher label prevents confusion with the original date-only widget.
widget_provider = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/WidgetProviders.kt"
replace_once(
    widget_provider,
    "class Widget1x1 : WidgetProvider()\n",
    "class Widget1x1 : WidgetProvider()\nclass WidgetShiftDay : WidgetProvider()\n",
)

update_utils = "PersianCalendar/src/main/kotlin/com/byagowi/persiancalendar/utils/UpdateUtils.kt"
replace_once(
    update_utils,
    "import com.byagowi.persiancalendar.Widget1x1\n",
    "import com.byagowi.persiancalendar.Widget1x1\nimport com.byagowi.persiancalendar.WidgetShiftDay\n",
)
replace_once(
    update_utils,
    "        updateFromRemoteViews<Widget1x1>(context, now) { size, widgetId ->\n"
    "            create1x1RemoteViews(context, size, date, preferences, widgetId)\n"
    "        }\n",
    "        updateFromRemoteViews<Widget1x1>(context, now) { size, widgetId ->\n"
    "            create1x1RemoteViews(context, size, date, preferences, widgetId)\n"
    "        }\n"
    "        updateFromRemoteViews<WidgetShiftDay>(context, now) { size, widgetId ->\n"
    "            createShiftDayRemoteViews(context, size, jdn, date, widgetId)\n"
    "        }\n",
)
anchor = "fun create1x1RemoteViews(\n"
func = '''fun createShiftDayRemoteViews(
    context: Context,
    size: DpSize?,
    jdn: Jdn,
    date: AbstractDate,
    widgetId: Int,
): RemoteViews {
    val remoteViews = RemoteViews(context.packageName, R.layout.widget_shift_day)
    remoteViews.setRoundBackground(
        context.resources, R.id.widget_shift_day_background, size,
    )
    remoteViews.setDirection(R.id.widget_shift_day_root, context.resources)
    remoteViews.setupForegroundTextColors(
        R.id.shift_day_number, R.id.shift_day_month, R.id.shift_day_group,
    )
    if (prefersWidgetsDynamicColors) remoteViews.setColor(
        R.id.shift_day_number, "setTextColor", R.color.widget_accent,
    )
    remoteViews.setTextViewText(R.id.shift_day_number, numeral.format(date.dayOfMonth))
    remoteViews.setTextViewText(R.id.shift_day_month, date.monthName)
    // Show the team assigned to the DAY shift on this date, regardless of
    // the handset owner's personal team setting. The known reference is
    // 16 Azar 1405 = team A; daily sequence is A, D, B, C.
    val preferences = context.preferences
    val anchorJdn = preferences.getJdnOrNull(PREF_SHIFT_GROUP_ANCHOR_JDN) ?: jdn
    val anchorDayGroup = preferences.getString(PREF_SHIFT_GROUP_DAY_GROUP, "A")
        ?.takeIf { it in setOf("A", "B", "C", "D") } ?: "A"
    val dayCycle = listOf("A", "D", "B", "C")
    val anchorIndex = dayCycle.indexOf(anchorDayGroup).coerceAtLeast(0)
    val dayOffset = ((jdn - anchorJdn) % 4 + 4) % 4
    val group = dayCycle[(anchorIndex + dayOffset) % dayCycle.size]
    // Keep the shift letter as a separate, small TextView. SubscriptSpan
    // clips badly in launcher RemoteViews because its baseline exceeds the
    // measured TextView bounds.
    remoteViews.setTextViewText(R.id.shift_day_group, group)
    remoteViews.setViewVisibility(R.id.shift_day_group, View.VISIBLE)
    remoteViews.setTextViewTextSizeDp(R.id.shift_day_number, 38f)
    remoteViews.setTextViewTextSizeDp(R.id.shift_day_month, 15f)
    remoteViews.setTextViewTextSizeDp(R.id.shift_day_group, 12f)
    remoteViews.setOnClickPendingIntent(
        R.id.widget_shift_day_root, context.launchAppPendingIntent(),
    )
    return remoteViews
}

'''
replace_once(update_utils, anchor, func + anchor)

manifest = "PersianCalendar/src/main/AndroidManifest.xml"
receiver = '''        <receiver
            android:name=".WidgetShiftDay"
            android:exported="false"
            android:icon="@mipmap/ic_launcher"
            android:label="تاریخ و شیفت">
            <intent-filter>
                <action android:name="android.appwidget.action.APPWIDGET_UPDATE" />
            </intent-filter>
            <meta-data
                android:name="android.appwidget.provider"
                android:resource="@xml/persiancalendar_provider_shift_day" />
        </receiver>

'''
replace_once(
    manifest,
    '        <receiver\n            android:name=".Widget1x1"\n',
    receiver + '        <receiver\n            android:name=".Widget1x1"\n',
)

layout = '''<?xml version="1.0" encoding="utf-8"?>
<FrameLayout xmlns:android="http://schemas.android.com/apk/res/android"
    android:id="@+id/widget_shift_day_root"
    android:layout_width="match_parent"
    android:layout_height="match_parent">

    <ImageView
        android:id="@+id/widget_shift_day_background"
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:foreground="@drawable/widget_root_click_ripple_effect"
        android:importantForAccessibility="no"
        android:scaleType="fitXY" />

    <LinearLayout
        android:layout_width="match_parent"
        android:layout_height="match_parent"
        android:gravity="center"
        android:orientation="vertical">

        <LinearLayout
            android:layout_width="wrap_content"
            android:layout_height="wrap_content"
            android:gravity="bottom|center_horizontal"
            android:orientation="horizontal">

            <TextView
                android:id="@+id/shift_day_number"
                style="@style/WidgetTextStyle"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:gravity="center"
                android:maxLines="1" />

            <TextView
                android:id="@+id/shift_day_group"
                style="@style/WidgetTextStyle"
                android:layout_width="wrap_content"
                android:layout_height="wrap_content"
                android:layout_gravity="bottom"
                android:paddingBottom="4dp"
                android:gravity="center"
                android:maxLines="1" />
        </LinearLayout>

        <TextView
            android:id="@+id/shift_day_month"
            style="@style/WidgetTextStyle"
            android:layout_width="match_parent"
            android:layout_height="wrap_content"
            android:gravity="center"
            android:maxLines="1" />
    </LinearLayout>
</FrameLayout>
'''
provider = '''<?xml version="1.0" encoding="utf-8"?>
<appwidget-provider xmlns:android="http://schemas.android.com/apk/res/android"
    android:initialLayout="@layout/widget_shift_day"
    android:minWidth="40dp"
    android:minHeight="40dp"
    android:resizeMode="horizontal|vertical"
    android:targetCellWidth="1"
    android:targetCellHeight="1"
    android:updatePeriodMillis="600000"
    android:widgetCategory="home_screen"
    android:configure="com.byagowi.persiancalendar.ui.settings.widgetnotification.Widget1x1ConfigurationActivity"
    android:widgetFeatures="reconfigurable|configuration_optional" />
'''
(root / "PersianCalendar/src/main/res/layout/widget_shift_day.xml").write_text(layout, encoding="utf-8")
(root / "PersianCalendar/src/main/res/xml/persiancalendar_provider_shift_day.xml").write_text(provider, encoding="utf-8")
print("Dedicated shift-day widget patch applied.")
