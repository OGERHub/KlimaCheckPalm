/* Learning content, independent of simulation settings and access rights. */
'use strict';
globalThis.KCLernpfade = (() => {
 const DE_EN = ['de', 'en'];
 const interfaceLanguage=()=>globalThis.KCSprache?.sprache?.()==='en'?'en':'de';
 const editorText=(key,args)=>globalThis.KCSprache?.t('ui.learning.editor.'+key,args)??key;
 const editorError=(key,args)=>Object.assign(Error(editorText(key,args)),{code:key});
 const ACTIONS = ['ansehen', 'baum', 'rechteck', 'vergleichen', 'planen', 'messen'];
 const lernbilder=new Set(['kursort','kursesensor','kurszeit','kursvergleich']);
 const imageName = /^[a-f0-9]{64}\.png$/;
 const clone = value => JSON.parse(JSON.stringify(value));
 const text = value => value?.[globalThis.KCSprache?.sprache?.()]?.trim() || value?.de?.trim() || value?.en?.trim() || '';
 const message = (key, fallback, args) => {
  const value = globalThis.KCSprache?.t('ui.learning.'+key,args);
  return value == null || value==='ui.learning.'+key ? fallback : value;
 };
 function dialog(inhalt){
  return {
   titel: inhalt.titel, einleitung: inhalt.einleitung,
   schritte: inhalt.schritte.map(s => ({
    baustein:s.id, titel:s.titel, text:s.auftrag, abschluss:s.beleg,
    grafik:s.grafik, aktionen:s.aktionen,
   })),
  };
 }
 function markdown(path,language=interfaceLanguage()){
  const filled = DE_EN.filter(lang => path.titel[lang].trim());
  const languages = filled.length ? filled : [language];
  return languages.map(lang=>[
   '# '+lang.toUpperCase()+': '+(path.titel[lang]||editorText('untitled_path')), '', path.einleitung[lang], '',
   ...path.schritte.flatMap(s=>[
    '## '+s.id+': '+(s.titel[lang]||editorText('untitled_step')),
    ...(lang===languages[0]&&s.grafik?[(lang==='de'?'> Grafik: ': '> Illustration: ')+s.grafik]:[]),
    ...(lang===languages[0]&&s.aktionen.length?[(lang==='de'?'> Aktionen: ': '> Actions: ')+s.aktionen.join(', ')]:[]),
    '',s.auftrag[lang],'',...(s.beleg[lang]?[lang==='de'?'### Beleg':'### Evidence','',s.beleg[lang],'']:[]),
   ]),
  ].join('\n')).join('\n').trim()+'\n';
 }
 function markdownLesen(source, vorher, graphics){
  const path={titel:{de:'',en:''},einleitung:{de:'',en:''},schritte:[]};
  const parsed={de:[],en:[]};
  let lang, step, field, lines=[];
  function flush(){
   if(lang){const value=lines.join('\n').trim();if(step)step[field]=value;else path.einleitung[lang]=value}
   lines=[];
  }
  const input=source.replace(/^\uFEFF/,'').replace(/\r\n?/g,'\n').replace(/^---\n[\s\S]*?\n---\n/,'');
  for(const line of input.split('\n')){
   const course=line.match(/^# (DE|EN):[ \t]*(.+)$/);
   if(course){flush();lang=course[1].toLowerCase();if(path.titel[lang])throw editorError('md_duplicate_title');
    path.titel[lang]=course[2].trim();step=null;continue}
   const heading=line.match(/^## ([a-z0-9_]{1,48}):[ \t]*(.+)$/);
   if(heading&&lang){flush();step={id:heading[1],titel:heading[2].trim()};parsed[lang].push(step);field='auftrag';continue}
   if(step&&/^### (Beleg|Evidence)\s*$/.test(line)){
    if(field==='beleg')throw editorError('md_duplicate_evidence',{step:step.id});
    flush();field='beleg';continue;
   }
   const option=line.match(/^> (Grafik|Illustration|Aktionen|Actions):\s*(.*?)\s*$/);
   if(option&&step&&field==='auftrag'&&!lines.some(v=>v.trim())){
    if(option[1]==='Grafik'||option[1]==='Illustration')step.grafik=option[2];else step.aktionen=option[2]?option[2].split(',').map(s=>s.trim()):[];
    continue;
   }
   if(!lang&&line.trim())throw editorError('md_title');
   lines.push(line);
  }
  flush();
  const languages=DE_EN.filter(l=>path.titel[l]);
  if(!languages.length)throw editorError('md_title');
  const steps=parsed[languages[0]];
  if(!steps.length||steps.length>16||new Set(steps.map(s=>s.id)).size!==steps.length)
   throw editorError('md_steps');
  for(const l of languages){
   if(path.titel[l].length>100||path.einleitung[l].length>2000)
    throw editorError('md_intro',{language:l.toUpperCase()});
   if(parsed[l].length!==steps.length||parsed[l].some((s,i)=>s.id!==steps[i].id))
    throw editorError('md_order');
  }
  for(const [i,step] of steps.entries()){
   const old=vorher.schritte.find(s=>s.id===step.id);
   const out={id:step.id,grafik:step.grafik??old?.grafik??'',aktionen:step.aktionen??old?.aktionen??[]};
   if(!graphics.includes(out.grafik)&&!imageName.test(out.grafik))throw editorError('md_graphic',{step:step.id});
   if(new Set(out.aktionen).size!==out.aktionen.length||out.aktionen.some(a=>!ACTIONS.includes(a)))throw editorError('md_action',{step:step.id});
   for(const [field,max] of [['titel',100],['auftrag',2000],['beleg',1000]]){
    out[field]={de:'',en:''};
    for(const l of languages){
     const value=parsed[l][i][field]||'';
     if((field!=='beleg'&&!value)||value.length>max)
      throw editorError('md_step',{field:editorText({titel:'step_title',auftrag:'task',beleg:'evidence'}[field]),step:step.id,language:l.toUpperCase(),limit:max});
     out[field][l]=value;
    }
   }
   path.schritte.push(out);
  }
  return path;
 }
 function node(tag, label, parent){
  const n=document.createElement(tag);
  if(label!=null)n.textContent=label;
  parent?.append(n);
  return n;
 }
 function button(parent, label, action){
  const n=node('button',label,parent);
  n.type='button';n.onclick=action;return n;
 }
 function select(parent, label, pairs, selected=''){
  const n=node('select',null,node('label',label+' ',parent));
  for(const [key,value] of pairs)n.append(new Option(value,key));
  n.value=selected;
  return n;
 }
 function inhaltRendern(root,markdownText){
  root.replaceChildren();
  let list=null,paragraph=null;
  const inline=(target,part)=>{
   const tokens=/(!?\[([^\]\n]+)\]\(([^\s()]+)\)|\*\*([^*\n]+)\*\*|\x60([^\x60\n]+)\x60|\*([^*\n]+)\*)/g;
   let start=0;
   for(const m of part.matchAll(tokens)){
    target.append(document.createTextNode(part.slice(start,m.index)));
    if(m[4])node('strong',m[4],target);
    else if(m[6])node('em',m[6],target);
    else if(m[5])node('code',m[5],target);
    else if(m[1].startsWith('!')&&m[3].startsWith('/lernpfad-bild/')&&imageName.test(m[3].split('/').at(-1))&&m[3].split('/').length===3){
     const img=node('img',null,target);img.src=m[3];img.alt=m[2];img.loading='lazy';img.className='ff-lernbild';
    }else if(!m[1].startsWith('!')&&/^https:\/\/[^\s]+$/i.test(m[3])){
     const a=node('a',m[2],target);a.href=m[3];a.rel='noopener noreferrer';a.target='_blank';
    }else target.append(document.createTextNode(m[1]));
    start=m.index+m[1].length;
   }
   target.append(document.createTextNode(part.slice(start)));
  };
  for(const line of markdownText.split('\n')){
   if(!line.trim()){list=null;paragraph=null;continue}
   const item=line.match(/^\s*(?:[-*]|\d+\.)\s+(.+)$/);
   if(item){paragraph=null;const tag=/^\s*\d/.test(line)?'ol':'ul';
    if(list?.localName!==tag)list=node(tag,null,root);inline(node('li',null,list),item[1]);continue}
   list=null;
   if(!paragraph)paragraph=node('p',null,root);else paragraph.append(document.createTextNode(' '));
   inline(paragraph,line);
  }
 }
 function info(root, title, explanation){
  const help=node('details',null,root);help.className='lp-info';
  const trigger=node('summary','i',help);trigger.setAttribute('aria-label',title);trigger.title=title;
  node('p',explanation,help);
  return help;
 }
 function bildURL(graphic){
  const lang=globalThis.KCSprache?.sprache?.()||'de';
  if(imageName.test(graphic))return '/lernpfad-bild/'+graphic;
  if(lernbilder.has(graphic))return '/lernpfad-illustration/'+graphic+'?sprache='+encodeURIComponent(lang);
  return '/groessen/'+encodeURIComponent(graphic)+'.svg?sprache='+encodeURIComponent(lang);
 }
 function illustration(root,graphic){
  const img=node('img',null,root);img.className='lp-illustration';img.loading='lazy';
  img.src=bildURL(graphic);
  img.alt=editorText(imageName.test(graphic)?'uploaded_image':'graphic_'+graphic);
 }
 function fileChooser(root,label,accept){
  const input=node('input',null,root);input.type='file';input.accept=accept;input.hidden=true;
  const trigger=button(root,label,()=>input.click());
  return {input,trigger};
 }
 function uploadControl(root,onImage,onError){
  const {input,trigger}=fileChooser(root,editorText('image_file'),'image/png,image/jpeg');
  input.onchange=async()=>{
   const file=input.files[0];if(!file)return;
   if(file.size>5*1024*1024){onError(editorText('image_limit'));input.value='';return}
   trigger.disabled=true;
   try{
    const response=await fetch('/api/admin/lernpfad/bild',{method:'POST',body:file});
    const data=await response.json();
    if(!response.ok)throw Error(data.message?.text||editorText('image_failed'));
    onImage(data);
   }catch(e){onError(e.name==='TypeError'?editorText('image_failed'):e.message)}finally{input.value='';trigger.disabled=false}
  };
 }
 function field(parent,label,value,max,onChange,rows=0){
  const control=node(rows?'textarea':'input',null,node('label',label,parent));
  control.value=value;control.maxLength=max;
  if(rows)control.rows=rows;
  control.oninput=()=>onChange(control.value);
  return control;
 }
 function downloadMarkdown(source,filename){
  const a=node('a');
  a.href=URL.createObjectURL(new Blob([source],{type:'text/markdown;charset=utf-8'}));
  a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000);
 }
 function formatMarkdown(kind,value){
  if(kind==='bullets'||kind==='ordered'){
   return value.split('\n').map((line,i)=>(kind==='bullets'?'- ':(i+1)+'. ')+line).join('\n');
  }
  if(kind==='link')return '['+value.replace(/\s+/g,' ').trim()+'](https://)';
  const marker=kind==='bold'?'**':'*';
  return value.split('\n').map(line=>line.trim()?marker+line+marker:line).join('\n');
 }
 function highlightMarkdown(root,source){
  root.replaceChildren();
  const tokens=/^ {0,3}(?:#{1,3} .*|> (?:Grafik|Illustration|Aktionen|Actions):.*)|^\s*(?:[-*]|\d+\.)[ \t]+|!?\[[^\]\n]+\]\([^\n)]*\)|\*\*[^*\n]+\*\*|\*[^*\n]+\*|\x60[^\x60\n]+\x60/gm;
  let start=0;
  for(const match of source.matchAll(tokens)){
   root.append(document.createTextNode(source.slice(start,match.index)));
   node('span',match[0],root).className=match[0].trimStart().startsWith('#')?'lp-md-heading':'lp-md-syntax';
   start=match.index+match[0].length;
  }
  root.append(document.createTextNode(source.slice(start)+'\n'));
 }
 function editContent(root,path,graphics,state){
  const modes=node('div',null,root);modes.className='row lp-mode';
  const fields=node('div',null,root);fields.className='lp-form';
  const markdownPanel=node('div',null,root);markdownPanel.className='lp-markdown';
  node('p',editorText('markdown_title_hint'),markdownPanel).className='lp-hint';
  const formatbar=node('div',null,markdownPanel);formatbar.className='row lp-format';
  const code=node('div',null,markdownPanel);code.className='lp-code';
  const mirror=node('pre',null,code);mirror.setAttribute('aria-hidden','true');
  const markdownInput=node('textarea',null,code);
  markdownInput.rows=20;markdownInput.spellcheck=false;markdownInput.wrap='soft';
  markdownInput.setAttribute('aria-label',editorText('markdown_label'));
  function syncScroll(){mirror.scrollTop=markdownInput.scrollTop;mirror.scrollLeft=markdownInput.scrollLeft}
  function updateSource(){
   state.source=markdownInput.value;
   highlightMarkdown(mirror,state.source);
   syncScroll();
  }
  markdownInput.onscroll=syncScroll;
  markdownInput.oninput=updateSource;
  function replaceSelection(value,mode='end',start=markdownInput.selectionStart,end=markdownInput.selectionEnd){
   markdownInput.setRangeText(value,start,end,mode);
   markdownInput.focus();updateSource();
  }
  for(const kind of ['bold','italic','bullets','ordered','link']){
   const b=button(formatbar,editorText('format_'+kind),()=>{
    let start=markdownInput.selectionStart,end=markdownInput.selectionEnd;
    if(kind==='bullets'||kind==='ordered'){
     start=start===0?0:markdownInput.value.lastIndexOf('\n',start-1)+1;
     const lineEnd=markdownInput.value.indexOf('\n',end);
     end=lineEnd===-1?markdownInput.value.length:lineEnd;
    }
    const value=markdownInput.value.slice(start,end)||editorText('format_text');
    const insertion=formatMarkdown(kind,value);
    replaceSelection(insertion,'select',start,end);
    if(kind==='link')markdownInput.setSelectionRange(start+insertion.length-1,start+insertion.length-1);
   });
   if(kind==='bold'||kind==='italic')b.className='lp-format-'+kind;
  }
  const formatHelp=info(formatbar,editorText('format_help_title'),editorText('format_help'));
  node('pre',editorText('example'),formatHelp).className='lp-example';
  const footer=node('div',null,markdownPanel);footer.className='row lp-markdown-actions';
  const status=node('p','',markdownPanel);status.setAttribute('role','status');
  uploadControl(footer,data=>{
   replaceSelection('\n\n!['+editorText('image_alt')+']('+data.url+')\n\n');
   status.textContent=editorText('image_inserted');
  },err=>{status.textContent=err});
  button(footer,editorText('download_md'),()=>downloadMarkdown(markdownInput.value,'klimacheck-lernpfad.md'));
  function applyMarkdown(){
   const updated=markdownLesen(markdownInput.value,path,graphics);
   Object.assign(path,updated);state.source=null;
  }
  const formButton=button(modes,editorText('form'),()=>{
   try{
    if(state.mode==='markdown'&&markdownInput.value!==markdown(path,state.language))applyMarkdown();
    rebuild();
    mode('form');
   }catch(e){status.textContent=e.message}
  });
  const mdButton=button(modes,'Markdown',()=>{
   if(state.mode==='markdown')return;
   markdownInput.value=state.source??markdown(path,state.language);
   updateSource();mode('markdown');
  });
  info(modes,editorText('edit_help_title'),editorText('edit_help'));
  function mode(current){
   state.mode=current;
   fields.hidden=current!=='form';markdownPanel.hidden=current!=='markdown';
   formButton.setAttribute('aria-pressed',String(current==='form'));
   mdButton.setAttribute('aria-pressed',String(current==='markdown'));
   if(current==='markdown')syncScroll();
  }
  function change(target,lang,value){
   target[lang]=value;
   state.source=null;
  }
  let list;
  function rebuild(){
   fields.replaceChildren();
   const lang=state.language;
   const contentLanguage=select(fields,editorText('content_language'),[['de','Deutsch'],['en','English']],lang);
   contentLanguage.onchange=()=>{state.language=contentLanguage.value;rebuild()};
   node('p',editorText('form_hint'),fields).className='lp-hint';
   const intro=node('div',null,fields);
   field(intro,editorText('title'),path.titel[lang],100,value=>change(path.titel,lang,value)).lang=lang;
   field(intro,editorText('introduction'),path.einleitung[lang],2000,value=>change(path.einleitung,lang,value),5).lang=lang;
   list=node('div',null,fields);
   showSteps();
   const add=button(fields,editorText('add_step'),()=>{
    let number=1;while(path.schritte.some(step=>step.id==='step_'+number))number++;
    const step={id:'step_'+number,titel:{de:'',en:''},auftrag:{de:'',en:''},beleg:{de:'',en:''},grafik:'',aktionen:[]};
    path.schritte.push(step);state.open.add(step.id);state.source=null;rebuild();
    const added=list.lastElementChild;
    added.querySelector('input').focus();added.scrollIntoView({block:'nearest'});
   });
   add.disabled=path.schritte.length>=16;
  }
  function showSteps(){
   list.replaceChildren();
   const lang=state.language;
   path.schritte.forEach((s,i)=>{
    const step=node('details',null,list);step.className='lp-step';
    step.open=state.open.has(s.id);
    step.ontoggle=()=>{
     if(step.open)state.open.add(s.id);
     else state.open.delete(s.id);
    };
    const summary=node('summary',null,step);
    const setSummary=()=>{
     const title=s.titel[lang].trim()||text(s.titel)||editorText('untitled_step');
     summary.textContent=(i+1)+'. '+title;
    };
    setSummary();
    const stepFields=node('div',null,step);
    field(stepFields,editorText('step_title'),s.titel[lang],100,value=>{
     change(s.titel,lang,value);setSummary();
    }).lang=lang;
    field(stepFields,editorText('task'),s.auftrag[lang],2000,value=>change(s.auftrag,lang,value),7).lang=lang;
    field(stepFields,editorText('evidence'),s.beleg[lang],1000,value=>change(s.beleg,lang,value),4).lang=lang;
    const extras=node('details',null,step);extras.className='lp-extras';
    extras.open=Boolean(s.grafik||s.aktionen.length);
    node('summary',editorText('optional'),extras);
    const pictures=graphics.map(g=>[g,editorText(g?'graphic_'+g:'none')]);
    if(imageName.test(s.grafik))pictures.push([s.grafik,editorText('uploaded_image')]);
    select(extras,editorText('image'),pictures,s.grafik).onchange=e=>{
     s.grafik=e.target.value;state.source=null;showSteps();
    };
    const imageStatus=node('p','',extras);imageStatus.setAttribute('role','status');
    if(s.grafik)illustration(extras,s.grafik);
    uploadControl(extras,data=>{s.grafik=data.name;state.source=null;showSteps()},err=>{imageStatus.textContent=err});
    const actions=node('fieldset',null,extras);node('legend',editorText('map_actions'),actions);
    for(const action of ACTIONS){
     const n=node('input',null,node('label',message('action.'+
       {ansehen:'view',baum:'tree',rechteck:'unseal',vergleichen:'compare',planen:'plan',messen:'measure'}[action],action),actions));
     n.type='checkbox';n.checked=s.aktionen.includes(action);
     n.onchange=()=>{s.aktionen=ACTIONS.filter(a=>a===action?n.checked:s.aktionen.includes(a));state.source=null};
    }
    const row=node('div',null,step);row.className='row lp-reorder';
    for(const [offset,label] of [[-1,'move_up'],[1,'move_down']]){
     const b=button(row,editorText(label),()=>{
      [path.schritte[i],path.schritte[i+offset]]=[path.schritte[i+offset],path.schritte[i]];
      state.source=null;showSteps();list.children[i+offset].querySelector('summary').focus();
     });
     b.disabled=!path.schritte[i+offset];
    }
    button(row,editorText('remove_step'),()=>{
     path.schritte.splice(i,1);state.open.delete(s.id);state.source=null;rebuild();
    }).disabled=path.schritte.length===1;
   });
  }
  rebuild();
  if(state.mode==='markdown'){
   markdownInput.value=state.source??markdown(path,state.language);
   updateSource();
  }
  mode(state.mode);
  return ()=>{if(state.mode==='markdown')applyMarkdown()};
 }
 function bibliothek(root,{templates,graphics,custom,speichern}){
  root.replaceChildren();
  const library=node('div',null,root);library.className='lp-library';
  const status=node('p','',root);status.className='lp-status';status.setAttribute('role','status');
  const editor=node('div',null,root);editor.className='lp-editor';
  const drafts=Object.create(null),views=Object.create(null);
  const templateIds=Object.keys(templates);
  const starter=templates.hotspot?'hotspot':templateIds[0];
  const defaultMode=new URLSearchParams(globalThis.location?.hash.slice(1)).get('editor')==='markdown'?'markdown':'form';
  let active=Object.keys(custom)[0]||'',templateId=starter,templatesOpen=false,notice=null,saving=false;
  const label=p=>text(p.titel)||editorText('untitled_path');
  const say=key=>{notice=key;status.textContent=''};
  function showError(err){notice=null;status.textContent=err.message}
  function add(inhalt){
   let n=1;while(custom['lernpfad_'+n]||drafts['lernpfad_'+n])n++;
   active='lernpfad_'+n;drafts[active]=inhalt;show();
   editor.scrollIntoView({block:'start'});editor.querySelector('h3').focus({preventScroll:true});
  }
  function empty(){
   return {titel:{de:'',en:''},einleitung:{de:'',en:''},schritte:[
    {id:'step_1',titel:{de:'',en:''},auftrag:{de:'',en:''},beleg:{de:'',en:''},grafik:'',aktionen:[]},
   ]};
  }
  function showLibrary(){
   library.replaceChildren();
   const all={...custom,...drafts};
   const existing=node('div',null,library);existing.className='lp-open';
   select(existing,editorText('existing'),[['',editorText('choose_path')],
    ...Object.entries(all).map(([id,path])=>[id,label(path)+(id in custom?'':' · '+editorText('draft'))])],active)
    .onchange=e=>{active=e.target.value;say();showEditor()};
   const create=node('div',null,library);create.className='lp-create';
   const blank=node('div',null,create);
   node('h3',editorText('start_blank'),blank);
   button(blank,editorText('create_path'),()=>{say();add(empty())});
   if(starter){
    const choices=node('details',null,create);choices.className='lp-templates';choices.open=templatesOpen;
    node('summary',editorText('browse_templates'),choices);
    node('p',editorText('template_help'),choices).className='lp-hint';
    choices.ontoggle=()=>{templatesOpen=choices.open};
    const selectTemplate=select(choices,editorText('template'),
     templateIds.map(id=>[id,label(templates[id])]),templateId);
    const preview=node('div',null,choices);preview.className='lp-template-preview';
    const actionRow=node('div',null,choices);actionRow.className='row';
    function showTemplate(){
     preview.replaceChildren();
     const path=templates[templateId];
     node('h4',label(path),preview);
     inhaltRendern(node('div',null,preview),text(path.einleitung));
     const steps=node('ol',null,preview);
     const firstIllustrated=path.schritte.find(step=>step.grafik);
     for(const step of path.schritte){
      const details=node('details',null,node('li',null,steps));
      details.open=step===firstIllustrated;
      node('summary',text(step.titel),details);
      if(step.grafik)illustration(details,step.grafik);
      inhaltRendern(node('div',null,details),text(step.auftrag));
      const evidence=text(step.beleg);
      if(evidence)inhaltRendern(node('div',null,details),evidence);
     }
    }
    selectTemplate.onchange=()=>{templateId=selectTemplate.value;showTemplate()};
    button(actionRow,editorText('copy_template'),()=>{
     say('copied');add(clone(templates[templateId]));
    });
    button(actionRow,editorText('download_template'),()=>
     downloadMarkdown(markdown(templates[templateId]),templateId+'.md'));
    showTemplate();
   }
   const importCard=node('div',null,create);
   node('h3',editorText('import'),importCard);
   const help=info(importCard,editorText('import_help_title'),editorText('import_help'));
   node('pre',editorText('example'),help).className='lp-example';
   button(help,editorText('download_example'),()=>downloadMarkdown(editorText('example')+'\n','klimacheck-beispiel.md'));
   const {input}=fileChooser(importCard,editorText('import_file'),'.md,.qmd');
   input.onchange=async()=>{
    const file=input.files[0];if(!file)return;
    try{
     if(file.size>256*1024)throw editorError('file_limit');
     const path=markdownLesen(await file.text(),empty(),graphics);
     say('imported');add(path);
    }catch(e){showError(e.code?e:editorError('file_failed'))}finally{input.value=''}
   };
  }
  function showEditor(){
   editor.replaceChildren();
   const id=active;
   const source=drafts[id]||custom[id];
   if(!source)return;
   const path=drafts[id]??=clone(source);
   const state=views[id]??={mode:defaultMode,source:null,open:new Set([path.schritte[0]?.id]),
    language:path.titel.de&&!path.titel.en?'de':path.titel.en&&!path.titel.de?'en':interfaceLanguage()};
   const heading=node('div',null,editor);heading.className='row lp-editor-heading';
   node('h3',editorText('editing'),heading).tabIndex=-1;
   const saveFeedback=node('p',notice?editorText(notice):'',heading);
   saveFeedback.className='lp-save-feedback';saveFeedback.setAttribute('role','status');
   const save=button(heading,editorText('save'),async()=>{
    if(saving)return;
    saving=true;save.disabled=true;
    try{
     applyEditor();
     validateForm(path);
     const submitted=clone(path);
     const saved=await speichern(id,submitted);
     Object.assign(custom,saved);
     say('saved');
     show();
    }catch(e){saveFeedback.textContent=e.name==='TypeError'?editorText('save_failed'):e.message}finally{saving=false;save.disabled=false}
   });
   save.className='haupt';
   const applyEditor=editContent(node('div',null,editor),path,graphics,state);
  }
  function show(){showLibrary();showEditor()}
  show();
  return {spracheWechseln:show};
 }
 function validateForm(path){
  const languages=DE_EN.filter(lang=>path.titel[lang].trim());
  if(!languages.length)throw editorError('need_title');
  for(const lang of languages){
   const index=path.schritte.findIndex(step=>!step.titel[lang].trim()||!step.auftrag[lang].trim());
   if(index!==-1)throw editorError('step_incomplete',{step:index+1,language:lang.toUpperCase()});
  }
 }
 function verwalten(root, {templates, projects, custom, binding, api, profilId}){
  root.replaceChildren();
  const status=node('p','',root);status.setAttribute('role','status');
  const form=node('div',null,root);
  let pref=clone(binding||{id:'',projekt:'',basis:null,massnahme:null}), antwort=0;
  const name=path=>text(path.titel)||path.titel.de||path.titel.en;
  function show(){
   const req=++antwort;
   status.textContent='';
   form.replaceChildren();
   const all={...templates,...custom};
   const path=all[pref.id];
   const id=select(form,editorText('assignment_path'),[['',editorText('none')],...Object.entries(all).map(([k,p])=>[k,name(p)||k])],pref.id);
   id.onchange=()=>{pref.id=id.value;delete pref.aktionen;show()};
   if(!path)return;
   const project=select(form,editorText('assignment_project'),[['',editorText('assignment_choose_project')],...Object.entries(projects)],pref.projekt);
   if(pref.projekt&&!project.value)project.append(new Option(pref.projekt,pref.projekt,false,true));
   project.onchange=()=>{Object.assign(pref,{projekt:project.value,basis:null,massnahme:null});show()};
   const fields=node('div',null,form);fields.className='row';
   node('small',editorText('assignment_pair_hint'),form);
   {
    const baseline=select(fields,editorText('assignment_baseline'),[['',editorText('assignment_choose_run')]],pref.basis||'');
    const intervention=select(fields,editorText('assignment_intervention'),[['',editorText('assignment_choose_run')]],pref.massnahme||'');
    const forProject=pref.projekt;
    for(const [field,key] of [[baseline,'basis'],[intervention,'massnahme']]){
     field.disabled=!forProject;
     field.onchange=()=>{pref[key]=field.value||null;checkPair()};
    }
    const checkPair=async()=>{
     const [a,b]=[pref.basis,pref.massnahme];
     if(!a||!b){status.textContent=path.schritte.some(s=>(pref.aktionen?.[s.id]??s.aktionen).includes('vergleichen'))?editorText('assignment_choose_pair'):'';return}
     try{
      const answer=await api('/api/admin/lernpfad/paar?'+new URLSearchParams({projekt:forProject,basis:a,massnahme:b}));
      if(req!==antwort||a!==pref.basis||b!==pref.massnahme)return;
      status.textContent=answer.fehler?message(answer.fehler,editorText('assignment_pair_unavailable')): editorText('assignment_pair_ready');
     }catch(e){if(req===antwort)status.textContent=e.message}
    };
    if(forProject)api('/api/faelle?'+new URLSearchParams({standort:forProject,sprache:globalThis.KCSprache?.sprache?.()||'de'})).then(runs=>{
     if(req!==antwort)return;
     for(const [field,key] of [[baseline,'basis'],[intervention,'massnahme']]){
      for(const r of runs.filter(f=>f.modus==='oberflaeche'&&f.status?.zustand==='fertig'))
       field.append(new Option(r.titel||r.fall,r.fall));
      if(pref[key]&&![...field.options].some(o=>o.value===pref[key]))field.append(new Option(pref[key],pref[key]));
      field.value=pref[key]||'';
     }
     checkPair();
    }).catch(e=>{if(req===antwort)status.textContent=e.message});
   }
   const access=node('details',null,form);
   node('summary',editorText('assignment_to_account'),access);
   button(access,editorText('assignment_load_accounts'),async()=>{
    try{
     const [konfig,data]=await Promise.all([api('/api/admin/profile'),api('/api/admin/zugaenge')]);
     const saved=konfig.konfiguration.profile[profilId]?.darstellung.lernpfad;
     if(!saved||['id','projekt','basis','massnahme'].some(k=>saved[k]!==pref[k])){
      status.textContent=editorText('assignment_save_first');return;
     }
     if(!Array.isArray(data.zugaenge)){status.textContent=editorText('assignment_use_accounts');return}
     access.querySelector('.learning-accounts')?.remove();
     const options=node('div',null,access);options.className='learning-accounts';
     const accounts=data.zugaenge.filter(z=>z.aktiv);
     const user=select(options,editorText('assignment_account'),[['',editorText('assignment_choose_account')],...accounts.map(z=>[z.login,z.login])]);
     const result=node('p','',options);result.setAttribute('role','status');
     const preview=button(options,editorText('assignment_view_as'),async()=>{
      try{await api('/api/admin/ansicht',{login:user.value});location.href='/'}catch(e){result.textContent=e.message}
     });
     preview.disabled=true;
     async function accessCheck(){
      const login=user.value;preview.disabled=true;
      if(!login){result.textContent='';return}
      const z=accounts.find(a=>a.login===login);
      try{
       const check=await api('/api/admin/lernpfad/zugang',{profil:profilId,login});   // Login im Rumpf, nicht in der URL
       if(user.value!==login)return;
       result.textContent={project_unavailable:editorText('assignment_project_unavailable'),
        missing_pair:editorText('assignment_missing_pair'),
        incompatible_runs:editorText('assignment_pair_unavailable'),no_assignment:editorText('assignment_save_first')}[check.fehler]
        ||editorText('assignment_account_ready');
       preview.disabled=z.profil!==profilId;
      }catch(e){if(user.value===login)result.textContent=e.message}
     }
     user.onchange=accessCheck;
     button(options,editorText('assignment_assign_profile'),async()=>{
      if(!user.value)return;
      try{
       const updated=await api('/api/admin/zugaenge',{aktion:'zugang_aendern',daten:{login:user.value,profil:profilId},revision:data.revision});
       data.revision=updated.revision;accounts.find(a=>a.login===user.value).profil=profilId;
       status.textContent=editorText('assignment_profile_assigned',{account:user.value});await accessCheck();
      }catch(e){result.textContent=e.message}
     });
    }catch(e){status.textContent=e.message}
   });
   const a=node('a',editorText('assignment_open_library'),form);a.href='/admin#tab=lernpfade';
  }
  show();
  return {lesen:()=>pref.id?clone(pref):null};
 }
 return {dialog,message,text,bibliothek,verwalten,markdown,markdownLesen,inhaltRendern,imageName,bildURL,formatMarkdown};
})();
