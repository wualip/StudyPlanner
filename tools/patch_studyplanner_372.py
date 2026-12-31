from pathlib import Path

root = Path('unpacked/StudyPlanner')
main = root / 'app/src/main/java/com/example/studyplanner/MainActivity.kt'
s = main.read_text(encoding='utf-8')

old = '''                                val number = page.optInt("number", i + 1)
                                val taskSource = buildString {'''
new = '''                                val detectedNumber = page.optInt("number", 0)
                                // Digital Teacher exposes only the currently open task. Never label it as #1
                                // unless the page scanner actually found that number in the visible heading.
                                val number = when {
                                    detectedNumber > 0 -> detectedNumber
                                    parsed.optBoolean("digitalTeacher") -> 0
                                    else -> i + 1
                                }
                                val taskLabel = if (number > 0) "задание $number" else "текущее задание"
                                val taskSource = buildString {'''
if old not in s:
    raise SystemExit('3.72 page number anchor missing')
s = s.replace(old, new, 1)

old = '''                                    aiStatus.text = if (audioItems.length() > 0) "Распознаём аудио задания $number…" else "ИИ разбирает задание $number из \${pages.length()}…"
                                    analyzeButton.text = "ИИ анализирует $number / \${pages.length()}…"'''
new = '''                                    aiStatus.text = if (audioItems.length() > 0) "Распознаём аудио: $taskLabel…" else "ИИ разбирает $taskLabel (\${i + 1} / \${pages.length()})…"
                                    analyzeButton.text = "ИИ анализирует \${i + 1} / \${pages.length()}…"'''
if old not in s:
    raise SystemExit('3.72 task status anchor missing')
s = s.replace(old, new, 1)

old = '''                                    val prompt = "Разбери только задание №$number. $answerInstruction Пиши по-русски, английские ответы сохраняй на английском. Используй расшифровку аудио как часть условия, если она есть. Не выдумывай отсутствующие варианты или содержание записи. Это учебная подсказка: не меняй и не отправляй ответы в МЭШ.\\n\\n$completeTaskSource"'''
new = '''                                    val taskScope = if (number > 0) {
                                        "Разбери только задание №$number. "
                                    } else {
                                        "Разбери только текущее задание, условие которого приведено ниже. Номер задания достоверно не определён: не придумывай номер, не сравнивай текст с соседними заданиями и не добавляй пометки об отсутствующих заданиях. "
                                    }
                                    val prompt = taskScope + "$answerInstruction Пиши по-русски, английские ответы сохраняй на английском. Используй расшифровку аудио как часть условия, если она есть. Не выдумывай отсутствующие варианты или содержание записи. Это учебная подсказка: не меняй и не отправляй ответы в МЭШ.\\n\\n$completeTaskSource"'''
if old not in s:
    raise SystemExit('3.72 prompt anchor missing')
s = s.replace(old, new, 1)

old = '''                                combined.appendLine("ЗАДАНИЕ $number")'''
new = '''                                combined.appendLine(if (number > 0) "ЗАДАНИЕ $number" else "ТЕКУЩЕЕ ЗАДАНИЕ")'''
if old not in s:
    raise SystemExit('3.72 output label anchor missing')
s = s.replace(old, new, 1)

old = '''        const body = clean(document.body && document.body.innerText);
        const taskMatch = body.match(/\\b(?:задание|вопрос|task)\\s*(?:№|#)?\\s*(\\d{1,2})\\b/i);
        const taskNumber = taskMatch ? Number(taskMatch[1]) : 1;
        window.StudyPlannerBridge.onFinished(JSON.stringify({pages:[{number:taskNumber,text:body,menus:[],controls:[],mathFields:fields,audio:[],audioExpected:false}],count:1,digitalTeacher:true}),nonce);'''
new = '''        const rawBody = (document.body && document.body.innerText) || '';
        const body = clean(rawBody);
        // Catch common Digital Teacher heading layouts, including "Задание № 2",
        // "Вопрос: 2" and "2. Задание". Zero means unknown; never invent task #1.
        const taskPatterns = [
          /\\b(?:задание|вопрос|задача|упражнение|task)\\s*(?:[:：-]\\s*)?(?:№|#)?\\s*(\\d{1,2})\\b/i,
          /(?:^|\\n)\\s*(\\d{1,2})\\s*[.)]\\s*(?:задание|вопрос|задача|упражнение)\\b/im
        ];
        let taskNumber = 0;
        for (const pattern of taskPatterns) {
          const match = rawBody.match(pattern);
          if (match) { taskNumber = Number(match[1]); break; }
        }
        window.StudyPlannerBridge.onFinished(JSON.stringify({pages:[{number:taskNumber,text:body,menus:[],controls:[],mathFields:fields,audio:[],audioExpected:false}],count:1,digitalTeacher:true}),nonce);'''
if old not in s:
    raise SystemExit('3.72 Digital Teacher scanner anchor missing')
s = s.replace(old, new, 1)

main.write_text(s, encoding='utf-8')

bp = root / 'app/build.gradle.kts'
b = bp.read_text(encoding='utf-8')
if 'versionCode = 81' not in b or 'versionName = "3.71-digital-teacher-rescan"' not in b:
    raise SystemExit('3.71 version baseline mismatch')
b = b.replace('versionCode = 81', 'versionCode = 82', 1)
b = b.replace('versionName = "3.71-digital-teacher-rescan"', 'versionName = "3.72-digital-teacher-task-detect"', 1)
bp.write_text(b, encoding='utf-8')

(root / 'CHANGELOG_3.72.txt').write_text(
    'StudyPlanner 3.72 — корректное определение текущего задания Цифрового учителя\\n\\n'
    '- Улучшено распознавание номера в заголовках «Задание № 2», «Вопрос: 2», «2. Задание» и похожих форматах.\\n'
    '- Если номер не найден, приложение больше не подставляет №1 автоматически.\\n'
    '- Study AI получает инструкцию разобрать только открытое задание и не сравнивать его с отсутствующими соседними заданиями.\\n'
    '- Повторное сканирование после перехода к следующему заданию сохранено.\\n'
    '- «Завершить работу» автоматически не нажимается.\\n',
    encoding='utf-8')
print('StudyPlanner 3.72 task-number detection patch applied')
