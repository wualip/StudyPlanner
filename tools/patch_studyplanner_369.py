from pathlib import Path
root = Path("unpacked/StudyPlanner")
p = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
s = p.read_text(encoding="utf-8")

old = """            val pairs = JSONArray()
            if (menus.length() > 0) {"""
new = """            val mathFields = page.optJSONArray("mathFields") ?: JSONArray()
            val mathAnswers = JSONArray()
            if (mathFields.length() > 0 && menus.length() == 0 && controls.length() == 0 && answerLines.size == mathFields.length()) {
                for (index in 0 until mathFields.length()) {
                    val expression = answerLines[index].trim().removePrefix("\\\\(").removeSuffix("\\\\)").trim()
                    val editorId = mathFields.optJSONObject(index)?.optString("editorId").orEmpty()
                    if (expression.isBlank() || expression.length > 500 || expression.contains("не могу", true) || expression.contains("недостаточно данных", true) || editorId.isBlank()) {
                        mathAnswers.put(JSONObject.NULL)
                        continue
                    }
                    mathAnswers.put(JSONObject().put("editorId", editorId).put("latex", expression))
                }
            }
            val pairs = JSONArray()
            if (menus.length() > 0) {"""
if old not in s: raise SystemExit("3.69 math plan anchor missing")
s = s.replace(old, new, 1)

old = """            if (pairs.length() == 0 && fillControls.length() == 0) return null
            return JSONObject().put("number", page.optInt("number", 1)).put("pairs", pairs).put("controls", fillControls)"""
new = """            if (pairs.length() == 0 && fillControls.length() == 0 && mathAnswers.length() == 0) return null
            return JSONObject().put("number", page.optInt("number", 1)).put("pairs", pairs).put("controls", fillControls).put("mathAnswers", mathAnswers)"""
if old not in s: raise SystemExit("3.69 fill plan return anchor missing")
s = s.replace(old, new, 1)

old = """                                    val controls = page.optJSONArray("controls") ?: JSONArray()
                                    for (j in 0 until controls.length()) {"""
new = """                                    val mathFields = page.optJSONArray("mathFields") ?: JSONArray()
                                    if (mathFields.length() > 0) appendLine("Математические редакторы MathQuill: ${mathFields.length()}. Нужен отдельный LaTeX-ответ для каждого редактора по порядку. Идентификаторы: " + (0 until mathFields.length()).map { mathFields.optJSONObject(it)?.optString("editorId").orEmpty() }.joinToString(", "))
                                    val controls = page.optJSONArray("controls") ?: JSONArray()
                                    for (j in 0 until controls.length()) {"""
if old not in s: raise SystemExit("3.69 task source anchor missing")
s = s.replace(old, new, 1)

old = """                                    val answerInstruction = if (answerStyle == "brief") {"""
new = """                                    val hasMathEditors = (page.optJSONArray("mathFields")?.length() ?: 0) > 0
                                    val answerInstruction = if (hasMathEditors) {
                                        "РЕШИ ЗАДАНИЕ И ВЕРНИ РОВНО ${page.optJSONArray("mathFields")?.length() ?: 0} строк(и) LaTeX — по одной для каждого математического редактора в порядке их появления. Только выражения LaTeX, без нумерации, пояснений, Markdown и блоков кода. Используй корректный LaTeX, например 4194304, \\\\frac{1}{2}, x^2. Если ответ нельзя определить, явно напиши ‘недостаточно данных’ вместо догадки."
                                    } else if (answerStyle == "brief") {"""
if old not in s: throw new Error("3.69 AI instruction anchor missing");
s = s.replace(old, new, 1);

old = """      const buttons = Array.from(document.querySelectorAll('.MuiButtonGroup-root button,[role=group] button'));"""
new = """      const mathRoute = /\\/01math\\/maths\\/lesson(?:\\/|$)/i.test(location.pathname);
      if (mathRoute) {
        const fields = [];
        const keys = (typeof MQs !== 'undefined' && MQs) ? Object.keys(MQs) : [];
        keys.forEach((key,index)=>{
          const hidden = document.getElementById('i-mathquill-hidden-input-'+key);
          const editor = document.querySelector('.mathquill-input-wrapper .mathquill-input');
          fields.push({index:index,editorId:String(key),hiddenId:hidden?.id||'',editorPresent:!!editor});
        });
        const fallback = Array.from(document.querySelectorAll('.mathquill-input-wrapper')).filter(visible);
        if (!fields.length) fallback.forEach((wrapper,index)=>fields.push({index:index,editorId:'',hiddenId:wrapper.querySelector('input[type=hidden]')?.id||'',editorPresent:!!wrapper.querySelector('.mathquill-input')}));
        const body = clean(document.body && document.body.innerText);
        window.StudyPlannerBridge.onFinished(JSON.stringify({pages:[{number:1,text:body,menus:[],controls:[],mathFields:fields,audio:[],audioExpected:false}],count:1,digitalTeacher:true}),nonce);
        return;
      }
      const buttons = Array.from(document.querySelectorAll('.MuiButtonGroup-root button,[role=group] button'));"""
