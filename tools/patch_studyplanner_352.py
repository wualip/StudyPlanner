from pathlib import Path
root = Path("unpacked/StudyPlanner")

def edit(rel, old, new, label):
    p = root / rel
    s = p.read_text(encoding="utf-8")
    if old not in s:
        raise SystemExit(f"StudyPlanner 3.52: anchor not found in {rel}: {label}")
    p.write_text(s.replace(old, new, 1), encoding="utf-8")

mesh = "app/src/main/java/com/example/studyplanner/MeshApi.kt"
edit(mesh,
'''    data class SyncResult(val tasks: List<StudyTask>, val lessons: List<String>, val marks: List<String>, val events: List<String>)''',
'''    data class SyncResult(val tasks: List<StudyTask>, val lessons: List<String>, val marks: List<String>, val events: List<String>, val officialAverages: List<String>)''',
"SyncResult")
edit(mesh,
'''                .header("X-mes-subsystem", "familyweb")
                .header("Cookie", "aupd_token=$token")''',
'''                .header("X-mes-subsystem", "familyweb")
            if (extra["Cookie"].isNullOrBlank()) b.header("Cookie", "aupd_token=$token")''',
"custom auth cookie")
anchor = '''    suspend fun sync(): SyncResult {'''
helper = '''    private suspend fun getAuthedArray(url: String, headers: Map<String, String> = emptyMap()): JSONArray {
        var response = request(url, auth = true, extra = headers)
        if (response.code == 401) {
            response.close()
            ensureFresh()
            response = request(url, auth = true, extra = headers)
        }
        return response.use {
            if (it.code == 403 || it.code == 429) error("МЭШ ограничил запрос отчёта успеваемости (HTTP ${it.code}).")
            if (!it.isSuccessful) error("Ошибка отчёта МЭШ: HTTP ${it.code}")
            when (val parsed = JSONTokener(it.body?.string().orEmpty()).nextValue()) {
                is JSONArray -> parsed
                is JSONObject -> parsed.optJSONArray("payload") ?: parsed.optJSONArray("response") ?: JSONArray()
                else -> JSONArray()
            }
        }
    }

    /** Средние по предметам из отчёта успеваемости МЭШ. */
    private suspend fun loadOfficialAverages(studentId: Long): List<String> {
        return try {
            val years = try {
                getAuthedArray("https://dnevnik.mos.ru/core/api/academic_years")
            } catch (_: Exception) {
                getAuthedArray("https://school.mos.ru/core/api/academic_years")
            }
            val year = (0 until years.length()).mapNotNull { years.optJSONObject(it) }
                .firstOrNull { it.optBoolean("current_year") }
                ?: error("МЭШ не вернул текущий учебный год")
            val yearId = year.optLong("id")
            if (yearId <= 0L) error("МЭШ не вернул ID учебного года")
            val token = store.access() ?: error("Нужен повторный вход в МЭШ")
            val headers = mapOf(
                "Auth-Token" to token,
                "Profile-Id" to studentId.toString(),
                "Cookie" to "auth_token=$token; student_id=$studentId; aupd_token=$token"
            )
            val url = "https://dnevnik.mos.ru/reports/api/progress/json?academic_year_id=$yearId&student_profile_id=$studentId"
            val report = try {
                getAuthedArray(url, headers).takeIf { it.length() > 0 }
                    ?: getAuthedArray(url.replace("https://dnevnik.mos.ru", "https://school.mos.ru"), headers)
            } catch (_: Exception) {
                getAuthedArray(url.replace("https://dnevnik.mos.ru", "https://school.mos.ru"), headers)
            }
            (0 until report.length()).mapNotNull { i ->
                val item = report.optJSONObject(i) ?: return@mapNotNull null
                val subject = item.optString("subject_name").trim()
                var average = item.optString("avg_five").trim()
                if (average.isBlank() || average == "null") {
                    val periods = item.optJSONArray("periods")
                    if (periods != null && periods.length() > 0)
                        average = periods.optJSONObject(periods.length() - 1)?.optString("avg_five").orEmpty().trim()
                }
                val numeric = average.replace(',', '.')
                if (subject.isBlank() || !numeric.matches(Regex("\\\\d+(?:\\\\.\\\\d+)?"))) null
                else "$subject · $numeric"
            }
        } catch (_: Exception) {
            // An unavailable report must not stop homework and grade synchronization.
            emptyList()
        }
    }

    suspend fun sync(): SyncResult {'''
edit(mesh, anchor, helper, "official report methods")
edit(mesh,
'''        val marks = marksByKey.values.toList()
        val uid = getAuthed("https://school.mos.ru/v1/oauth/userinfo").optString("person_uid")''',
'''        val marks = marksByKey.values.toList()
        val officialAverages = loadOfficialAverages(studentId)
        val uid = getAuthed("https://school.mos.ru/v1/oauth/userinfo").optString("person_uid")''',
"fetch official averages")
edit(mesh,
'''        return SyncResult(tasks, lessons, marks, events)''',
'''        return SyncResult(tasks, lessons, marks, events, officialAverages)''',
"return sync result")

