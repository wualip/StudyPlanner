from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = main.read_text(encoding="utf-8")

s = s.replace(
    "private var selectedGradePeriod = 0 // 0 = all, 1 = 30 days, 2 = 90 days",
    "private var selectedGradePeriod = 0 // 0 = academic year, 1..3 = trimesters",
    1
)

old = '''        listOf("Вся история", "30 дней", "90 дней").forEachIndexed { index, name ->
            val button = Button(this).apply {
                text = name
                textSize = 11f
                isAllCaps = false
                minHeight = dp(38); minimumHeight = dp(38)
                setPadding(dp(7), 0, dp(7), 0)
                setTextColor(if (selectedGradePeriod == index) bg else muted)
                background = rounded(if (selectedGradePeriod == index) accent else panel, 11)
                setOnClickListener { selectedGradePeriod = index; render() }
            }
            filters.addView(button, LinearLayout.LayoutParams(0, dp(38), 1f).apply { if (index > 0) leftMargin = dp(7) })
        }'''
new = '''        listOf("Весь год", "I триместр", "II триместр", "III триместр").forEachIndexed { index, name ->
            val button = Button(this).apply {
                text = name
                textSize = 9.5f
                isAllCaps = false
                minHeight = dp(38); minimumHeight = dp(38)
                setPadding(dp(2), 0, dp(2), 0)
                setTextColor(if (selectedGradePeriod == index) bg else muted)
                background = rounded(if (selectedGradePeriod == index) accent else panel, 11)
                setOnClickListener { selectedGradePeriod = index; render() }
            }
            filters.addView(button, LinearLayout.LayoutParams(0, dp(38), 1f).apply { if (index > 0) leftMargin = dp(5) })
        }'''
if old not in s:
    raise SystemExit("3.64: trimester filter insertion point not found")
s = s.replace(old, new, 1)

old = '''        val cutoff = when (selectedGradePeriod) {
            1 -> LocalDate.now().minusDays(30)
            2 -> LocalDate.now().minusDays(90)
            else -> null
        }
        val marks = parsed.filter { mark -> cutoff == null || (mark.date != null && !mark.date.isBefore(cutoff)) }'''
new = '''        val gradeStatsToday = LocalDate.now()
        val academicStartYear = if (gradeStatsToday.monthValue >= 9) gradeStatsToday.year else gradeStatsToday.year - 1
        val academicStart = LocalDate.of(academicStartYear, 9, 1)
        val (periodStart, periodEnd) = when (selectedGradePeriod) {
            1 -> LocalDate.of(academicStartYear, 9, 1) to LocalDate.of(academicStartYear, 11, 22)
            2 -> LocalDate.of(academicStartYear, 11, 23) to LocalDate.of(academicStartYear + 1, 2, 20)
            3 -> LocalDate.of(academicStartYear + 1, 2, 21) to LocalDate.of(academicStartYear + 1, 5, 31)
            else -> academicStart to gradeStatsToday
        }
        val marks = parsed.filter { mark ->
            mark.date != null && !mark.date.isBefore(periodStart) && !mark.date.isAfter(periodEnd)
        }'''
if old not in s:
    raise SystemExit("3.64: date filter block not found")
s = s.replace(old, new, 1)

old = '''        val average: Double? = if (selectedGradePeriod == 0 && officialRows.isNotEmpty()) {
            MeshCache.items(this, "official_overall_average").firstOrNull()?.toDoubleOrNull()
        } else weightedAverage(marks)
        val summary = card()
        summary.addView(label(if (selectedGradePeriod == 0 && officialRows.isNotEmpty()) "ОБЩИЙ СРЕДНИЙ БАЛЛ МЭШ" else "СРЕДНИЙ БАЛЛ ПО ОЦЕНКАМ МЭШ", muted, 10f, true))'''
new = '''        val average: Double? = if (marks.isNotEmpty()) weightedAverage(marks) else null
        val summary = card()
        summary.addView(label("СРЕДНИЙ БАЛЛ ЗА ВЫБРАННЫЙ ПЕРИОД", muted, 10f, true))'''
