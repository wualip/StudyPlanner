from pathlib import Path
root = Path('unpacked/StudyPlanner')
main = root / 'app/src/main/java/com/example/studyplanner/MainActivity.kt'
s = main.read_text(encoding='utf-8')
old = """            if(submitButtons.length===1){
              submitButtons[0].click();
              details.push({page:pageNumber,status:'submitted'});
              submitted++;
              await wait(900);
            }else{
              skipped++;
              details.push({page:pageNumber,status:submitButtons.length?'submit_button_ambiguous':'submit_button_not_found'});
            }"""
new = """            if(submitButtons.length===1){
              submitButtons[0].click();
              details.push({page:pageNumber,status:'submitted'});
              submitted++;
              await wait(1100);
            }else if(submitButtons.length===0 && /\\/01math\\/maths\\/lesson(?:\\/|$)/i.test(location.pathname) && typeof goSubmit==='function'){
              // Digital Teacher's MathQuill form exposes goSubmit(); call it only after verified fields were filled.
              try{goSubmit();details.push({page:pageNumber,status:'submitted_via_form'});submitted++;await wait(1100);}
              catch(e){skipped++;details.push({page:pageNumber,status:'form_submit_failed'});}
            }else{
              skipped++;
              details.push({page:pageNumber,status:submitButtons.length?'submit_button_ambiguous':'submit_button_not_found'});
            }"""
if old not in s:
    raise SystemExit('submit block not found; source does not match 3.69')
s = s.replace(old, new, 1)
main.write_text(s, encoding='utf-8')
bp = root / 'app/build.gradle.kts'
b = bp.read_text(encoding='utf-8')
if 'versionCode = 79' not in b or 'versionName = "3.69-digital-teacher-mathquill"' not in b:
    raise SystemExit('version baseline mismatch; expected 3.69')
b = b.replace('versionCode = 79', 'versionCode = 80', 1)
b = b.replace('versionName = "3.69-digital-teacher-mathquill"', 'versionName = "3.70-digital-teacher-submit"', 1)
bp.write_text(b, encoding='utf-8')
(root / 'CHANGELOG_3.70.txt').write_text(
    'StudyPlanner 3.70 — отправка заполненных ответов Цифрового учителя\\n\\n'
    '- После заполнения и проверки полей приложение автоматически нажимает «Ответить».\\n'
    '- Для математического Цифрового учителя добавлен резервный вызов штатной функции отправки формы goSubmit(), если кнопка «Ответить» не найдена.\\n'
    '- Отправка выполняется только если хотя бы один ответ действительно заполнен и проверен.\\n'
    '- Поддерживается текущий набор заданий, который удалось распознать и подготовить до нажатия кнопки заполнения.\\n'
    '- Автоматический переход к следующему заданию и повторный запрос ИИ пока не реализованы; «Завершить работу» не нажимается.\\n',
    encoding='utf-8')
print('StudyPlanner 3.70 patch applied')