worker = "app/src/main/java/com/example/studyplanner/MeshSyncWorker.kt"
edit(worker,
'''            .putString("events", result.events.joinToString("\\n").ifBlank { prefs.getString("events", "").orEmpty() })
            .putLong("updated", System.currentTimeMillis()).apply()''',
'''            .putString("events", result.events.joinToString("\\n").ifBlank { prefs.getString("events", "").orEmpty() })
            .putString("official_averages", result.officialAverages.joinToString("\\n").ifBlank { prefs.getString("official_averages", "").orEmpty() })
            .putLong("updated", System.currentTimeMillis()).apply()''',
"cache official averages")

main = "app/src/main/java/com/example/studyplanner/MainActivity.kt"
edit(main,
'''        val weightedAverage = if (marks.isEmpty()) null else marks.sumOf { it.first * it.second }.toDouble() / marks.sumOf { it.second }
        val avg = weightedAverage?.let { String.format(Locale("ru"), "%.2f", it) } ?: "—"''',
'''        val officialSubjectAverages = MeshCache.items(this, "official_averages").mapNotNull { row ->
            row.substringAfterLast(" · ", "").trim().replace(',', '.').toDoubleOrNull()
        }
        val meshAverage = officialSubjectAverages.takeIf { it.isNotEmpty() }?.average()
        val avg = meshAverage?.let { String.format(Locale("ru"), "%.2f", it) } ?: "—"''',
"dashboard average")
edit(main,
'''        avgRow.addView(label(if (marks.isEmpty()) "Оценки из МЭШ" else "${marks.size} оценок", accent, 11f, true))''',
'''        avgRow.addView(label(if (officialSubjectAverages.isEmpty()) "Средние МЭШ ещё не загружены" else "${officialSubjectAverages.size} предметов · МЭШ", accent, 11f, true))''',
"dashboard source label")
edit(main,
'''        val average = weightedAverage(marks)
        val summary = card()
        summary.addView(label("СРЕДНИЙ БАЛЛ", muted, 10f, true))''',
'''        val officialRows = MeshCache.items(this, "official_averages").mapNotNull { row ->
            val subject = row.substringBeforeLast(" · ", "").trim()
            val value = row.substringAfterLast(" · ", "").trim().replace(',', '.').toDoubleOrNull()
            if (subject.isBlank() || value == null) null else subject to value
        }
        val average = if (selectedGradePeriod == 0 && officialRows.isNotEmpty()) officialRows.map { it.second }.average() else weightedAverage(marks)
        val summary = card()
        summary.addView(label(if (selectedGradePeriod == 0 && officialRows.isNotEmpty()) "СРЕДНЕЕ ПО ПРЕДМЕТАМ МЭШ" else "СРЕДНИЙ БАЛЛ ПО ОЦЕНКАМ МЭШ", muted, 10f, true))''',
"statistics summary")
edit(main,
'''        val bySubject = marks.groupBy { it.subject }.map { (subject, values) -> subject to weightedAverage(values) }
            .sortedBy { it.second }
        val subjectsCard = card()
        subjectsCard.addView(label("СРЕДНИЙ БАЛЛ ПО ПРЕДМЕТАМ", white, 11f, true))''',
'''        val bySubject = officialRows
        val subjectsCard = card()
        subjectsCard.addView(label("СРЕДНИЙ БАЛЛ ПО ПРЕДМЕТАМ · ДАННЫЕ МЭШ", white, 11f, true))
        if (bySubject.isEmpty()) {
            subjectsCard.addView(label("МЭШ пока не вернул официальный отчёт по предметам. Повтори синхронизацию позже.", muted, 11f, false))
        }''',
"subject averages")

build = root / "app/build.gradle.kts"
s = build.read_text(encoding="utf-8")
if 'versionCode = 61' not in s or 'versionName = "3.51-live-grade-refresh"' not in s:
    raise SystemExit("StudyPlanner 3.52: expected 3.51 baseline")
s = s.replace("versionCode = 61", "versionCode = 62", 1)
s = s.replace('versionName = "3.51-live-grade-refresh"', 'versionName = "3.52-mesh-official-averages"', 1)
build.write_text(s, encoding="utf-8")
(root / "CHANGELOG_3.52.txt").write_text(
    "StudyPlanner 3.52 — официальные средние оценки МЭШ\n\n"
    "- Загружается отчёт успеваемости МЭШ за текущий учебный год.\n"
    "- Средние по предметам берутся из поля avg_five отчёта МЭШ, а не пересчитываются по отдельным оценкам.\n"
    "- Главная карточка показывает среднее арифметическое официальных средних по предметам; подпись указывает источник.\n"
    "- Если отчёт временно недоступен, синхронизация домашних заданий и оценок продолжает работать.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.52 patch applied")
