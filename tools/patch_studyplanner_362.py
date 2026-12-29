from pathlib import Path
root = Path('unpacked/StudyPlanner')
mesh = root / 'app/src/main/java/com/example/studyplanner/MeshApi.kt'
s = mesh.read_text(encoding='utf-8')
s = s.replace(
    'data class SyncResult(val tasks: List<StudyTask>, val lessons: List<String>, val marks: List<String>, val events: List<String>, val officialAverages: List<String>, val averageDiagnostic: String)',
    'data class SyncResult(val tasks: List<StudyTask>, val lessons: List<String>, val marks: List<String>, val events: List<String>, val officialAverages: List<String>, val officialOverallAverage: Double?, val averageDiagnostic: String)', 1)
s = s.replace('private suspend fun loadOfficialAverages(studentId: Long): Pair<List<String>, String> {',
              'private suspend fun loadOfficialAverages(studentId: Long): Triple<List<String>, String, Double?> {', 1)
old = '''            val averages = (0 until payload.length()).mapNotNull { index ->
                val item = payload.optJSONObject(index) ?: return@mapNotNull null
                val subject = item.optString("subject_name").trim()
                if (subject.isBlank()) return@mapNotNull null
                // average_by_all is the API's average across all marks;
                // average is retained as a fallback for older response variants.
                val value = sequenceOf(
                    item.optString("average_by_all"),
                    item.optString("average")
                ).map { it.trim().replace(',', '.') }
                    .firstOrNull { it.toDoubleOrNull() != null }
                    ?: return@mapNotNull null
                "$subject · $value"
            }
            if (averages.isEmpty()) error("$info; предметов=${payload.length()}, средние не найдены")
            averages to "$info; предметов=${payload.length()}, средние получены=${averages.size}"
'''
new = '''            val averages = mutableListOf<String>()
            val uniqueMarks = linkedMapOf<String, Pair<Double, Int>>()
            for (index in 0 until payload.length()) {
                val item = payload.optJSONObject(index) ?: continue
                val subject = item.optString("subject_name").trim()
                if (subject.isBlank()) continue
                val value = sequenceOf(item.optString("average_by_all"), item.optString("average"))
                    .map { it.trim().replace(',', '.') }
                    .firstOrNull { it.toDoubleOrNull() != null }
                if (value?.toDoubleOrNull()?.let { it > 0.0 && it <= 5.0 } == true) averages += "$subject · $value"
                val periods = item.optJSONArray("periods") ?: continue
                for (periodIndex in 0 until periods.length()) {
                    val period = periods.optJSONObject(periodIndex) ?: continue
                    val periodMarks = period.optJSONArray("marks") ?: continue
                    for (markIndex in 0 until periodMarks.length()) {
                        val mark = periodMarks.optJSONObject(markIndex) ?: continue
                        val markId = mark.optString("id").takeUnless { it.isBlank() || it == "null" }
                            ?: "$index:$periodIndex:$markIndex"
                        val values = mark.optJSONArray("values")
                        var five: Double? = null
                        if (values != null) {
                            for (valueIndex in 0 until values.length()) {
                                val grade = values.optJSONObject(valueIndex)?.optJSONObject("grade") ?: continue
                                val candidate = grade.optDouble("five", Double.NaN)
                                if (candidate.isFinite() && candidate in 1.0..5.0) {
                                    five = candidate
                                    break
                                }
                            }
                        }
                        if (five == null) {
                            val raw = mark.optString("value").trim().replace(',', '.').toDoubleOrNull()
                            if (raw != null && raw in 1.0..5.0) five = raw
                        }
                        val grade = five ?: continue
                        val weight = mark.optInt("weight", 1).coerceAtLeast(1)
                        uniqueMarks[markId] = grade to weight
                    }
                }
            }
            if (averages.isEmpty()) error("$info; предметов=${payload.length()}, средние не найдены")
            val totalWeight = uniqueMarks.values.sumOf { it.second }
            val overall = if (totalWeight > 0) uniqueMarks.values.sumOf { it.first * it.second } / totalWeight else null
            val overallInfo = if (overall == null) "общий средний не рассчитан" else "общий средний по ${uniqueMarks.size} оценкам с учётом веса"
            Triple(averages, "$info; предметов=${payload.length()}, средние получены=${averages.size}; $overallInfo", overall)
'''
start = s.find('            val averages = (0 until payload.length()).mapNotNull { index ->')
end_marker = '            averages to "$info; предметов='
end = s.find(end_marker, start)
if start < 0 or end < 0:
    raise SystemExit('3.62: average parsing block markers not found')
end = s.find('\n', end)
if end < 0:
    raise SystemExit('3.62: average parsing block end not found')
