(function () {
  'use strict';
  const NS = 'http://www.w3.org/2000/svg';
  const mainPositions = {
    qT:[75,85], q14:[355,85], q10:[570,85], q11:[840,85], 
    q12:[1025,85], q0:[100,256],q1:[276,256],q2:[452,256],
    q3:[628,256],q4:[804,256],q5:[980,256], q9:[157,423],
    q8:[355,423],q13:[553,423],q7:[755,423],q6:[964,423]
  };
  const eodPositions = {d0:[95,242],d1:[277,242],d2:[460,242],d3:[643,242],d4:[827,242],d5:[1010,242]};
  const eodCaption = {d0:'START',d1:'CR',d2:'CR LF',d3:'CR LF .',d4:'CR LF . CR',d5:'COMPLETE'};
  function svgEl(tag, attrs = {}, text) {
    const el = document.createElementNS(NS, tag);
    for (const [key, value] of Object.entries(attrs)) el.setAttribute(key, String(value));
    if (text !== undefined) el.textContent = text;
    return el;
  }
  function edgePath(from, to, positions, mode, isMuted = false) {
    const a = positions[from], b = positions[to];
    if (!a || !b) return '';
    const radius = mode === 'main' ? 26 : 29;
    if (from === to) {
      const [x,y] = a;
      return `M ${x+12} ${y-23} C ${x+49} ${y-87}, ${x-50} ${y-87}, ${x-12} ${y-23}`;
    }
    const dx=b[0]-a[0],dy=b[1]-a[1],length=Math.hypot(dx,dy)||1;
    const ux=dx/length,uy=dy/length;
    const x1=a[0]+ux*radius,y1=a[1]+uy*radius,x2=b[0]-ux*(radius+7),y2=b[1]-uy*(radius+7);
    if (mode==='eod' && dy===0 && dx>0 && !isMuted) return `M ${x1} ${y1} L ${x2} ${y2}`;
    const curv = mode==='eod' ? (dx<0 ? -80 : 22) :
      (Math.abs(dx)>235 ? (dx<0 ? -37 : 39) : Math.abs(dy)>100 ? 19 : 0);
    const midx=(x1+x2)/2, midy=(y1+y2)/2;
    return `M ${x1} ${y1} Q ${midx - uy*curv} ${midy + ux*curv} ${x2} ${y2}`;
  }
  function baseEdges(mode, model) {
    const edges=[];
    for (const [state, transitions] of Object.entries(model.transitions || {})) {
      for (const [symbol,to] of Object.entries(transitions)) {
        if (mode==='main' && state==='qT') continue;
        if (mode==='eod') {
          if (state==='d5' || to===state || to==='d0' || (state==='d4' && to==='d1')) continue;
          if (!['CR','LF','DOT'].includes(symbol)) continue;
        }
        if (!edges.some(e=>e.from===state&&e.to===to)) edges.push({from:state,to,symbol});
      }
    }
    return edges;
  }
  function defs(svg) {
    const d=svgEl('defs');
    for (const [name,color] of [['arrow-muted','#395e6e'],['arrow-active','#77edca'],['arrow-invalid','#ff888b']]) {
      const m=svgEl('marker',{id:name,markerWidth:7,markerHeight:7,refX:6,refY:3,orient:'auto',markerUnits:'userSpaceOnUse'});
      m.append(svgEl('path',{d:'M 0 0 L 6 3 L 0 6 Z',fill:color}));d.append(m);
    }
    svg.append(d);
  }
  function makePath(svg, d, kind, muted = false) {
    const p=svgEl('path',{d,class:`graph-line${kind?' '+kind:''}`,'marker-end':kind==='is-invalid'?'url(#arrow-invalid)':kind==='is-active'?'url(#arrow-active)':'url(#arrow-muted)'});
    if(muted)p.setAttribute('stroke-dasharray','4 7');
    svg.append(p);
    return p;
  }
  function edgeLabel(svg, from, to, symbol, positions) {
    if (!symbol || !positions[from] || !positions[to])return;
    const a=positions[from],b=positions[to];
    const x=from===to?a[0]:((a[0]+b[0])/2), y=from===to?a[1]-80:((a[1]+b[1])/2 -18);
    const g=svgEl('g');
    const label=svgEl('text',{x,y,'text-anchor':'middle',class:'graph-label'},symbol);
    g.append(label);svg.append(g);
  }
  function node(svg, state, caption, x,y,isCurrent,isVisited,isBad,isTrap) {
    const group=svgEl('g',{class:['graph-node',isCurrent?'current':'',isVisited?'visited':'',isBad?'invalid':'',isTrap?'trap-base':''].filter(Boolean).join(' ')});
    group.append(svgEl('circle',{cx:x,cy:y,r:isCurrent?27:25}));
    group.append(svgEl('text',{x,y:y+5,'text-anchor':'middle'},state));
    group.append(svgEl('text',{x,y:y+47,'text-anchor':'middle',class:'node-caption'},caption));
    group.append(svgEl('title',{},`${state}: ${caption}`));
    svg.append(group);
  }
  function render(svg, mode, metadata, steps, index) {
    if (!svg || !metadata) return;
    const model=metadata[mode==='main'?'smtp':'eod'];
    if(!model)return;
    const pos=mode==='main'?mainPositions:eodPositions;
    svg.replaceChildren();defs(svg);
    const startState=(mode==='eod' && steps.length && steps[0].index>1) ? steps[0].from_state : model.initial;
    const visited=new Set([startState]);
    for(let i=0;i<index;i++)if(steps[i]){visited.add(steps[i].from_state);visited.add(steps[i].to_state);}
    const current= index>0 ? steps[index-1].to_state : startState;
    const active=index>0?steps[index-1]:null;
    const bad=mode==='main' && active && active.to_state==='qT';
    const edges=baseEdges(mode,model);
    const visitedPairs=new Set(steps.slice(0,Math.max(0,index-1)).map(s=>`${s.from_state}:${s.to_state}`));
    for(const e of edges){
      const status=visitedPairs.has(`${e.from}:${e.to}`)?'is-traversed':'';
      makePath(svg,edgePath(e.from,e.to,pos,mode),status);
    }
    if(mode==='eod'){
      // A representative backward fallback, plus note that omitted byte classes reset.
      makePath(svg,edgePath('d4','d1',pos,mode,true),'',true);
      svg.append(svgEl('text',{x:555,y:95,'text-anchor':'middle',fill:'#7593a3','font-size':13},'Other byte classes reset progress or return to d1'));
    }
    if(active){
      makePath(svg,edgePath(active.from_state,active.to_state,pos,mode),bad?'is-invalid':'is-active');
      edgeLabel(svg,active.from_state,active.to_state,mode==='main'?active.symbol:active.byte_class,pos);
    }
    for (const [id,[x,y]] of Object.entries(pos)) {
      const name=model.states[id] || eodCaption[id] || id;
      node(svg,id,name,x,y,id===current,visited.has(id),bad&&id==='qT',id==='qT');
    }
    svg.setAttribute('aria-label',mode==='main'?`Main SMTP DFA: currently ${current} (${model.states[current]||''})`:`End-of-Data DFA: currently ${current}`);
  }
  window.ALTGraph={render};
})();