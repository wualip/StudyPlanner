from pathlib import Path

root = Path("unpacked/StudyPlanner")

mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
s = mesh.read_text(encoding="utf-8")
old = '''        val homeworkToday = LocalDate.now()
        val historyAlreadyLoaded = homeworkHistoryPrefs.getBoolean("complete", false)
        val homeworkById = linkedMapOf<String, StudyTask>()
        // First sync walks five years of MESH diary history week by week. Later
        // syncs refresh only the recent 30 days to avoid repeatedly querying years.
        var homeworkFrom = if (historyAlreadyLoaded) homeworkToday.minusDays(30) else homeworkToday.minusYears(5)
        val homeworkTo = homeworkToday.plusDays(30)
'''
new = '''        val homeworkToday = LocalDate.now()
        val academicYearStart = if (homeworkToday.monthValue >= 9) homeworkToday.year else homeworkToday.year - 1
        val academicYearDate = LocalDate.of(academicYearStart, 9, 1)
        val loadedAcademicYear = homeworkHistoryPrefs.getInt("academic_year_start", 0)
        val fullAcademicYearSync = loadedAcademicYear != academicYearStart
        val homeworkById = linkedMapOf<String, StudyTask>()
        // Once per academic year, load from September 1. Regular syncs refresh
        // only the recent window; this avoids dozens of repeated weekly requests.
        var homeworkFrom = if (fullAcademicYearSync) academicYearDate else maxOf(academicYearDate, homeworkToday.minusDays(30))
        val homeworkTo = homeworkToday.plusDays(30)
'''
if old not in s:
    raise SystemExit("3.49 homework history block not found")
s = s.replace(old, new, 1)
s = s.replace('''        if (!historyAlreadyLoaded) homeworkHistoryPrefs.edit().putBoolean("complete", true).apply()
        val tasks = homeworkById.values.toList()
''', '''        if (fullAcademicYearSync) homeworkHistoryPrefs.edit()
            .putInt("academic_year_start", academicYearStart)
            .remove("complete")
            .apply()
        val tasks = homeworkById.values.toList()
''', 1)
mesh.write_text(s, encoding="utf-8")

worker = root / "app/src/main/java/com/example/studyplanner/MeshSyncWorker.kt"
s = worker.read_text(encoding="utf-8")
if "import java.time.LocalDate" not in s:
    import_pos = s.find("import ")
    if import_pos < 0:
        raise SystemExit("No import section found in MeshSyncWorker.kt")
    s = s[:import_pos] + "import java.time.LocalDate\\n" + s[import_pos:]
if 'import java.time.LocalDate' not in s:
    s = s.replace('import java.util.concurrent.TimeUnit\\n', 'import java.util.concurrent.TimeUnit\\nimport java.time.LocalDate\\n', 1)
old = '''fun mergeTasks(context: Context, imported: List<StudyTask>) {
    val existing = TaskStorage.load(context).associateBy { it.id }.toMutableMap()
    imported.forEach { incoming ->
        val old = existing[incoming.id]
        existing[incoming.id] = incoming.copy(done = old?.done ?: incoming.done)
    }
    TaskStorage.save(context, existing.values.toList())
}
'''
new = '''fun mergeTasks(context: Context, imported: List<StudyTask>) {
    val today = LocalDate.now()
    val academicYearStart = if (today.monthValue >= 9) today.year else today.year - 1
    val firstDayOfAcademicYear = LocalDate.of(academicYearStart, 9, 1)
    // Remove only MESH-origin tasks dated before the current academic year.
    // Manually created tasks and undated tasks are left untouched.
    val existing = TaskStorage.load(context)
        .filterNot { task ->
            task.id.startsWith("mesh-") &&
                StudyDates.dateOf(task.due)?.isBefore(firstDayOfAcademicYear) == true
        }
        .associateBy { it.id }.toMutableMap()
    imported.forEach { incoming ->
        val old = existing[incoming.id]
        existing[incoming.id] = incoming.copy(done = old?.done ?: incoming.done)
    }
    TaskStorage.save(context, existing.values.toList())
}
'''
if old not in s:
    raise SystemExit("mergeTasks block not found")
s = s.replace(old, new, 1)
worker.write_text(s, encoding="utf-8")

main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = main.read_text(encoding="utf-8")
old = '''        val orderedDates = dated.keys.filterNotNull().sorted()
'''
new = '''        val today = LocalDate.now()
        val orderedDates = dated.keys.filterNotNull()
            .filter { !it.isBefore(today) }.sorted() +
            dated.keys.filterNotNull().filter { it.isBefore(today) }.sortedDescending()
'''
if old not in s:
    raise SystemExit("homework date sorting line not found")
s = s.replace(old, new, 1)
main.write_text(s, encoding="utf-8")

build = root / "app/build.gradle.kts"
s = build.read_text(encoding="utf-8")
if 'versionCode = 59' not in s or 'versionName = "3.49-full-homework-history"' not in s:
    raise SystemExit("Expected 3.49 version baseline")
s = s.replace('versionCode = 59', 'versionCode = 60', 1)
s = s.replace('versionName = "3.49-full-homework-history"', 'versionName = "3.50-current-academic-year-homework"', 1)
build.write_text(s, encoding="utf-8")

(root / "CHANGELOG_3.50.txt").write_text(
    "StudyPlanner 3.50 — учебный год и порядок домашних заданий\\n\\n"
    "- Первая синхронизация учебного года загружает задания МЭШ начиная с 1 сентября.\\n"
    "- Повторные синхронизации обновляют недавние задания и ближайшие 30 дней.\\n"
    "- При смене учебного года удаляются только старые задания, импортированные из МЭШ; ручные задания сохраняются.\\n"
    "- Ближайшие задания отображаются первыми, просроченные — ниже, начиная с наиболее свежих.\\n",
    encoding="utf-8"
)
print("StudyPlanner 3.50 patch applied")
