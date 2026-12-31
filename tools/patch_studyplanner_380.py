from pathlib import Path

root = Path("unpacked/StudyPlanner")
main = root / "app/src/main/java/com/example/studyplanner/MainActivity.kt"
ai_file = root / "app/src/main/java/com/example/studyplanner/StudyAi.kt"
build = root / "app/build.gradle.kts"

s = main.read_text(encoding="utf-8")
old_audio = r'''      const audioBudgetBytes=12*1024*1024;
      async function captureAudio(){
        let capturedAudioBytes=0;
        const media=Array.from(document.querySelectorAll('audio,video'));
        const sources=[];
        media.forEach(el=>{
          const src=el.currentSrc||el.src||el.getAttribute('data-src')||'';
          if(src) sources.push(src);
          Array.from(el.querySelectorAll('source[src],source[data-src]')).forEach(node=>sources.push(node.src||node.getAttribute('data-src')));
        });
        // Some MESH players attach the media URL dynamically; include audio-like resources already requested by this task.
        try {
          performance.getEntriesByType('resource').forEach(entry=>{
            const url=entry.name||'';
            if(/\.(mp3|wav|m4a|ogg|aac|webm)(?:[?#]|$)|\/(audio|media)\//i.test(url)) sources.push(url);
          });
        } catch(e) {}
        const uniqueSources=Array.from(new Set(sources)).filter(src=>/^https?:|^blob:/i.test(src));
        const captured=[];
        for(const src of uniqueSources.slice(0,2)){
          try{
            const response=await fetch(src,{credentials:'include'});
            if(!response.ok) continue;
            const blob=await response.blob();
            if(!blob.size||blob.size>10*1024*1024||capturedAudioBytes+blob.size>audioBudgetBytes) continue;
            const dataUrl=await new Promise((resolve,reject)=>{
              const reader=new FileReader(); reader.onload=()=>resolve(reader.result); reader.onerror=reject; reader.readAsDataURL(blob);
            });
            const value=String(dataUrl||'');
            const comma=value.indexOf(',');
            if(comma>0){captured.push({mime:blob.type||'audio/mpeg',data:value.slice(comma+1)});capturedAudioBytes+=blob.size;}
          }catch(e){ /* Cross-origin media may forbid fetch; never guess its contents. */ }
        }
        return {items:captured,expected:media.length>0||uniqueSources.length>0};
      }
'''
new_audio = r'''      // Hard limits prevent a large or stalled media request from exhausting WebView memory
      // or delaying the start of AI analysis indefinitely.
      const audioBudgetBytes=5*1024*1024;
      const audioMaxFileBytes=4*1024*1024;
      const audioBudgetMs=12000;
      const audioPayloadBudgetBytes=7*1024*1024;
      let capturedAudioBytes=0;
      let audioPayloadBytes=0;
      let audioSpentMs=0;
      const audioCaptureCache=new Map();
      async function captureAudio(){
        const media=Array.from(document.querySelectorAll('audio,video'));
        const sources=[];
        media.forEach(el=>{
          const src=el.currentSrc||el.src||el.getAttribute('data-src')||'';
          if(src) sources.push(src);
          Array.from(el.querySelectorAll('source[src],source[data-src]')).forEach(node=>sources.push(node.src||node.getAttribute('data-src')));
        });
        // Some MESH players attach the media URL dynamically; include audio-like resources already requested by this task.
        try {
          performance.getEntriesByType('resource').forEach(entry=>{
            const url=entry.name||'';
            if(/\.(mp3|wav|m4a|ogg|aac|webm)(?:[?#]|$)|\/(audio|media)\//i.test(url)) sources.push(url);
          });
        } catch(e) {}
        const uniqueSources=Array.from(new Set(sources)).filter(src=>/^https?:|^blob:/i.test(src));
        const captured=[];
        // One media source per task; reuse an already captured source rather than downloading it again.
        for(const src of uniqueSources.slice(0,1)){
          if(audioCaptureCache.has(src)){
            const cached=audioCaptureCache.get(src);
            if(cached&&audioPayloadBytes+cached.data.length<=audioPayloadBudgetBytes){
              captured.push(cached);
              audioPayloadBytes+=cached.data.length;
            }
            continue;
          }
          const remainingBytes=audioBudgetBytes-capturedAudioBytes;
          const remainingMs=audioBudgetMs-audioSpentMs;
          if(remainingBytes<=0||remainingMs<=0) break;
          const controller=new AbortController();
          const startedAt=Date.now();
          const timeoutId=setTimeout(()=>controller.abort(),Math.min(6000,remainingMs));
          try{
            const response=await fetch(src,{credentials:'include',signal:controller.signal});
            if(!response.ok){audioCaptureCache.set(src,null);continue;}
            const declaredSize=Number(response.headers.get('content-length')||0);
            if(declaredSize>audioMaxFileBytes||declaredSize>remainingBytes){audioCaptureCache.set(src,null);continue;}
            const blob=await response.blob();
            if(!blob.size||blob.size>audioMaxFileBytes||blob.size>remainingBytes){audioCaptureCache.set(src,null);continue;}
            const dataUrl=await new Promise((resolve,reject)=>{
              const reader=new FileReader();
              reader.onload=()=>resolve(reader.result);
              reader.onerror=()=>reject(reader.error||new Error('Не удалось прочитать аудио'));
              reader.onabort=()=>reject(new Error('Чтение аудио прервано'));
              reader.timeout=4000;
              reader.ontimeout=()=>reject(new Error('Превышено время чтения аудио'));
              reader.readAsDataURL(blob);
            });
            const value=String(dataUrl||'');
            const comma=value.indexOf(',');
            if(comma>0){
              const item={mime:blob.type||'audio/mpeg',data:value.slice(comma+1)};
              if(audioPayloadBytes+item.data.length<=audioPayloadBudgetBytes){
                captured.push(item);
                audioCaptureCache.set(src,item);
                capturedAudioBytes+=blob.size;
                audioPayloadBytes+=item.data.length;
              }else audioCaptureCache.set(src,null);
            }else audioCaptureCache.set(src,null);
          }catch(e){
            // Cross-origin media, offline media and timed-out streams are skipped; AI still processes the task text.
            audioCaptureCache.set(src,null);
          }finally{
            clearTimeout(timeoutId);
            audioSpentMs+=Date.now()-startedAt;
          }
        }
        return {items:captured,expected:media.length>0||uniqueSources.length>0};
      }
'''
if old_audio not in s:
    raise SystemExit("Audio capture block baseline not found")
