from pathlib import Path

root = Path("unpacked/StudyPlanner")
p = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = '''            val actionPill = TextView(this).apply {
                text = actionName
                textSize = 11f
                setTextColor(if (isTest) Color.rgb(196, 181, 253) else accent)
                setPadding(dp(10), dp(6), dp(10), dp(6))
                background = rounded(if (isTest) Color.rgb(49, 39, 72) else Color.rgb(34, 48, 47), 9)
            }
            actionRow.addView(actionPill)
            val actionId = item.opt("action_id")
            if (actionId != null && actionId != JSONObject.NULL) {
                actionRow.addView(label("  ·  действие #$actionId", muted, 10f, false))
            }
            itemCard.addView(actionRow)
            val uuid = item.optString("uuid", "")'''
new = '''            val actionId = item.optInt("action_id", -1)
            val uuid = item.optString("uuid", "")
            val canLaunch = actionId == 1 && uuid.isNotBlank()
            val actionPill = TextView(this).apply {
                text = if (canLaunch && !isTest) "$actionName  →" else actionName
                textSize = 11f
                setTextColor(if (isTest) Color.rgb(196, 181, 253) else accent)
                setPadding(dp(10), dp(6), dp(10), dp(6))
                background = rounded(if (isTest) Color.rgb(49, 39, 72) else Color.rgb(34, 48, 47), 9)
                if (canLaunch) {
                    isClickable = true
                    isFocusable = true
                    setOnClickListener { launchCdzTest(task, uuid) }
                }
            }
            actionRow.addView(actionPill)
            if (actionId >= 0) {
                actionRow.addView(label("  ·  действие #$actionId", muted, 10f, false))
            }
            itemCard.addView(actionRow)'''
if old not in s:
    raise SystemExit("action pill anchor missing")
s = s.replace(old, new, 1)
old = '''            if (isTest) {
                itemCard.addView(label("Нажми, чтобы запросить ссылку запуска в МЭШ. Новая попытка теста на этом шаге не создаётся.", muted, 10f, false).apply { setPadding(0, dp(8), 0, 0) })
                val openButton = Button(this).apply {
                    text = "Открыть тест →"
                    isAllCaps = false
                    textSize = 12f
                    setTextColor(white)
                    background = rounded(accent, 11)
                    setOnClickListener { launchCdzTest(task, uuid) }
                }
                itemCard.addView(openButton, LinearLayout.LayoutParams(-1, dp(44)).apply { topMargin = dp(12) })
                itemCard.isClickable = true
                itemCard.isFocusable = true
                itemCard.setOnClickListener { launchCdzTest(task, uuid) }
            }'''
new = '''            if (isTest || canLaunch) {
                itemCard.addView(label("Нажми «$actionName», чтобы запросить ссылку запуска в МЭШ. Новая попытка на этом шаге не создаётся.", muted, 10f, false).apply { setPadding(0, dp(8), 0, 0) })
                val openButton = Button(this).apply {
                    text = if (isTest) "Открыть тест →" else "$actionName →"
                    isAllCaps = false
                    textSize = 12f
                    setTextColor(white)
                    background = rounded(accent, 11)
                    setOnClickListener { launchCdzTest(task, uuid) }
                }
                itemCard.addView(openButton, LinearLayout.LayoutParams(-1, dp(44)).apply { topMargin = dp(12) })
            }'''
if old not in s:
    raise SystemExit("test launch block anchor missing")
s = s.replace(old, new, 1)
p.write_text(s, encoding="utf-8")

bp = root / "app/build.gradle.kts"
b = bp.read_text(encoding="utf-8")
if 'versionCode = 77' not in b or 'versionName = "3.67-cdz-material-data-snapshot"' not in b:
    raise SystemExit("3.67 baseline mismatch")
b = b.replace("versionCode = 77", "versionCode = 78", 1)
b = b.replace('versionName = "3.67-cdz-material-data-snapshot"', 'versionName = "3.68-digital-teacher-launch-button"', 1)
bp.write_text(b, encoding="utf-8")
(root / "CHANGELOG_3.68.txt").write_text(
    "StudyPlanner 3.68 — запуск материалов «Цифрового учителя»\\n\\n"
    "- Материалы с action_id=1 («Пройти») теперь имеют реальную кнопку запуска.\\n"
    "- Кнопка вызывает существующий безопасный запрос ссылки запуска МЭШ по homework_entry_id и UUID материала.\\n"
    "- Обычные тесты сохраняют прежний сценарий запуска.\\n",
    encoding="utf-8",
)
print("StudyPlanner 3.68 Digital Teacher launch action applied")
