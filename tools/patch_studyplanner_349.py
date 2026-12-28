from pathlib import Path

root = Path("unpacked/StudyPlanner")
mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
source = mesh.read_text(encoding="utf-8")

old = '''        val from = LocalDate.now().minusDays(7)
        val to = LocalDate.now().plusDays(30)
        val homework = getAuthed("https://school.mos.ru/api/family/web/v1/homeworks?from=$from&to=$to&student_id=$studentId")
            .optJSONArray("payload") ?: JSONArray()
        val tasks = (0 until homework.length()).mapNotNull { i ->
            val h = homework.optJSONObject(i) ?: return@mapNotNull null
            val title = h.optString("homework").ifBlank { h.optString("description") }.ifBlank { "Домашнее задание" }
            val meshHomeworkId = h.optString("homework_id", i.toString())
            val materialsValue = h.opt("materials")
            // Preserve the exact materials JSON locally. The schema varies by MESH task type,
            // so do not flatten or interpret it until a real payload has been inspected.
            val materialsJson = if (materialsValue == null || materialsValue == JSONObject.NULL) "" else materialsValue.toString()
            StudyTask(
                id = "mesh-$meshHomeworkId",
                title = title,
                subject = h.optString("subject_name"),
                due = h.optString("date_prepared_for").ifBlank { h.optString("date") },
                done = h.optBoolean("is_done"),
                meshMaterialsJson = materialsJson,
                meshHomeworkId = meshHomeworkId,
                meshHomeworkEntryId = h.optString("homework_entry_id").takeUnless {
                    it.isBlank() || it.equals("null", ignoreCase = true)
                }.orEmpty()
            )
        }
'''
new = '''        val from = LocalDate.now().minusDays(7)
        val to = LocalDate.now().plusDays(30)
        val homeworkToday = LocalDate.now()
        val historyAlreadyLoaded = homeworkHistoryPrefs.getBoolean("complete", false)
        val homeworkById = linkedMapOf<String, StudyTask>()
        // First sync walks five years of MESH diary history week by week. Later
        // syncs refresh only the recent 30 days to avoid repeatedly querying years.
        var homeworkFrom = if (historyAlreadyLoaded) homeworkToday.minusDays(30) else homeworkToday.minusYears(5)
        val homeworkTo = homeworkToday.plusDays(30)
        while (!homeworkFrom.isAfter(homeworkTo)) {
            val homeworkUntil = minOf(homeworkFrom.plusDays(6), homeworkTo)
            val homework = getAuthed("https://school.mos.ru/api/family/web/v1/homeworks?from=$homeworkFrom&to=$homeworkUntil&student_id=$studentId")
                .optJSONArray("payload") ?: JSONArray()
            for (i in 0 until homework.length()) {
                val h = homework.optJSONObject(i) ?: continue
                val title = h.optString("homework").ifBlank { h.optString("description") }.ifBlank { "Домашнее задание" }
                val due = h.optString("date_prepared_for").ifBlank { h.optString("date") }
                val subject = h.optString("subject_name")
                val rawHomeworkId = h.optString("homework_id").takeUnless { it.isBlank() || it == "null" }
                // Use a stable fallback key when MESH omits homework_id; array
                // positions change between weekly pages and must not create duplicates.
                val meshHomeworkId = rawHomeworkId ?: "legacy-${(due + "|" + subject + "|" + title).hashCode().toUInt().toString(16)}"
                val materialsValue = h.opt("materials")
                val materialsJson = if (materialsValue == null || materialsValue == JSONObject.NULL) "" else materialsValue.toString()
                val task = StudyTask(
                    id = "mesh-$meshHomeworkId",
                    title = title,
                    subject = subject,
                    due = due,
                    done = h.optBoolean("is_done"),
                    meshMaterialsJson = materialsJson,
                    meshHomeworkId = meshHomeworkId,
                    meshHomeworkEntryId = h.optString("homework_entry_id").takeUnless {
                        it.isBlank() || it.equals("null", ignoreCase = true)
                    }.orEmpty()
                )
                val previous = homeworkById[task.id]
                homeworkById[task.id] = if (previous != null && previous.done && !task.done) task.copy(done = true) else task
            }
            homeworkFrom = homeworkUntil.plusDays(1)
            if (!homeworkFrom.isAfter(homeworkTo)) delay(300)
        }
        if (!historyAlreadyLoaded) homeworkHistoryPrefs.edit().putBoolean("complete", true).apply()
        val tasks = homeworkById.values.toList()
'''
if old not in source:
    raise SystemExit("Expected 3.48 homework query block not found; refusing to patch")
source = source.replace(old, new, 1)
source = source.replace(
    "    private val store = MeshTokenStore(context)\\n",
    "    private val store = MeshTokenStore(context)\\n    private val homeworkHistoryPrefs = context.getSharedPreferences(\\"mesh_homework_history\\", Context.MODE_PRIVATE)\\n",
    1
)
mesh.write_text(source, encoding="utf-8")

gradle = root / "app/build.gradle.kts"
build = gradle.read_text(encoding="utf-8")
if 'versionCode = 58' not in build or 'versionName = "3.48-cdz-radio-fill-fix"' not in build:
    raise SystemExit("Expected StudyPlanner 3.48 baseline; refusing to patch")
build = build.replace('versionCode = 58', 'versionCode = 59', 1)
build = build.replace('versionName = "3.48-cdz-radio-fill-fix"', 'versionName = "3.49-full-homework-history"', 1)
gradle.write_text(build, encoding="utf-8")

(root / "CHANGELOG_3.49.txt").write_text(
    "StudyPlanner 3.49 — полная история домашних заданий МЭШ\\n\\n"
    "- Загрузка истории ДЗ недельными запросами за последние пять лет и на 30 дней вперёд.\\n"
    "- Дедупликация заданий по стабильному ID МЭШ; при отсутствии ID используется ключ из даты, предмета и текста.\\n"
    "- Локальная отметка «выполнено» сохраняется при повторной синхронизации.\\n",
    encoding="utf-8"
)
print("StudyPlanner 3.49 homework history patch applied")
