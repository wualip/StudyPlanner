from pathlib import Path
root = Path("unpacked/StudyPlanner")
mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
s = mesh.read_text(encoding="utf-8")
start = s.find('                val value = sequenceOf(item.optString("average_by_all"), item.optString("average"))')
end_marker = '                }\n            }\n            if (averages.isEmpty())'
end = s.find(end_marker, start)
if start < 0 or end < 0:
    raise SystemExit("3.63: could not locate 3.62 subject-average parser")
replacement = '''                val periods = item.optJSONArray("periods")
                var periodAverage: Double? = null
                if (periods != null && periods.length() > 0) {
                    fun dateOf(period: org.json.JSONObject, keys: List<String>): java.time.LocalDate? {
                        val raw = keys.firstNotNullOfOrNull { key ->
                            period.optString(key).takeIf { it.isNotBlank() && it != "null" }
                        } ?: return null
                        return runCatching { java.time.LocalDate.parse(raw.take(10)) }.getOrNull()
                    }
                    val today = java.time.LocalDate.now()
                    val candidates = (0 until periods.length()).mapNotNull { p ->
                        periods.optJSONObject(p)?.let { p to it }
                    }
                    val selected = candidates.firstOrNull { (_, period) ->
                        val from = dateOf(period, listOf("start_date", "date_from", "begin_date", "startDate", "start"))
                        val until = dateOf(period, listOf("end_date", "date_to", "finish_date", "endDate", "end"))
                        from != null && until != null && !today.isBefore(from) && !today.isAfter(until)
                    }?.second ?: candidates.lastOrNull()?.second
                    val marks = selected?.optJSONArray("marks")
                    val values = mutableListOf<Pair<Double, Int>>()
                    if (marks != null) for (markIndex in 0 until marks.length()) {
                        val mark = marks.optJSONObject(markIndex) ?: continue
                        val gradeValues = mark.optJSONArray("values")
                        var gradeValue: Double? = null
                        if (gradeValues != null) for (valueIndex in 0 until gradeValues.length()) {
                            val grade = gradeValues.optJSONObject(valueIndex)?.optJSONObject("grade") ?: continue
                            val five = grade.optDouble("five", Double.NaN)
                            if (five.isFinite() && five in 1.0..5.0) {
                                gradeValue = five
                                break
                            }
                        }
                        if (gradeValue == null) {
                            val raw = mark.optString("value").trim().replace(',', '.').toDoubleOrNull()
                            if (raw != null && raw in 1.0..5.0) gradeValue = raw
                        }
                        val numeric = gradeValue ?: continue
                        values += numeric to mark.optInt("weight", 1).coerceAtLeast(1)
                    }
                    val totalWeight = values.sumOf { it.second }
                    if (totalWeight > 0) periodAverage = values.sumOf { it.first * it.second } / totalWeight
                    if (periodAverage == null && selected != null) {
                        periodAverage = sequenceOf("average_by_all", "average", "average_mark", "mean")
                            .map { selected.optString(it).trim().replace(',', '.') }
                            .firstNotNullOfOrNull { it.toDoubleOrNull()?.takeIf { n -> n in 1.0..5.0 } }
                    }
                }
                val fallback = sequenceOf(item.optString("average_by_all"), item.optString("average"))
                    .map { it.trim().replace(',', '.') }
                    .firstNotNullOfOrNull { it.toDoubleOrNull()?.takeIf { n -> n in 1.0..5.0 } }
                val chosen = periodAverage ?: fallback
                if (chosen != null) averages += "$subject · " + String.format(java.util.Locale.US, "%.2f", chosen)
'''
s = s[:start] + replacement + s[end:]
build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if 'versionCode = 72' not in b or 'versionName = "3.62-mesh-weighted-overall-average"' not in b:
    raise SystemExit("3.63: expected 3.62 baseline")
b = b.replace("versionCode = 72", "versionCode = 73", 1)
b = b.replace('versionName = "3.62-mesh-weighted-overall-average"', 'versionName = "3.63-mesh-current-period-subject-averages"', 1)
build.write_text(b, encoding="utf-8")
(root / "CHANGELOG_3.63.txt").write_text(
    "StudyPlanner 3.63 — средние по текущему периоду МЭШ\\n\\n"
    "- Среднее по предмету рассчитывается по оценкам активного периода МЭШ.\\n"
    "- Для выбора периода используются даты начала и окончания из ответа API; при отсутствии дат используется последний период.\\n"
    "- Если оценки периода недоступны, используется резервное среднее из ответа МЭШ.\\n",
    encoding="utf-8"
)
print("StudyPlanner 3.63 patch applied")
