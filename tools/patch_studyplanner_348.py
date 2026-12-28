from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
source = main.read_text(encoding="utf-8")

old = '''            if (radioControls.isNotEmpty()) {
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
'''
new = '''            fun containsWholeOption(answerValue: String, optionValue: String): Boolean {
                val answerNorm = normalizeCdzOption(answerValue)
                val optionNorm = normalizeCdzOption(optionValue)
                if (answerNorm.isBlank() || optionNorm.isBlank()) return false
                if (answerNorm == optionNorm) return true
                var from = 0
                while (true) {
                    val at = answerNorm.indexOf(optionNorm, from)
                    if (at < 0) return false
                    val before = answerNorm.getOrNull(at - 1)
                    val after = answerNorm.getOrNull(at + optionNorm.length)
                    val leftOk = before == null || !before.isLetterOrDigit()
                    val rightOk = after == null || !after.isLetterOrDigit()
                    if (leftOk && rightOk) return true
                    from = at + 1
                }
            }
            if (radioControls.isNotEmpty()) {
                val groups = radioControls.groupBy { it.optString("group").ifBlank { "radio-${it.optInt("index")}" } }
                val orderedGroups = groups.values.toList()
                for ((groupIndex, group) in orderedGroups.withIndex()) {
                    val preferredAnswer = answerLines.getOrNull(groupIndex)
                        .takeIf { answerLines.size == orderedGroups.size }
                    val candidates = if (preferredAnswer != null) listOf(preferredAnswer) else answerLines
                    val matches = group.flatMap { control ->
                        candidates.filter { candidate -> containsWholeOption(candidate, control.optString("label")) }
                            .map { candidate -> control to candidate }
                    }.distinctBy { it.first.optInt("index") }
                    // A single option must be identifiable inside this question's answer text.
                    if (matches.size == 1) {
                        val (control, _) = matches[0]
                        fillControls.put(JSONObject().put("index", control.optInt("index")).put("kind", "radio").put("answer", control.optString("label")))
                    }
                }
            }
'''
if old not in source:
    raise SystemExit("3.47 radio matching block not found")
source = source.replace(old, new, 1)

old_js = '''            const all=Array.from(document.querySelectorAll('input:not([type=hidden]),textarea,select,[contenteditable=true]')).filter(visible);
            const el=all[idx];
            if(!el||!answer){skipped++;details.push({page:pageNumber,control:idx,status:'control_not_found'});continue;}
            const kind=String(control.kind||'');
            if(kind==='select'){
'''
new_js = '''            if(!answer){skipped++;details.push({page:pageNumber,control:idx,status:'empty_answer'});continue;}
            const kind=String(control.kind||'');
            const all=Array.from(document.querySelectorAll('input:not([type=hidden]),textarea,select,[contenteditable=true]'));
            const el=all[idx];
            if(kind==='select'){
              if(!el||!visible(el)){skipped++;details.push({page:pageNumber,control:idx,status:'control_not_found'});continue;}
'''
if old_js not in source:
    raise SystemExit("3.47 generic control lookup block not found")
source = source.replace(old_js, new_js, 1)
old_text = "            }else if(kind==='text'){\n              if(!['text'"
new_text = "            }else if(kind==='text'){\n              if(!el||!visible(el)){skipped++;details.push({page:pageNumber,control:idx,status:'control_not_found'});continue;}\n              if(!['text'"
if old_text not in source:
    raise SystemExit("text control branch not found")
source = source.replace(old_text, new_text, 1)

main.write_text(source, encoding="utf-8")
gradle = root / "app/build.gradle.kts"
build = gradle.read_text(encoding="utf-8")
if 'versionCode = 57' not in build or 'versionName = "3.47-cdz-multi-radio-fill"' not in build:
    raise SystemExit("Expected StudyPlanner 3.47 source; refusing to patch")
build = build.replace('versionCode = 57', 'versionCode = 58', 1)
build = build.replace('versionName = "3.47-cdz-multi-radio-fill"', 'versionName = "3.48-cdz-radio-fill-fix"', 1)
gradle.write_text(build, encoding="utf-8")
(root / "CHANGELOG_3.48.txt").write_text(
    "StudyPlanner 3.48 — исправление автозаполнения радиокнопок ЦДЗ\n\n"
    "- Сопоставление ответа ИИ с вариантом учитывает вариант внутри короткого пояснения, сохраняя проверку границ слов и однозначности.\n"
    "- Исправлен поиск скрытых нативных radio-input: для радиокнопок больше не требуется, чтобы input был видимым как обычное поле.\n"
    "- Проверка выбранного варианта перед отправкой сохранена.\n"
    "- Автоматическое нажатие «Завершить» не добавлялось.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.48 patch applied")
