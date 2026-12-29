from pathlib import Path
root = Path("unpacked/StudyPlanner")
mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
s = mesh.read_text(encoding="utf-8")
old = 'data class SyncResult(val tasks: List<StudyTask>, val lessons: List<String>, val marks: List<String>, val events: List<String>, val officialAverages: List<String>)'
if old not in s: raise SystemExit("3.55: SyncResult anchor missing")
s = s.replace(old, old[:-1] + ', val averageDiagnostic: String)', 1)
start = s.find('    /** Средние по предметам из отчёта успеваемости МЭШ. */')
end = s.find('\n    suspend fun sync(): SyncResult {', start)
if start < 0 or end < 0: raise SystemExit("3.55: averages method markers missing")
method = r'''    /** Returns official averages and a secret-free diagnostic. */
    private suspend fun loadOfficialAverages(studentId: Long): Pair<List<String>, String> {
        return try {
            val years = try { getAuthedArray("https://dnevnik.mos.ru/core/api/academic_years") }
                catch (_: Exception) { getAuthedArray("https://school.mos.ru/core/api/academic_years") }
            val year = (0 until years.length()).mapNotNull { years.optJSONObject(it) }
                .firstOrNull { it.optBoolean("current_year") } ?: error("не найден текущий учебный год")
            val yearId = year.optLong("id")
            if (yearId <= 0L) error("МЭШ не вернул ID учебного года")
            val token = store.access() ?: error("нужен повторный вход в МЭШ")
            val headers = mapOf("Auth-Token" to token, "Profile-Id" to studentId.toString(),
                "Cookie" to "auth_token=$token; student_id=$studentId; aupd_token=$token")
            val base = "https://dnevnik.mos.ru/reports/api/progress/json?academic_year_id=$yearId&student_profile_id=$studentId"
            var report: Any? = null
            var info = "ответ не получен"
            var lastError = ""
            for (url in listOf(base, base.replace("https://dnevnik.mos.ru", "https://school.mos.ru"))) {
                var response = request(url, auth = true, extra = headers)
                if (response.code == 401) { response.close(); ensureFresh(); response = request(url, auth = true, extra = headers) }
                val parsed = response.use {
                    val body = it.body?.string().orEmpty()
                    info = "HTTP ${it.code}, ${it.header("Content-Type").orEmpty().substringBefore(';')}, ${body.length} символов"
                    if (!it.isSuccessful) { lastError = "HTTP ${it.code}"; null }
                    else runCatching { JSONTokener(body).nextValue() }.getOrElse { lastError = "невалидный JSON"; null }
                }
                if (parsed != null) { report = parsed; break }
            }
            if (report == null) error("$info; $lastError")
            fun findArray(value: Any?, depth: Int = 0): JSONArray? {
                if (depth > 8 || value == null || value == JSONObject.NULL) return null
                if (value is JSONArray) return value.takeIf { it.length() > 0 }
                if (value is JSONObject) {
                    for (key in listOf("payload", "response", "data", "report", "subjects", "items", "result"))
                        findArray(value.opt(key), depth + 1)?.let { return it }
                    val keys = value.keys()
                    while (keys.hasNext()) findArray(value.opt(keys.next()), depth + 1)?.let { return it }
                }
                return null
            }
            val rows = findArray(report) ?: run {
                val keys = if (report is JSONObject) report.keys().asSequence().take(20).joinToString(",") else report.javaClass.simpleName
                error("$info; JSON-объект, ключи: $keys; массив предметов не найден")
            }
            val averages = (0 until rows.length()).mapNotNull { i ->
                val item = rows.optJSONObject(i) ?: return@mapNotNull null
                val subject = item.optString("subject_name").ifBlank { item.optString("name") }.trim()
                if (subject.isBlank()) return@mapNotNull null
                val periods = item.optJSONArray("periods")
                val last = periods?.optJSONObject((periods.length() - 1).coerceAtLeast(0))
                val marks = last?.optJSONArray("marks")
                var total = 0.0; var weights = 0.0
                if (marks != null) for (j in 0 until marks.length()) {
                    val mark = marks.optJSONObject(j) ?: continue
                    val values = mark.optJSONArray("values") ?: continue
                    val five = values.optJSONObject(0)?.optDouble("five", Double.NaN) ?: Double.NaN
                    val weight = mark.optInt("weight", 1).coerceAtLeast(1)
                    if (five.isFinite() && five > 0.0) { total += five * weight; weights += weight }
                }
                val direct = item.optString("avg_five").replace(',', '.').toDoubleOrNull()
                val average = if (weights > 0.0) total / weights else direct ?: return@mapNotNull null
                "$subject · " + String.format(java.util.Locale.US, "%.2f", average)
            }
            val diagnostic = "$info; массив=${rows.length()}, предметов распознано=${averages.size}"
            if (averages.isEmpty()) error("$diagnostic; поля subject_name/avg_five/marks не найдены")
            averages to diagnostic
        } catch (e: Exception) {
            val msg = (e.message ?: e.javaClass.simpleName)
                .replace(Regex("(?i)bearer\\s+\\S+"), "Bearer [скрыто]")
                .replace(Regex("(?i)(token|cookie|authorization)=?[^ ;,]+"), "$1=[скрыто]").take(180)
            emptyList<String>() to "Средние МЭШ: $msg"
        }
    }
'''
s = s[:start] + method + s[end:]
s = s.replace('val officialAverages = loadOfficialAverages(studentId)', 'val (officialAverages, averageDiagnostic) = loadOfficialAverages(studentId)', 1)
s = s.replace('return SyncResult(tasks, lessons, marks, events, officialAverages)', 'return SyncResult(tasks, lessons, marks, events, officialAverages, averageDiagnostic)', 1)
mesh.write_text(s, encoding="utf-8")
worker = root / "app/src/main/java/com/example/studyplanner/MeshSyncWorker.kt"
w = worker.read_text(encoding="utf-8")
anchor = '.putString("official_averages", result.officialAverages.joinToString("\\n").ifBlank { prefs.getString("official_averages", "").orEmpty() })'
if anchor not in w: raise SystemExit("3.55: cache anchor missing")
w = w.replace(anchor, anchor + '\n            .putString("average_diagnostic", result.averageDiagnostic)', 1)
worker.write_text(w, encoding="utf-8")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
m = main.read_text(encoding="utf-8")
anchor = '        avgRow.addView(label(if (officialSubjectAverages.isEmpty()) "Средние МЭШ ещё не загружены" else "${officialSubjectAverages.size} предметов · МЭШ", accent, 11f, true))'
replacement = '''        val averageStatus = if (officialSubjectAverages.isEmpty())
            MeshCache.items(this, "average_diagnostic").firstOrNull() ?: "Средние МЭШ ещё не загружены"
        else "${officialSubjectAverages.size} предметов · МЭШ"
        avgRow.addView(label(averageStatus, accent, 11f, true))'''
if anchor not in m: raise SystemExit("3.55: dashboard status anchor missing")
m = m.replace(anchor, replacement, 1)
main.write_text(m, encoding="utf-8")
build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if 'versionCode = 64' not in b or 'versionName = "3.54-mesh-average-parser-fix"' not in b: raise SystemExit("3.55: expected 3.54 baseline")
b = b.replace("versionCode = 64", "versionCode = 65", 1).replace('versionName = "3.54-mesh-average-parser-fix"', 'versionName = "3.55-mesh-average-diagnostics"', 1)
build.write_text(b, encoding="utf-8")
(root / "CHANGELOG_3.55.txt").write_text("StudyPlanner 3.55 — диагностика средних МЭШ\\n\\n- Добавлена безопасная диагностика HTTP-ответа и структуры JSON отчёта МЭШ.\\n- Диагностика видна на главном экране, если средние не загрузились.\\n- Токены, cookies и содержимое оценок не выводятся.\\n", encoding="utf-8")
print("StudyPlanner 3.55 patch applied")

# Re-trigger build with the 3.55 workflow definition.

# Build trigger after workflow artifact path fix.
