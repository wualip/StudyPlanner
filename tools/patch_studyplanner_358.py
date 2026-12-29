from pathlib import Path
root = Path("unpacked/StudyPlanner")
mesh = root / "app/src/main/java/com/example/studyplanner/MeshApi.kt"
s = mesh.read_text(encoding="utf-8")
old = '"Cookie" to "auth_token=$token; student_id=$studentId; aupd_token=$token"'
new = '"Cookie" to "auth_token=$token; student_id=$studentId;"'
if old not in s:
    raise SystemExit("3.58: expected MESH report cookie not found")
s = s.replace(old, new, 1)
mesh.write_text(s, encoding="utf-8")

build = root / "app/build.gradle.kts"
b = build.read_text(encoding="utf-8")
if "versionCode = 67" not in b or 'versionName = "3.57-mesh-academic-years-auth-fix"' not in b:
    raise SystemExit("3.58: expected 3.57 baseline")
b = b.replace("versionCode = 67", "versionCode = 68", 1)
b = b.replace('versionName = "3.57-mesh-academic-years-auth-fix"', 'versionName = "3.58-mesh-report-cookie-match"', 1)
build.write_text(b, encoding="utf-8")
(root / "CHANGELOG_3.58.txt").write_text(
    "StudyPlanner 3.58 — точное соответствие Cookie отчёта МЭШ проверенному клиенту\\n\\n"
    "- Cookie отчёта progress/json теперь содержит только auth_token и student_id.\\n"
    "- Удалён дополнительный aupd_token, которого нет в проверенной реализации DnevnikApi.\\n"
    "- Остальные заголовки, адрес API и расчёт средневзвешенных оценок сохранены.\\n",
    encoding="utf-8"
)
print("StudyPlanner 3.58 patch applied")