s = s[:start] + new + s[end + 1:]
s = s.replace('emptyList<String>() to "Средние МЭШ: $msg"', 'Triple(emptyList<String>(), "Средние МЭШ: $msg", null)', 1)
s = s.replace('val (officialAverages, averageDiagnostic) = loadOfficialAverages(studentId)',
              'val (officialAverages, averageDiagnostic, officialOverallAverage) = loadOfficialAverages(studentId)', 1)
s = s.replace('return SyncResult(tasks, lessons, marks, events, officialAverages, averageDiagnostic)',
              'return SyncResult(tasks, lessons, marks, events, officialAverages, officialOverallAverage, averageDiagnostic)', 1)
mesh.write_text(s, encoding='utf-8')
worker = root / 'app/src/main/java/com/example/studyplanner/MeshSyncWorker.kt'
w = worker.read_text(encoding='utf-8')
needle = '.putString("official_averages", result.officialAverages.joinToString("\\n").ifBlank { prefs.getString("official_averages", "").orEmpty() })\n            .putString("average_diagnostic", result.averageDiagnostic)'
replacement = '.putString("official_averages", result.officialAverages.joinToString("\\n").ifBlank { prefs.getString("official_averages", "").orEmpty() })\n            .putString("official_overall_average", result.officialOverallAverage?.toString() ?: prefs.getString("official_overall_average", null))\n            .putString("average_diagnostic", result.averageDiagnostic)'
if needle not in w: raise SystemExit('3.62: MeshSyncWorker persistence marker not found')
w = w.replace(needle, replacement, 1)
worker.write_text(w, encoding='utf-8')
main = root / 'app/src/main/java/com/example/studyplanner/MainActivity.kt'
m = main.read_text(encoding='utf-8')
old = 'val meshAverage = officialSubjectAverages.takeIf { it.isNotEmpty() }?.average()'
new = 'val meshAverage = MeshCache.items(this, "official_overall_average").firstOrNull()?.toDoubleOrNull()'
if old not in m: raise SystemExit('3.62: home average marker not found')
m = m.replace(old, new, 1)
old2 = 'val average = if (selectedGradePeriod == 0 && officialRows.isNotEmpty()) officialRows.map { it.second }.average() else weightedAverage(marks)'
new2 = 'val average: Double? = if (selectedGradePeriod == 0 && officialRows.isNotEmpty()) {\n            MeshCache.items(this, "official_overall_average").firstOrNull()?.toDoubleOrNull()\n        } else weightedAverage(marks)'
if old2 not in m: raise SystemExit('3.62: statistics average marker not found')
m = m.replace(old2, new2, 1)
m = m.replace('if (subject.isBlank() || value == null) null else subject to value',
              'if (subject.isBlank() || value == null || value <= 0.0 || value > 5.0) null else subject to value', 1)
m = m.replace('avgRow.addView(label(String.format(Locale("ru"), "%.2f", average), white, 34f, true), LinearLayout.LayoutParams(0, -2, 1f))',
              'avgRow.addView(label(average?.let { String.format(Locale("ru"), "%.2f", it) } ?: "—", white, 34f, true), LinearLayout.LayoutParams(0, -2, 1f))', 1)
m = m.replace('"СРЕДНЕЕ ПО ПРЕДМЕТАМ МЭШ" else "СРЕДНИЙ БАЛЛ ПО ОЦЕНКАМ МЭШ"',
              '"ОБЩИЙ СРЕДНИЙ БАЛЛ МЭШ" else "СРЕДНИЙ БАЛЛ ПО ОЦЕНКАМ МЭШ"', 1)
main.write_text(m, encoding='utf-8')
build = root / 'app/build.gradle.kts'
b = build.read_text(encoding='utf-8')
if 'versionCode = 71' not in b or 'versionName = "3.61-mesh-subject-averages-api"' not in b:
    raise SystemExit('3.62: expected 3.61 baseline')
b = b.replace('versionCode = 71', 'versionCode = 72', 1)
b = b.replace('versionName = "3.61-mesh-subject-averages-api"', 'versionName = "3.62-mesh-weighted-overall-average"', 1)
build.write_text(b, encoding='utf-8')
(root / 'CHANGELOG_3.62.txt').write_text(
    'StudyPlanner 3.62 — общий средний балл МЭШ\\n\\n'
    '- Общий балл рассчитывается по всем числовым оценкам из ответа МЭШ с учётом веса каждой работы.\\n'
    '- Для десятибалльных оценок используется пятибалльное значение grade.five из ответа МЭШ.\\n'
    '- Средние по отдельным предметам остаются официальными значениями average_by_all.\\n'
    '- Предметы с нулевым средним (без оценок) исключаются из списка средних.\\n'
    '- Диагностика показывает количество оценок, участвующих в общем расчёте.\\n',
    encoding='utf-8'
)
print('StudyPlanner 3.62 patch applied')