if old not in s: raise SystemExit("3.69 MathQuill scan anchor missing")
s = s.replace(old, new, 1)

old = """          const pairs=Array.isArray(page.pairs)?page.pairs:[];
          if(currentNav.length&&!target){skipped+=pairs.length;details.push({page:pageNumber,status:'page_not_found'});continue;}"""
new = """          const pairs=Array.isArray(page.pairs)?page.pairs:[];
          const mathAnswers=Array.isArray(page.mathAnswers)?page.mathAnswers:[];
          if(currentNav.length&&!target){skipped+=pairs.length+mathAnswers.length;details.push({page:pageNumber,status:'page_not_found'});continue;}"""
if old not in s: raise SystemExit("3.69 fill page anchor missing")
s = s.replace(old, new, 1)

old = """          const filledBeforePage=filled;
          for(const pair of pairs){"""
new = """          const filledBeforePage=filled;
          if(mathAnswers.length){
            if(typeof MQs==='undefined'||typeof PrepareMathQuillAnswers!=='function'){
              skipped+=mathAnswers.length;details.push({page:pageNumber,status:'mathquill_api_unavailable'});
            }else{
              for(const item of mathAnswers){
                if(!item||item.latex==null){skipped++;details.push({page:pageNumber,status:'math_answer_missing'});continue;}
                const key=String(item.editorId||'');
                const editor=MQs[key];
                const hidden=document.getElementById('i-mathquill-hidden-input-'+key);
                if(!editor||!hidden){skipped++;details.push({page:pageNumber,field:key,status:'math_field_not_found'});continue;}
                const latex=String(item.latex).trim();
                if(!latex||latex.length>500||/[\\u0000-\\u001f]/.test(latex)){skipped++;details.push({page:pageNumber,field:key,status:'invalid_latex'});continue;}
                try{
                  editor.latex(latex);
                  PrepareMathQuillAnswers();
                  const expected=latex.replace(/varnothing/g,'empty');
                  if(String(hidden.value||'')===expected){filled++;details.push({page:pageNumber,field:key,status:'filled_mathquill'});}
                  else{skipped++;details.push({page:pageNumber,field:key,status:'mathquill_verify_failed'});}
                }catch(e){skipped++;details.push({page:pageNumber,field:key,status:'mathquill_error'});}
              }
            }
          }
          for(const pair of pairs){"""
if old not in s: throw new Error("3.69 MathQuill fill anchor missing");
s = s.replace(old, new, 1);

p.write_text(s, encoding="utf-8")
bp = root / "app/build.gradle.kts"
b = bp.read_text(encoding="utf-8")
if 'versionCode = 78' not in b or 'versionName = "3.68-digital-teacher-launch-button"' not in b:
    raise SystemExit("3.68 baseline mismatch")
b = b.replace("versionCode = 78", "versionCode = 79", 1)
b = b.replace('versionName = "3.68-digital-teacher-launch-button"', 'versionName = "3.69-digital-teacher-mathquill"', 1)
bp.write_text(b, encoding="utf-8")
(root / "CHANGELOG_3.69.txt").write_text(
    "StudyPlanner 3.69 — поддержка математического «Цифрового учителя»\\n\\n"
    "- Распознаётся страница /01math/maths/lesson и её редакторы MathQuill.\\n"
    "- Условие передаётся Study AI вместе с количеством математических полей.\\n"
    "- LaTeX-ответы записываются через API MathQuill и проверяются по скрытым полям формы.\\n"
    "- Отправка выполняется только после явного нажатия пользователем «Заполнить ответы»; «Завершить работу» не нажимается.\\n"
    "- Обычный сценарий ЦДЗ остаётся без изменений.\\n",
    encoding="utf-8",
)
print("StudyPlanner 3.69 Digital Teacher MathQuill patch applied")
