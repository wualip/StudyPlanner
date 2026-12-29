from pathlib import Path
root = Path("unpacked/StudyPlanner")
mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
s = mesh.read_text(encoding="utf-8")

old = '''    private suspend fun getAuthedArray(url: String, headers: Map<String, String> = emptyMap()): JSONArray {
        var response = request(url, auth = true, extra = headers)'''
new = '''    private suspend fun getAuthedArray(url: String, headers: Map<String, String> = emptyMap(), auth: Boolean = true): JSONArray {
        var response = request(url, auth = auth, extra = headers)'''
if old not in s:
    raise SystemExit("3.57: getAuthedArray signature not found")
s = s.replace(old, new, 1)

old = '''            val years = try { getAuthedArray("https://dnevnik.mos.ru/core/api/academic_years") }
                catch (_: Exception) { getAuthedArray("https://school.mos.ru/core/api/academic_years") }'''
new = '''            // The public academic-years endpoint is requested without the diary auth headers,
            // matching the known MESH API client. Treat an empty 200 response as a failed host
            // and try the alternate host instead of silently accepting an empty list.
            val yearsUrl = "https://dnevnik.mos.ru/core/api/academic_years"
            val yearsPrimary = runCatching { getAuthedArray(yearsUrl, auth = false) }.getOrNull()
            val years = if (yearsPrimary != null && yearsPrimary.length() > 0) yearsPrimary
                else getAuthedArray("https://school.mos.ru/core/api/academic_years", auth = false)
            if (years.length() == 0) error("оба адреса МЭШ вернули пустой список учебных лет")'''
if old not in s:
    raise SystemExit("3.57: academic years loading block not found")
s = s.replace(old, new, 1)
mesh.write_text(s, encoding="utf-8")

build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if "versionCode = 66" not in b or 'versionName = "3.56-mesh-current-year-detection"' not in b:
    raise SystemExit("3.57: expected 3.56 baseline")
b = b.replace("versionCode = 66", "versionCode = 67", 1)
b = b.replace('versionName = "3.56-mesh-current-year-detection"', 'versionName = "3.57-mesh-academic-years-auth-fix"', 1)
build.write_text(b, encoding="utf-8")
(root / "CHANGELOG_3.57.txt").write_text(
    "StudyPlanner 3.57 — исправление загрузки учебных лет МЭШ\\n\\n"
    "- Запрос списка учебных лет выполняется без авторизационных заголовков, как в известном клиенте API МЭШ.\\n"
    "- Пустой ответ основного адреса больше не считается успешной загрузкой: проверяется альтернативный адрес.\\n"
    "- Отчёт успеваемости по-прежнему запрашивается с Auth-Token, Profile-Id и Cookie.\\n"
    "- Загрузка домашних заданий и обычных оценок не меняется.\\n",
    encoding="utf-8"
)
print("StudyPlanner 3.57 patch applied")
