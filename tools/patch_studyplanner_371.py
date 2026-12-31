from pathlib import Path
root = Path("unpacked/StudyPlanner")
p = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = p.read_text(encoding="utf-8")
old = '''                    try {
                        val report = JSONObject(payload)
                        val error = report.optString("error")
                        val filled = report.optInt("filled")
                        val skipped = report.optInt("skipped")
                        val submitted = report.optInt("submitted")
                        aiStatus.text = if (error.isNotBlank()) "Не удалось завершить заполнение: \${error.take(180)}" else "Готово · заполнено $filled · отправлено $submitted · пропущено $skipped. «Завершить» не нажимали."
                        Toast.makeText(this@MainActivity, if (error.isNotBlank()) "Ошибка заполнения" else "Заполнено: $filled · отправлено: $submitted · пропущено: $skipped", Toast.LENGTH_LONG).show()
                    } catch (_: Exception) {
                        aiStatus.text = "Заполнение завершено. Проверь поля в МЭШ."
                    }'''
new = '''                    try {
                        val report = JSONObject(payload)
                        val error = report.optString("error")
                        val filled = report.optInt("filled")
                        val skipped = report.optInt("skipped")
                        val submitted = report.optInt("submitted")
                        val nextTask = report.optBoolean("nextTask", false)
                        if (error.isNotBlank()) {
                            aiStatus.text = "Не удалось завершить заполнение: \${error.take(180)}"
                        } else if (nextTask) {
                            pendingFillPlan = JSONArray()
                            fillButton.visibility = View.GONE
                            activeBridgeNonce = java.util.UUID.randomUUID().toString()
                            aiStatus.text = "Ответ отправлен · заполнено $filled. Считываем следующее задание…"
                            aiResult.append("\\n\\n━━━━━━━━━━━━━━━━\\nОтвет отправлен. Загружаем следующее задание…\\n")
                            webView.evaluateJavascript("$CDZ_SCAN_ALL_QUESTIONS_JS(\${JSONObject.quote(activeBridgeNonce)})", null)
                        } else {
                            aiStatus.text = "Готово · заполнено $filled · отправлено $submitted · пропущено $skipped. «Завершить» не нажимали."
                        }
                        Toast.makeText(this@MainActivity, if (error.isNotBlank()) "Ошибка заполнения" else if (nextTask) "Переходим к следующему заданию" else "Заполнено: $filled · отправлено: $submitted · пропущено: $skipped", Toast.LENGTH_LONG).show()
                    } catch (_: Exception) {
                        aiStatus.text = "Заполнение завершено. Проверь поля в МЭШ."
                    }'''
old = old.replace(r"\${", "${")
new = new.replace(r"\${", "${")
if old not in s: raise SystemExit("onFillFinished anchor missing")
s = s.replace(old, new, 1)
old = '''        const restore=pageButtons().find(x=>x.n===original);if(restore){restore.b.click();await wait(250);}
        window.StudyPlannerBridge.onFillFinished(JSON.stringify({filled:filled,skipped:skipped,submitted:submitted,details:details}),nonce);'''
new = '''        let nextTask=false;
        if(submitted>0 && plan.length===1 && nav.length===0){
          await wait(850);
          const nextLabels=new Set(['далее','дальше','следующее задание','к следующему заданию','перейти к следующему заданию']);
          const nextButtons=Array.from(document.querySelectorAll('button,[role=button],input[type=button],input[type=submit]'))
            .filter(visible).filter(b=>nextLabels.has(norm(b.innerText||b.textContent||b.value||b.getAttribute('aria-label')||'')));
          if(nextButtons.length===1){nextButtons[0].click();await wait(850);nextTask=true;}
          else details.push({status:nextButtons.length?'next_button_ambiguous':'next_button_not_found'});
        }
        if(!nextTask){const restore=pageButtons().find(x=>x.n===original);if(restore){restore.b.click();await wait(250);}}
        window.StudyPlannerBridge.onFillFinished(JSON.stringify({filled:filled,skipped:skipped,submitted:submitted,nextTask:nextTask,details:details}),nonce);'''
if old not in s: raise SystemExit("fill completion anchor missing")
s = s.replace(old, new, 1)
old_scan = '''        const body = clean(document.body && document.body.innerText);
        window.StudyPlannerBridge.onFinished(JSON.stringify({pages:[{number:1,text:body,menus:[],controls:[],mathFields:fields,audio:[],audioExpected:false}],count:1,digitalTeacher:true}),nonce);'''
new_scan = '''        const body = clean(document.body && document.body.innerText);
        const taskMatch = body.match(/\\b(?:задание|вопрос|task)\\s*(?:№|#)?\\s*(\\d{1,2})\\b/i);
        const taskNumber = taskMatch ? Number(taskMatch[1]) : 1;
        window.StudyPlannerBridge.onFinished(JSON.stringify({pages:[{number:taskNumber,text:body,menus:[],controls:[],mathFields:fields,audio:[],audioExpected:false}],count:1,digitalTeacher:true}),nonce);'''
if old_scan not in s: raise SystemExit("MathQuill task-number anchor missing")
s = s.replace(old_scan, new_scan, 1)
p.write_text(s, encoding="utf-8")
bp = root / "app/build.gradle.kts"
b = bp.read_text(encoding="utf-8")
if 'versionCode = 80' not in b or 'versionName = "3.70-digital-teacher-submit"' not in b:
    raise SystemExit("3.70 baseline mismatch")
b = b.replace("versionCode = 80", "versionCode = 81", 1)
b = b.replace('versionName = "3.70-digital-teacher-submit"', 'versionName = "3.71-digital-teacher-rescan"', 1)
bp.write_text(b, encoding="utf-8")
(root / "CHANGELOG_3.71.txt").write_text(
    "StudyPlanner 3.71 — повторное сканирование следующего задания Цифрового учителя\n\n"
    "- После отправки одиночного задания ищется явная кнопка «Далее» / «Дальше».\n"
    "- При единственной найденной кнопке приложение переходит дальше и заново сканирует страницу.\n"
    "- Старый план заполнения очищается; новое условие повторно передаётся Study AI.\n"
    "- При отсутствии или неоднозначности кнопки перехода автоматизация останавливается.\n"
    "- Кнопки «Завершить» и «Завершить работу» никогда не нажимаются.\n"
    "- Заполнение следующего задания после повторного анализа пока требует отдельного нажатия.\n",
    encoding="utf-8")
print("StudyPlanner 3.71 patch applied")
