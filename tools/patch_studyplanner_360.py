from pathlib import Path

root = Path("unpacked/StudyPlanner")
mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
s = mesh.read_text(encoding="utf-8")

# Restore authentication for every normal MESH API request. In 3.59 the
# broad text replacement accidentally changed this shared helper instead
# of the report-specific call site.
old = '''    private suspend fun getAuthed(url: String, headers: Map<String, String> = emptyMap()): JSONObject {
        var response = request(url, auth = false, extra = headers + ("Accept" to "application/json"))
        if (response.code == 401) {
            response.close()
            ensureFresh()
            response = request(url, auth = false, extra = headers + ("Accept" to "application/json"))
        }'''
new = '''    private suspend fun getAuthed(url: String, headers: Map<String, String> = emptyMap()): JSONObject {
        var response = request(url, auth = true, extra = headers)
        if (response.code == 401) {
            response.close()
            ensureFresh()
            response = request(url, auth = true, extra = headers)
        }'''
if old not in s:
    raise SystemExit("3.60: getAuthed block not found")
s = s.replace(old, new, 1)

# Scope the no-Bearer report request to loadOfficialAverages only.
start = s.index("    private suspend fun loadOfficialAverages")
end = s.index("\n    suspend fun sync()", start)
section = s[start:end]
old = 'var response = request(url, auth = true, extra = headers)'
new = 'var response = request(url, auth = false, extra = headers + ("Accept" to "application/json"))'
if old not in section:
    raise SystemExit("3.60: report request not found")
section = section.replace(old, new, 1)
old = 'response = request(url, auth = true, extra = headers)'
new = 'response = request(url, auth = false, extra = headers + ("Accept" to "application/json"))'
if old not in section:
    raise SystemExit("3.60: report retry request not found")
section = section.replace(old, new, 1)
s = s[:start] + section + s[end:]

build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if 'versionName = "3.59-mesh-report-auth-diagnostic"' not in b:
    raise SystemExit("3.60: expected 3.59 baseline")
if "versionCode = 69" not in b:
    raise SystemExit("3.60: expected versionCode 69")
b = b.replace("versionCode = 69", "versionCode = 70", 1)
b = b.replace('versionName = "3.59-mesh-report-auth-diagnostic"', 'versionName = "3.60-mesh-auth-restore"', 1)
build.write_text(b, encoding="utf-8")
mesh.write_text(s, encoding="utf-8")
(root / "CHANGELOG_3.60.txt").write_text(
    "StudyPlanner 3.60 — восстановлена авторизация обычных запросов МЭШ\\n\\n"
    "- Восстановлена передача Bearer-токена для профиля, ДЗ, расписания и оценок.\\n"
    "- Отдельный запрос официальных средних оставлен без лишних Bearer/X-Mes-Subsystem заголовков и использует Auth-Token/Profile-Id/Cookie.\\n"
    "- Локальные задания и оценки не очищаются при переподключении.\\n",
    encoding="utf-8"
)
print("StudyPlanner 3.60 patch applied")
