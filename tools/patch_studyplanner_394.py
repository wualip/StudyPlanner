from pathlib import Path
import re
candidates=[Path('unpacked/StudyPlanner'),Path('StudyPlanner'),Path('.')]
project=next((p for p in candidates if (p/'app/src/main/java/com/example/studyplanner/MainActivity.kt').is_file()),None)
if project is None: raise SystemExit('StudyPlanner project not found')
p=project/'app/src/main/java/com/example/studyplanner/MainActivity.kt'
s=p.read_text(encoding='utf-8')
old="""        function add(el,kind){
          if(!el||el===root||!visible(el)||seen.has(el)||optionEls.has(el)||Array.from(optionEls).some(o=>el.contains(o)))return;
          const r=el.getBoundingClientRect();if(r.width<18||r.height<18)return;
          const path=dragPath(root,el);if(!path)return;
          seen.add(el);const index=out.length;el.setAttribute('data-studyplanner-drop-target',String(index));
          out.push({index:index,path:path,rootIndex:info.rootIndex,kind:kind,tag:el.tagName.toLowerCase(),className:String(el.className?.baseVal||el.className||'').slice(0,180),text:clean(el.innerText||el.textContent||'').slice(0,180)});
        }
        for(const el of root.querySelectorAll(selectors))add(el,'explicit');
"""
new="""        function add(el,kind,allowExternal){
          if(!el||el===root||!visible(el)||seen.has(el)||optionEls.has(el)||Array.from(optionEls).some(o=>el.contains(o)))return;
          const r=el.getBoundingClientRect();if(r.width<18||r.height<18)return;
          const localPath=dragPath(root,el);if(!localPath&&!allowExternal)return;
          seen.add(el);const index=out.length;el.setAttribute('data-studyplanner-drop-target',String(index));
          const path=localPath||'[data-studyplanner-drop-target="'+index+'"]';
          out.push({index:index,path:path,rootIndex:info.rootIndex,kind:kind,tag:el.tagName.toLowerCase(),className:String(el.className?.baseVal||el.className||'').slice(0,180),text:clean(el.innerText||el.textContent||'').slice(0,180),external:!localPath});
        }
        for(const el of root.querySelectorAll(selectors))add(el,'explicit');
        // On this Digital Teacher page, the result Sortable is outside .drag-n-drop.
        const externalResults=Array.from(document.querySelectorAll('.drag-n-drop-result,[class*="drag-n-drop-result"]')).filter(visible);
        for(const el of externalResults){
          let instance=null;try{instance=window.Sortable&&typeof window.Sortable.get==='function'?window.Sortable.get(el):null;}catch(e){}
          if(instance)add(el,'sortable_result',true);
        }
"""
if old in s: s=s.replace(old,new,1)
elif "function add(el,kind,allowExternal)" not in s: raise SystemExit('collectDragTargets add() block not found')
oldf="""        const filtered=out.filter(candidate=>{
          let el=null;try{el=root.querySelector(candidate.path);}catch(e){}
          if(!el)return false;
          return !out.some(other=>{if(other===candidate)return false;let child=null;try{child=root.querySelector(other.path);}catch(e){}return !!(child&&el!==child&&el.contains(child));});
        });
"""
newf="""        const resolveTargetPath=path=>{try{return root.querySelector(path)||document.querySelector(path);}catch(e){return null;}};
        const filtered=out.filter(candidate=>{
          const el=resolveTargetPath(candidate.path);
          if(!el)return false;
          return !out.some(other=>{if(other===candidate)return false;const child=resolveTargetPath(other.path);return !!(child&&el!==child&&el.contains(child));});
        });
"""
if oldf in s: s=s.replace(oldf,newf,1)
elif 'const resolveTargetPath=path=>' not in s: raise SystemExit('target filtering block not found')
oldnode="if(/^\\[data-studyplanner-drag-option=/.test(path))return document.querySelector(path);"
newnode="if(/^\\[data-studyplanner-(?:drag-option|drop-target)=/.test(path))return document.querySelector(path);"
if oldnode in s: s=s.replace(oldnode,newnode,1)
elif newnode not in s: raise SystemExit('dragNode marker fallback not found')
p.write_text(s,encoding='utf-8')
bp=project/'app/build.gradle.kts'
b=bp.read_text(encoding='utf-8')
b,n1=re.subn(r'versionCode\s*=\s*\d+','versionCode = 104',b,count=1)
b,n2=re.subn(r'versionName\s*=\s*"[^"]+"','versionName = "3.94-sortable-drop-target-fix"',b,count=1)
if n1!=1 or n2!=1: raise SystemExit('Could not update app version')
bp.write_text(b,encoding='utf-8')
(project/'CHANGELOG_3.94.txt').write_text('StudyPlanner 3.94\n\n- Detects the Digital Teacher Sortable result container when it is outside the .drag-n-drop task root.\n- Resolves globally marked drop targets during the verified drag-and-drop operation.\n- Preserves root-local target detection and nested-target filtering.\n',encoding='utf-8')
print('Applied StudyPlanner 3.94 Sortable drop-target fix')
