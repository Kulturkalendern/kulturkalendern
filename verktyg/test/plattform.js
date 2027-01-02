/* Låtsad Claude-plattform för testerna: databas med regler, Google Drive, Google Kalkylark och nedladdningar.
   Allt ligger i minnet. Ingenting skickas någonstans. */
(function(){
 var C=window.__CFG||{level:'owner'};
 var store=window.__store=C.store||{};var subs=[];window.__writes=[];window.__reads=[];window.__pdfs=[];window.__fired=[];window.__drive={files:{},n:0,log:[]};
 var RULES=C.rules;
 var L={view:0,interact:1,admin:2,owner:3};
 function rule(p){var b=RULES[0];RULES.forEach(function(r){if(r[0]===''||p===r[0]||p.indexOf(r[0]+'/')===0){if(r[0].length>=b[0].length)b=r;}});return b;}
 function canR(p){return L[C.level]>=L[rule(p)[1]];}function canW(p){return L[C.level]>=L[rule(p)[2]];}
 var cl=function(o){return o===undefined?undefined:JSON.parse(JSON.stringify(o));};
 var later=function(v,ms){return new Promise(function(r){setTimeout(function(){r(v);},ms||1);});};
 function docsOf(c){return Object.keys(store).filter(function(p){return p.slice(0,p.lastIndexOf('/'))===c&&canR(p);}).sort().map(function(p){return {id:p.slice(p.lastIndexOf('/')+1),exists:true,data:function(){return cl(store[p]);},metadata:{fromCache:false}};});}
 function emit(c,fc){subs.forEach(function(s){if(s.c===c)s.n({docs:docsOf(c),size:0,metadata:{fromCache:!!fc}});});}
 window.__emit=emit;
 var db={collection:function(c){return {onSnapshot:function(n,e){subs.push({c:c,n:n});setTimeout(function(){n({docs:docsOf(c),metadata:{fromCache:false}});},(C.delay&&C.delay[c])||2);return function(){};}};},
  doc:function(p){var c=p.slice(0,p.lastIndexOf('/'));return {
   get:function(){window.__reads.push(p);return later({id:p.slice(p.lastIndexOf('/')+1),exists:canR(p)&&store[p]!==undefined,data:function(){return cl(store[p]);},metadata:{}},C.lat||1);},
   set:function(d){if(!canW(p))return Promise.reject({code:'invalid_argument'});if(window.__fail&&window.__fail(p))return Promise.reject({code:'weird'});return later(0,C.lat||1).then(function(){store[p]=cl(d);window.__writes.push(p);setTimeout(function(){emit(c);},3);});},
   delete:function(){if(!canW(p))return Promise.reject({code:'invalid_argument'});return later().then(function(){delete store[p];window.__writes.push('DEL '+p);setTimeout(function(){emit(c);},3);});},
   acquire:function(o){if(!canW(p))return Promise.reject({code:'invalid_argument'});return later({acquired:true,expiresAt:new Date(Date.now()+30000).toISOString()});}};}};
 /* --- sheet emulator --- */
 var S=window.__sheet=C.sheet||{tabs:[]};S.mt=new Date().toISOString();S.reqs=[];
 function hdr(t){return t.rows[0].map(function(c){return c&&c.s||'';});}
 function calc(t){var h=hdr(t),ix=function(x){return h.indexOf(x);},k=ix('Get-in Tekniker'),l=ix('Get-in Produktion'),c=ix('Event Curfew'),e=ix('End of day Tekniker'),a=ix('Arbetstid (h)');if(!S.formulas||k<0)return;
  for(var r=1;r<t.rowCount;r++){var R=t.rows[r]=t.rows[r]||[];var pn=R[l]&&R[l].n!=null?R[l].n:null,cn=R[c]&&R[c].n!=null?R[c].n:null;
   [k,e,a].forEach(function(q){if(S.formulas==='rubrik'){if(r===1){t.rows[0][q]={fx:'=ARRAYFORMULA(IF(ROW(L1:L)=1;"'+h[q]+'";L1:L))',s:h[q]};}R[q]={calc:true};}else if(r===1){R[q]={fx:'=ARRAYFORMULA(IF(L2:L19="";"";1))'};}else R[q]={calc:true};});
   if(pn!=null)R[k].n=((pn-1/24)%1+1)%1;if(cn!=null)R[e].n=(cn+1/24)%1;if(pn!=null&&cn!=null)R[a].n=Math.round((((R[e].n-R[k].n)%1+1)%1)*2400)/100;}}
 S.calc=function(){S.tabs.forEach(calc);};S.calc();
 function ft(n,h){if(/Datum/.test(h)){return new Date(Date.UTC(1899,11,30)+n*864e5).toISOString().slice(0,10);}if(n<1&&n>=0&&!/Arbetstid/.test(h)){var m=Math.round(n*1440)%1440;return ('0'+Math.floor(m/60)).slice(-2)+':'+('0'+m%60).slice(-2);}return String(n).replace('.',',')+(/Arbetstid/.test(h)?' h':'');}
 function out(c,h){if(!c)return {};var o={};if(c.fx){o.userEnteredValue={formulaValue:c.fx};}else if(!c.calc&&(c.n!=null||c.s!=null||c.b!=null)){o.userEnteredValue=c.n!=null?{numberValue:c.n}:c.b!=null?{boolValue:c.b}:{stringValue:c.s};}
  if(c.n!=null){o.effectiveValue={numberValue:c.n};o.formattedValue=ft(c.n,h);}else if(c.b!=null){o.effectiveValue={boolValue:c.b};o.formattedValue=c.b?'TRUE':'FALSE';}else if(c.s!=null){o.effectiveValue={stringValue:c.s};o.formattedValue=c.s;}return o;}
 function upd(rq){var t;var by=function(id){return S.tabs.filter(function(x){return x.sheetId===id;})[0];};S.reqs.push(rq);
  if(rq.updateCells){var u=rq.updateCells;t=by(u.start.sheetId);(u.rows||[]).forEach(function(r,i){r.values.forEach(function(v,j){var R=t.rows[u.start.rowIndex+i]=t.rows[u.start.rowIndex+i]||[];var w=v.userEnteredValue;R[u.start.columnIndex+j]=!w?undefined:w.numberValue!=null?{n:w.numberValue}:w.boolValue!=null?{b:w.boolValue}:{s:w.stringValue};});});}
  else if(rq.insertDimension){t=by(rq.insertDimension.range.sheetId);t.rows.splice(rq.insertDimension.range.startIndex,0,[]);t.rowCount++;}
  else if(rq.deleteDimension){t=by(rq.deleteDimension.range.sheetId);t.rows.splice(rq.deleteDimension.range.startIndex,1);t.rowCount--;}
  else if(rq.appendDimension){t=by(rq.appendDimension.sheetId);t.colCount+=rq.appendDimension.length;}}
 window.__call=[];
 var mcp={callTool:function(sv,tl,i){window.__call.push(sv+'/'+tl);return later(0,C.lat||1).then(function(){
  if(sv==='Claude Code Remote'){if(window.__fireFail)throw {code:'server_unavailable'};window.__fired.push({at:Date.now(),i:i});return {payload:{ok:1}};}
  if(sv==='Google Sheets'){
   if(tl==='get_spreadsheet'){if(!i.includeGridData)return {payload:{content:{sheets:S.tabs.map(function(t){return {properties:{sheetId:t.sheetId,title:t.title,gridProperties:{rowCount:t.rowCount,columnCount:t.colCount}}};})}}};
    return {payload:{content:{sheets:i.ranges.map(function(r){var n=/^'(.*)'!/.exec(r)[1],t=S.tabs.filter(function(x){return x.title===n;})[0],h=hdr(t);return {properties:{sheetId:t.sheetId,title:t.title,gridProperties:{rowCount:t.rowCount,columnCount:t.colCount}},data:[{rowData:t.rows.slice(0,400).map(function(R){var v=[];for(var k=0;k<t.colCount;k++){v.push(out((R||[])[k],h[k]||''));}return {values:v};})}]};})}}};}
   if(tl==='get_values'){var m=/^'(.*)'!([A-Z]+)(\d+)(?::([A-Z]+)(\d+))?$/.exec(i.range),t=S.tabs.filter(function(x){return x.title===m[1];})[0],h=hdr(t);var ci=function(s){var n=0;for(var q=0;q<s.length;q++)n=n*26+s.charCodeAt(q)-64;return n-1;};var c0=ci(m[2]),c1=m[4]?ci(m[4]):c0,r0=+m[3]-1,r1=m[5]?+m[5]-1:r0,vv=[];for(var r=r0;r<=Math.min(r1,t.rows.length-1);r++){var row=[];for(var c=c0;c<=c1;c++){row.push(out((t.rows[r]||[])[c],h[c]||'').formattedValue||'');}vv.push(row);}return {payload:{content:{values:vv}}};}
   if(tl==='update_spreadsheet'){if(window.__sheetFail){throw {code:'tool_error',message:'x'};}i.requests.forEach(upd);S.calc();S.mt=new Date(Date.now()+1).toISOString();return {payload:{}};}
  }
  if(sv==='Google Drive'){window.__drive.log.push([tl,i]);
   if(tl==='get_file_metadata'){if(i.fileId===C.sheetId)return {payload:{id:i.fileId,mimeType:'application/vnd.google-apps.spreadsheet',modifiedTime:S.mt}};var f=window.__drive.files[i.fileId];return {payload:f||{}};}
   if(tl==='search_files'){var tt=/title = '((?:[^'\\]|\\.)*)'/.exec(i.query),pp=/parentId = '([^']*)'/.exec(i.query);var a=Object.keys(window.__drive.files).map(function(k){return window.__drive.files[k];}).filter(function(f){return (!tt||f.title===tt[1].replace(/\\'/g,"'"))&&(!pp||f.parentId===pp[1]);});if(!a.length&&tt&&/^Södra Teatern \d{4}$/.test(tt[1])&&!C.noRoot){var q={id:'root'+tt[1].slice(-4),title:tt[1],parentId:'x',mimeType:'application/vnd.google-apps.folder'};window.__drive.files[q.id]=q;a=[q];}return {payload:{files:a}};}
   if(tl==='create_file'){var n={id:'f'+(++window.__drive.n),title:i.title,parentId:i.parentId,mimeType:'application/vnd.google-apps.folder'};window.__drive.files[n.id]=n;return {payload:n};}
   if(tl==='update_file'){var g=window.__drive.files[i.fileId];if(g){if(i.title)g.title=i.title;if(i.parentId)g.parentId=i.parentId;}return {payload:g||{}};}
   if(tl==='trash_file'){delete window.__drive.files[i.fileId];return {payload:{}};}
  }
  throw {code:'tool_error',message:'unknown '+tl};});}};
 var lv=L[C.level];
 window.claude={use:function(n){return later(n==='db'?db:n==='mcp'?(lv>=2||C.mcp?mcp:null):n==='user'?{canEdit:function(){return Promise.resolve(lv>=2);},can:function(){return Promise.resolve(lv>=1);},isOwner:function(){return Promise.resolve(lv>=3);}}:n==='assets'&&C.assets&&lv>=2?{list:function(){return later({assets:cl(C.assets),usage:{}});},delete:function(id){window.__bildbort=(window.__bildbort||[]).concat(id);C.assets=C.assets.filter(function(x){return x.id!==id;});return later({deleted:true});}}:n==='downloads'?{save:function(o){window.__pdfs.push({name:o.filename,data:Array.from(new Uint8Array(o.data))});return Promise.resolve();}}:null,2);}};
})();
