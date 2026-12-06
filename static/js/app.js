(function(){
  'use strict';
  const $ = id => document.getElementById(id);
  const state = {mode:'sample',graph:'main',model:null,result:null,step:0,timer:null,catalog:[],selectedFile:null,preview:null};
  const nodes = {
    tabs:document.querySelectorAll('.tab-button'),graphTabs:document.querySelectorAll('.mini-tab'),
    upload:$('upload-file'),drop:$('dropzone'),cat:$('sample-category'),sample:$('sample-file'),
    analyze:$('analyze-btn'),preview:$('sample-preview'),slider:$('step-slider'),
    trace:$('trace-body'),view:$('transcript-view'),graph:$('dfa-graph')
  };
  function setMessage(message,isError=false){$('input-message').textContent=message;$('input-message').classList.toggle('error',isError);}
  function option(value,label){const e=document.createElement('option');e.value=value;e.textContent=label;return e;}
  function showMode(mode){
    stopPlay();state.mode=mode;
    for(const tab of nodes.tabs){const selected=tab.dataset.mode===mode;tab.classList.toggle('active',selected);tab.setAttribute('aria-selected',selected?'true':'false');}
    for(const id of ['upload','paste','sample'])$('panel-'+id).classList.toggle('hidden',id!==mode);
    setMessage(mode==='upload'?'Raw bytes and CRLF will be preserved':mode==='paste'?'Choose line-ending treatment before analysis':'Choose a sample to begin');
  }
  function friendlyFileSize(size){return size<1024?`${size} B`:`${(size/1024).toFixed(1)} KB`;}
  function handleFile(file){
    if(!file)return;
    if(!file.name.toLowerCase().endsWith('.txt')){setMessage('Please select a .txt file.',true);return;}
    if(file.size>1024*1024){setMessage('The file must be 1 MiB or smaller.',true);return;}
    state.selectedFile=file;$('selected-file-name').textContent=file.name;$('selected-file-size').textContent=friendlyFileSize(file.size);
    $('selected-file').classList.remove('hidden');setMessage('File ready: '+file.name);
  }
  function selectSampleCategory(){
    const category=state.catalog.find(cat=>cat.key===nodes.cat.value);
    nodes.sample.replaceChildren();
    if(!category||!category.samples.length){nodes.sample.add(option('','No samples'));return;}
    for(const sample of category.samples)nodes.sample.add(option(sample.id,sample.label));
    loadPreview();
  }
  async function loadPreview(){
    const id=nodes.sample.value;if(!id)return;
    nodes.preview.textContent='Loading sample…';$('sample-bytes').textContent='—';
    try{
      const response=await fetch(`/api/sample-preview?id=${encodeURIComponent(id)}`);
      const payload=await response.json();
      if(!response.ok)throw new Error(payload.error||'Sample unavailable');
      if(nodes.sample.value!==id)return;
      state.preview=payload;
      nodes.preview.textContent=payload.content;
      $('sample-bytes').textContent=friendlyFileSize(new TextEncoder().encode(payload.content).length);
    }catch(error){nodes.preview.textContent='Could not load sample preview.';setMessage(error.message,true);}
  }
  async function init(){
    for(const tab of nodes.tabs)tab.addEventListener('click',()=>showMode(tab.dataset.mode));
    for(const tab of nodes.graphTabs)tab.addEventListener('click',()=>setGraph(tab.dataset.graph));
    nodes.drop.addEventListener('click',()=>nodes.upload.click());
    nodes.drop.addEventListener('keydown',e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();nodes.upload.click();}});
    for(const name of ['dragover','dragenter'])nodes.drop.addEventListener(name,e=>{e.preventDefault();nodes.drop.classList.add('dragover');});
    for(const name of ['dragleave','drop'])nodes.drop.addEventListener(name,e=>{e.preventDefault();nodes.drop.classList.remove('dragover');});
    nodes.drop.addEventListener('drop',e=>handleFile(e.dataTransfer.files[0]));
    nodes.upload.addEventListener('change',()=>handleFile(nodes.upload.files[0]));
    nodes.cat.addEventListener('change',selectSampleCategory);
    nodes.sample.addEventListener('change',loadPreview);
    nodes.analyze.addEventListener('click',runAnalysis);
    $('prev-btn').addEventListener('click',()=>{stopPlay();setStep(state.step-1);});
    $('next-btn').addEventListener('click',()=>{stopPlay();setStep(state.step+1);});
    $('play-btn').addEventListener('click',togglePlay);
    nodes.slider.addEventListener('input',()=>{stopPlay();setStep(Number(nodes.slider.value));});
    $('export-txt')?.addEventListener('click',()=>downloadReport('text'));
    $('export-json')?.addEventListener('click',()=>downloadReport('json'));
    try{
      const [m,s]=await Promise.all([fetch('/api/meta'),fetch('/api/samples')]);
      if(!m.ok||!s.ok)throw new Error('Could not load application metadata.');
      state.model=await m.json();state.catalog=(await s.json()).categories;
      nodes.cat.replaceChildren();
      for(const cat of state.catalog)nodes.cat.add(option(cat.key,`${cat.label} (${cat.samples.length})`));
      selectSampleCategory();renderGraph();
    }catch(error){setMessage('Cannot connect to Flask: '+error.message,true);}
  }
  function fetchForm(){
    const form=new FormData();form.append('source',state.mode);
    if(state.mode==='sample')form.append('sample_id',nodes.sample.value);
    if(state.mode==='paste'){
      form.append('transcript_text',$('paste-input').value);
      form.append('line_endings',$('paste-crlf').checked?'crlf':'preserve');
    }
    if(state.mode==='upload'&&state.selectedFile)form.append('transcript',state.selectedFile,state.selectedFile.name);
    return form;
  }
  async function runAnalysis(){
    stopPlay();nodes.analyze.disabled=true;nodes.analyze.querySelector('span').textContent='Analyzing…';setMessage('Processing transcript locally…');
    try{
      const response=await fetch('/api/analyze',{method:'POST',body:fetchForm()});
      let payload;try{payload=await response.json();}catch(_){throw new Error('The server returned an unreadable response.');}
      if(!response.ok)throw new Error(payload.error||`Analysis failed (HTTP ${response.status}).`);
      state.result=payload;state.graph='main';state.step=0;
      for(const tab of nodes.graphTabs){const checked=tab.dataset.graph==='main';tab.classList.toggle('active',checked);tab.setAttribute('aria-selected',checked?'true':'false');}
      updateSummary();populateTrace();populateTranscript();populateAnomaly();refreshTimeline();
      if($('export-txt')) $('export-txt').disabled=false;
      if($('export-json')) $('export-json').disabled=false;
      setMessage(`Analysis complete · ${payload.analysis.status}`);
      // Reveal the verdict without abruptly scrolling the user away from the input.
    }catch(error){setMessage(error.message,true);}
    finally{nodes.analyze.disabled=false;nodes.analyze.querySelector('span').textContent='Run analysis';}
  }
  function updateSummary(){
    const {analysis:a,metrics:m}=state.result,card=$('status-card');
    card.className='result-status '+a.status.toLowerCase();
    $('status-symbol').textContent=a.status==='ACCEPTED'?'✓':a.status==='REJECTED'?'×':'◷';
    $('status-value').textContent=a.status;
    $('status-description').textContent=a.status==='ACCEPTED'?'Session reached the accepting state q12.':a.status==='REJECTED'?'Invalid transition detected; see anomaly details.':'Input ended before reaching the accepting state.';
    $('metric-steps').textContent=String(m.transitions);$('metric-state').textContent=a.final_state;
    $('metric-state-name').textContent=state.model?.smtp?.states[a.final_state]||'SMTP DFA';
    $('metric-lines').textContent=String(m.physical_lines);$('summary-source').textContent=a.source;
    const e=m.line_endings;$('summary-ending').textContent=`CRLF ${e.crlf} · LF ${e.bare_lf} · CR ${e.bare_cr}`;
    $('trace-counter').textContent=`${a.trace.length} steps`;
  }
  function makeCell(text,extraClass){const td=document.createElement('td');td.textContent=String(text);if(extraClass)td.className=extraClass;return td;}
  function populateTrace(){
    nodes.trace.replaceChildren();
    const trace=state.result.analysis.trace;
    if(!trace.length){const tr=document.createElement('tr');const td=makeCell('No symbols were recognized.','empty-trace');td.colSpan=4;tr.append(td);nodes.trace.append(tr);return;}
    trace.forEach((item,i)=>{
      const tr=document.createElement('tr');tr.className='clickable'+(item.to_state==='qT'?' bad-row':'');tr.dataset.step=String(i+1);
      tr.append(makeCell(String(item.step).padStart(2,'0')),makeCell(item.line),makeCell(item.symbol,'code-strong'),makeCell(`${item.from_state} → ${item.to_state}`));
      tr.addEventListener('click',()=>{stopPlay();setGraph('main');setStep(i+1);document.getElementById('visualization').scrollIntoView({behavior:'smooth',block:'start'});});
      nodes.trace.append(tr);
    });
  }
  function splitTranscript(text){
    const lines=text.split(/\r\n|\n|\r/);
    if(lines.length>1&&lines[lines.length-1]==='')lines.pop();
    return lines;
  }
  function populateTranscript(){
    nodes.view.replaceChildren();
    const raw=state.result.transcript;const lines=splitTranscript(raw);
    for(let i=0;i<lines.length;i++){
      const row=document.createElement('div');row.className='source-line';row.dataset.line=String(i+1);
      const number=document.createElement('span');number.className='source-number';number.textContent=String(i+1).padStart(2,'0');
      const content=document.createElement('span');content.className='source-value';content.textContent=lines[i]||' ';
      row.append(number,content);nodes.view.append(row);
    }
  }
  function populateAnomaly(){
    const result=state.result.analysis;
    $('anomaly-panel').classList.toggle('hidden',!result.anomaly);
    $('incomplete-panel').classList.toggle('hidden',result.status!=='INCOMPLETE');
    if(result.anomaly){
      const a=result.anomaly;$('anomaly-title').textContent=a.type;
      $('anomaly-message').textContent=a.explanation;
      $('anomaly-details').textContent=`Step ${a.step} · Line ${a.line} · ${a.previous_state} → qT\nReceived: ${a.received_symbol}\nExpected: ${(a.expected_symbols||[]).join(', ')||'(none)'}`;
    }
    if(result.status==='INCOMPLETE')$('incomplete-message').textContent=`Stopped in ${result.final_state}. Expected: ${(result.expected_at_eof||[]).join(', ')||'(none)'}.`;
  }
  function currentSteps(){if(!state.result)return [];return state.graph==='main'?state.result.analysis.trace:state.result.analysis.eod_trace;}
  function setGraph(graph){
    stopPlay();state.graph=graph;state.step=0;
    for(const tab of nodes.graphTabs){const checked=tab.dataset.graph===graph;tab.classList.toggle('active',checked);tab.setAttribute('aria-selected',checked?'true':'false');}
    refreshTimeline();
  }
  function setStep(step){
    const steps=currentSteps();state.step=Math.min(Math.max(0,step),steps.length);refreshTimeline();
  }
  function refreshTimeline(){
    const steps=currentSteps(),max=steps.length;
    nodes.slider.max=String(max);nodes.slider.value=String(Math.min(state.step,max));nodes.slider.disabled=max===0;
    $('prev-btn').disabled=state.step===0;$('next-btn').disabled=state.step>=max;
    $('play-btn').disabled=max===0;$('step-count').textContent=`${state.step} / ${max}`;
    if(state.result){
      if(state.graph==='main'){
        if(state.step===0){$('step-description').textContent='Initial state — awaiting SERVER_READY.';$('step-transition').textContent='q0 · Connect';}
        else{
          const s=steps[state.step-1];
          $('step-description').textContent=`Line ${s.line}: ${s.symbol}${s.to_state==='qT'?' — invalid transition':''}`;
          $('step-transition').textContent=`${s.from_state} → ${s.to_state}`;
        }
      }else{
        if(!max){$('step-description').textContent='No message-body bytes were scanned in this session.';$('step-transition').textContent='d0 · Start';}
        else if(state.step===0){$('step-description').textContent=state.result.analysis.eod_total>max?`Showing the most recent ${max} of ${state.result.analysis.eod_total} byte transitions.`:'Start of message-boundary byte trace.';$('step-transition').textContent=steps[0].from_state;}
        else{
          const b=steps[state.step-1];$('step-description').textContent=`Byte ${b.index}, line ${b.line}: ${b.byte_display} → ${b.byte_class}${b.priming?' (354 priming)':''}`;
          $('step-transition').textContent=`${b.from_state} → ${b.to_state}`;
        }
      }
    }else{$('step-description').textContent='Load a transcript and run the analysis to inspect DFA transitions.';$('step-transition').textContent=state.graph==='main'?'q0 · Connect':'d0 · Start';}
    renderGraph();highlightRows();
  }
  function renderGraph(){if(!state.model)return;window.ALTGraph.render(nodes.graph,state.graph,state.model,currentSteps(),state.step);}
  function highlightRows(){
    if(!state.result)return;
    for(const tr of nodes.trace.querySelectorAll('tr[data-step]'))tr.classList.toggle('active-row',state.graph==='main' && Number(tr.dataset.step)===state.step);
    for(const div of nodes.view.querySelectorAll('div.source-line'))div.classList.remove('highlight-line','bad-line');
    const steps=currentSteps();
    if(state.step===0 || !steps.length)return;
    const item=steps[state.step-1];
    const line=nodes.view.querySelector(`div.source-line[data-line="${item.line}"]`);
    if(line){line.classList.add(item.to_state==='qT'?'bad-line':'highlight-line');}
  }
  function togglePlay(){
    if(state.timer!==null){stopPlay();return;}
    const max=currentSteps().length;if(!max)return;
    if(state.step>=max)state.step=0;
    $('play-btn').innerHTML='Ⅱ <span>Pause trace</span>';
    state.timer=setInterval(()=>{if(state.step>=max){stopPlay();return;}setStep(state.step+1);},state.graph==='eod'?120:700);
  }
  function stopPlay(){if(state.timer!==null){clearInterval(state.timer);state.timer=null;}$('play-btn').innerHTML='▶ <span>Play trace</span>';}
  function downloadReport(type){
    if(!state.result)return;
    const text=state.result.reports[type];if(!text)return;
    const name=(state.result.analysis.source||'session').replace(/\.[^.]+$/,'').replace(/[^\w.-]+/g,'_').slice(0,56)||'session';
    const blob=new Blob([text],{type:type==='json'?'application/json;charset=utf-8':'text/plain;charset=utf-8'});
    const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=`${name}_report.${type==='json'?'json':'txt'}`;
    document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1000);
  }
  init();
})();