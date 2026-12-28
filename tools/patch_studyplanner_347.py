from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
source = main.read_text()

start = source.index("            if (radioControls.isNotEmpty()) {")
end = source.index("\n            if (valueControls.size == 1)", start)
replacement = """            if (radioControls.isNotEmpty()) {
                val groups = radioControls.groupBy { it.optString("group").ifBlank { "radio-${it.optInt("index")}" } }
                val orderedGroups = groups.values.toList()
                for ((groupIndex, group) in orderedGroups.withIndex()) {
                    val preferredAnswer = answerLines.getOrNull(groupIndex)
                        .takeIf { answerLines.size == orderedGroups.size }
                    val matches = if (preferredAnswer != null) {
                        group.filter { normalizeCdzOption(it.optString("label")) == normalizeCdzOption(preferredAnswer) }
                            .map { it to preferredAnswer }
                    } else {
                        group.mapNotNull { control ->
                            val label = normalizeCdzOption(control.optString("label"))
                            answerLines.firstOrNull { normalizeCdzOption(it) == label }?.let { control to it }
                        }
                    }
                    // Fill only an unambiguous exact match within this radio group.
                    if (matches.size == 1) {
                        val (control, value) = matches[0]
                        fillControls.put(JSONObject().put("index", control.optInt("index")).put("kind", "radio").put("answer", value))
                    }
                }
            }
"""
source = source[:start] + replacement + source[end:]

old_scan = """          radioNodes.forEach((e,index)=>{
            const labelNode=choiceLabel(e);
            const label=clean(labelNode?.innerText||labelNode?.textContent||e.getAttribute('aria-label')||'').slice(0,180);
            if(label&&choiceVisible(e))controls.push({index:index,kind:'radio',label:label,group:clean(e.name||e.closest('fieldset,[role=group]')?.id||'radio-default').slice(0,240)});
          });"""
new_scan = """          radioNodes.forEach((e,index)=>{
            const labelNode=choiceLabel(e);
            const label=clean(labelNode?.innerText||labelNode?.textContent||e.getAttribute('aria-label')||'').slice(0,180);
            const groupNode=e.closest('fieldset,[role=group],[aria-labelledby],[class*=question i],[class*=task i]');
            const groupKey=e.name||groupNode?.id||groupNode?.getAttribute('aria-labelledby')||groupNode?.getAttribute('data-testid')||(groupNode?clean(groupNode.innerText||groupNode.textContent).slice(0,180):'radio-default');
            if(label&&choiceVisible(e))controls.push({index:index,kind:'radio',label:label,group:clean(groupKey).slice(0,240)});
          });"""
if old_scan not in source:
    raise SystemExit("Expected radio scanner block not found")
source = source.replace(old_scan, new_scan, 1)
main.write_text(source)

gradle = root / "app/build.gradle.kts"
build = gradle.read_text()
if 'versionCode = 56' not in build or 'versionName = "3.46-cdz-auto-submit"' not in build:
    raise SystemExit("Source is not version 3.46; refusing to patch")
build = build.replace('versionCode = 56', 'versionCode = 57', 1)
build = build.replace('versionName = "3.46-cdz-auto-submit"', 'versionName = "3.47-cdz-multi-radio-fill"', 1)
gradle.write_text(build)

(root / "CHANGELOG_3.47.txt").write_text("""StudyPlanner 3.47 — исправление автозаполнения тестов ЦДЗ

- Автозаполнение больше не отключается целиком, если на одной странице найдено несколько групп радиовариантов.
- Ответ ИИ сопоставляется отдельно с каждой группой вариантов в порядке вопросов; неоднозначные совпадения пропускаются.
- Улучшено определение границ групп радиовариантов по контейнерам вопроса, fieldset и ARIA-разметке.
- Сохранена проверка фактического выбора ответа перед нажатием «Ответить».
- «Завершить» автоматически не нажимается.
- Идентификатор приложения, Firebase, авторизация МЭШ и подпись APK не меняются.
""")
print("StudyPlanner 3.47 patch applied")