if old not in s:
    raise SystemExit("3.64: average summary block not found")
s = s.replace(old, new, 1)

old = '''        val periodDescription = when (selectedGradePeriod) {
            1 -> "Последние 30 дней · числовые оценки от 1 до 5"
            2 -> "Последние 90 дней · числовые оценки от 1 до 5"
            else -> "Вся загруженная история текущего учебного года; числовые оценки от 1 до 5"
        }'''
new = '''        val periodDescription = when (selectedGradePeriod) {
            1 -> "1 сентября — 22 ноября · оценки I триместра"
            2 -> "23 ноября — 20 февраля · оценки II триместра"
            3 -> "21 февраля — 31 мая · оценки III триместра"
            else -> "С 1 сентября по сегодня · весь текущий учебный год"
        }'''
if old not in s:
    raise SystemExit("3.64: period description block not found")
s = s.replace(old, new, 1)

s = s.replace(
    'val subjects = parsed.groupBy { it.subject }.toSortedMap()',
    'val subjects = marks.groupBy { it.subject }.toSortedMap()',
    1
)
s = s.replace(
    'val bySubject = officialRows',
    'val bySubject = marks.groupBy { it.subject }.toSortedMap()',
    1
)
old_subject_loop = '''        bySubject.forEach { (subject, subjectAverage) ->
            val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }'''
new_subject_loop = '''        bySubject.forEach { (subject, subjectMarks) ->
            val subjectAverage = weightedAverage(subjectMarks)
            val row = LinearLayout(this).apply { orientation = LinearLayout.HORIZONTAL; gravity = Gravity.CENTER_VERTICAL }'''
if old_subject_loop not in s:
    raise SystemExit("3.64: subject loop anchor not found")
s = s.replace(old_subject_loop, new_subject_loop, 1)
old_subject_row = '''            subjectsCard.addView(row, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(12) })
            val bar = android.widget.ProgressBar'''
new_subject_row = '''            subjectsCard.addView(row, LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(12) })
            val weightDetails = subjectMarks.joinToString(" · ") { "${it.grade}×${it.weight}" }
            val weightTotal = subjectMarks.sumOf { it.weight }
            subjectsCard.addView(
                label("Оценки и веса: $weightDetails · сумма весов: $weightTotal", muted, 9.5f, false),
                LinearLayout.LayoutParams(-1, -2).apply { topMargin = dp(3) }
            )
            val bar = android.widget.ProgressBar'''
if old_subject_row not in s:
    raise SystemExit("3.64: subject row anchor not found")
s = s.replace(old_subject_row, new_subject_row, 1)
s = s.replace(
    'subjectsCard.addView(label("СРЕДНИЙ БАЛЛ ПО ПРЕДМЕТАМ · ДАННЫЕ МЭШ", white, 11f, true))',
    'subjectsCard.addView(label("СРЕДНИЙ БАЛЛ ПО ПРЕДМЕТАМ · ВЫБРАННЫЙ ПЕРИОД", white, 11f, true))',
    1
)

main.write_text(s, encoding="utf-8")
build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if 'versionCode = 73' not in b or 'versionName = "3.63-mesh-current-period-subject-averages"' not in b:
    raise SystemExit("3.64: expected 3.63 baseline version")
b = b.replace("versionCode = 73", "versionCode = 74", 1)
b = b.replace('versionName = "3.63-mesh-current-period-subject-averages"', 'versionName = "3.64-trimester-grade-statistics"', 1)
build.write_text(b, encoding="utf-8")
(root / "CHANGELOG_3.64.txt").write_text(
    "StudyPlanner 3.64 — статистика по триместрам\\n\\n"
    "- Добавлен переключатель: весь учебный год, I, II и III триместр.\\n"
    "- Средние по предметам и общий средний пересчитываются по оценкам выбранного периода.\\n"
    "- Границы триместров: 1 сентября–22 ноября, 23 ноября–20 февраля, 21 февраля–31 мая.\\n",
    encoding="utf-8"
)
print("StudyPlanner 3.64 trimester filters applied")
