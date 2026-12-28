from pathlib import Path

root = Path("unpacked/StudyPlanner")
mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
s = mesh.read_text(encoding="utf-8")
old = '''            (0 until report.length()).mapNotNull { i ->
                val item = report.optJSONObject(i) ?: return@mapNotNull null
                val subject = item.optString("subject_name").trim()
                var average = item.optString("avg_five").trim()
                if (average.isBlank() || average == "null") {
                    val periods = item.optJSONArray("periods")
                    if (periods != null && periods.length() > 0)
                        average = periods.optJSONObject(periods.length() - 1)?.optString("avg_five").orEmpty().trim()
                }
                val numeric = average.replace(',', '.')
                if (subject.isBlank() || !numeric.matches(Regex("\\d+(?:\\.\\d+)?"))) null
                else "$subject · $numeric"
            }'''
new = '''            (0 until report.length()).mapNotNull { i ->
                val item = report.optJSONObject(i) ?: return@mapNotNull null
                val subject = item.optString("subject_name").trim()
                if (subject.isBlank()) return@mapNotNull null
                val periods = item.optJSONArray("periods")
                val lastPeriod = periods?.optJSONObject(periods.length() - 1)
                val periodMarks = lastPeriod?.optJSONArray("marks")
                var weightedTotal = 0.0
                var totalWeight = 0.0
                if (periodMarks != null) {
                    for (j in 0 until periodMarks.length()) {
                        val mark = periodMarks.optJSONObject(j) ?: continue
                        val values = mark.optJSONArray("values") ?: continue
                        val five = values.optJSONObject(0)?.optDouble("five", Double.NaN) ?: Double.NaN
                        val weight = mark.optInt("weight", 1).coerceAtLeast(1)
                        if (five.isFinite() && five > 0.0) {
                            weightedTotal += five * weight
                            totalWeight += weight
                        }
                    }
                }
                val directAverage = item.optString("avg_five").replace(',', '.').toDoubleOrNull()
                val average = if (totalWeight > 0.0) weightedTotal / totalWeight else directAverage
                    ?: return@mapNotNull null
                "$subject · " + String.format(java.util.Locale.US, "%.2f", average)
            }'''
if old not in s:
    raise SystemExit("3.53: expected report parser was not found")
mesh.write_text(s.replace(old, new, 1), encoding="utf-8")

gradle = root / "app/build.gradle.kts"
g = gradle.read_text(encoding="utf-8")
if 'versionCode = 62' not in g or 'versionName = "3.52-mesh-official-averages"' not in g:
    raise SystemExit("3.53: expected 3.52 version")
g = g.replace("versionCode = 62", "versionCode = 63", 1)
g = g.replace('versionName = "3.52-mesh-official-averages"', 'versionName = "3.53-mesh-average-parser-fix"', 1)
gradle.write_text(g, encoding="utf-8")
(root / "CHANGELOG_3.53.txt").write_text(
    "StudyPlanner 3.53 — исправление загрузки средних МЭШ\\n\\n"
    "- Исправлен разбор отчёта успеваемости: средние вычисляются из оценок последнего периода и их весов, как в API-клиенте МЭШ.\\n"
    "- Сохранён fallback на avg_five, если поле присутствует в ответе.\\n"
    "- Остальная синхронизация не меняется.\\n",
    encoding="utf-8"
)
print("StudyPlanner 3.53 patch applied")