s = s.replace(old_audio, new_audio, 1)
old_bridge = '''        @JavascriptInterface fun onFinished(payload: String, nonce: String) {
            // Two captured audio files can approach 27 MB after base64 encoding; reject larger bridge payloads.
            if (valid(nonce) && payload.length <= 30 * 1024 * 1024) onFinished.invoke(payload)
        }
'''
new_bridge = '''        @JavascriptInterface fun onFinished(payload: String, nonce: String) {
            // Audio capture is globally bounded; reject unexpectedly large payloads before JSON parsing.
            if (valid(nonce) && payload.length <= 12 * 1024 * 1024) onFinished.invoke(payload)
        }
'''
if old_bridge not in s:
    raise SystemExit("Bridge payload guard baseline not found")
s = s.replace(old_bridge, new_bridge, 1)
main.write_text(s, encoding="utf-8")

a = ai_file.read_text(encoding="utf-8")
old_client = '''        OkHttpClient.Builder()
            .connectTimeout(10, TimeUnit.SECONDS)
            .readTimeout(32, TimeUnit.SECONDS)
            .writeTimeout(20, TimeUnit.SECONDS)
            .callTimeout(38, TimeUnit.SECONDS)
            .retryOnConnectionFailure(true)
            .build()
'''
new_client = '''        OkHttpClient.Builder()
            .connectTimeout(8, TimeUnit.SECONDS)
            .readTimeout(18, TimeUnit.SECONDS)
            .writeTimeout(14, TimeUnit.SECONDS)
            .callTimeout(22, TimeUnit.SECONDS)
            .retryOnConnectionFailure(false)
            .build()
'''
if old_client not in a:
    raise SystemExit("AI HTTP client timeout baseline not found")
a = a.replace(old_client, new_client, 1)
old_fallback = '''        val configured = providers.filter { hasProviderKey(it.id) }
        if (configured.isEmpty()) throw IllegalStateException("Добавь API-ключ хотя бы одного провайдера в настройках Study AI")
'''
new_fallback = '''        val lastSuccessfulProvider = prefs.getString("last_provider", "").orEmpty()
        val configured = providers.filter { hasProviderKey(it.id) }.sortedBy {
            if (it.id.equals(lastSuccessfulProvider, true) || it.label.equals(lastSuccessfulProvider, true)) 0 else 1
        }
        if (configured.isEmpty()) throw IllegalStateException("Добавь API-ключ хотя бы одного провайдера в настройках Study AI")
'''
if old_fallback not in a:
    raise SystemExit("AI provider order baseline not found")
a = a.replace(old_fallback, new_fallback, 1)
a = a.replace('require(audio.size <= 10 * 1024 * 1024) { "Аудио слишком большое для автоматического анализа (лимит 10 МБ)" }',
              'require(audio.size <= 4 * 1024 * 1024) { "Аудио слишком большое для автоматического анализа (лимит 4 МБ)" }', 1)
ai_file.write_text(a, encoding="utf-8")

b = build.read_text(encoding="utf-8")
if 'versionCode = 89' not in b or 'versionName = "3.79-math-crash-hotfix"' not in b:
    raise SystemExit("3.79 version baseline mismatch")
b = b.replace("versionCode = 89", "versionCode = 90", 1)
b = b.replace('versionName = "3.79-math-crash-hotfix"', 'versionName = "3.80-cdz-ai-stability"', 1)
build.write_text(b, encoding="utf-8")

(root / "CHANGELOG_3.80.txt").write_text(
    "StudyPlanner 3.80 — стабильность обработки ЦДЗ через ИИ\n\n"
    "- Скачивание аудио со страницы ЦДЗ ограничено по времени, размеру и общему объёму.\n"
    "- Повторные запросы одного и того же аудио используют локальный кеш сканирования.\n"
    "- Если аудио не удаётся получить, сканирование продолжает обработку текста задания.\n"
    "- Ограничен размер данных, передаваемых из WebView в Android.\n"
    "- Сокращено ожидание недоступного ИИ-провайдера; последним успешно работавший провайдер проверяется первым.\n",
    encoding="utf-8"
)
print("StudyPlanner 3.80 CDZ/AI stability patch applied")
