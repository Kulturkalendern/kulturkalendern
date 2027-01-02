/* Mellandel för den publika teknikervyn. Låser upp den personliga länkens data och ger den till kalenderns egen kod,
   som om den kom från databasen. Kalenderns kod ligger i #pg-code och startas först här. */
(function(){
'use strict';
var D=window.PUB_DATA,cs=window.crypto&&window.crypto.subtle,KOD=lank();
function lank(){var m=/^#crew-([A-Za-z0-9]{8,40})$/.exec(location.hash||'');return m?m[1]:'';}
function fran64(x){var b=atob(x),u=new Uint8Array(b.length);for(var i=0;i<b.length;i++){u[i]=b.charCodeAt(i);}return u;}
function hex(buf){return Array.prototype.map.call(new Uint8Array(buf),function(x){return ('0'+x.toString(16)).slice(-2);}).join('');}
/* Klickar någon på en annan personlig länk i samma flik ska den nya länken gälla. */
window.addEventListener('hashchange',function(){var k=lank();if(k&&k!==KOD){location.reload();}});
if(!KOD){
  document.getElementById('app').innerHTML='<main class="login"><div class="brand">'+(window.PUB_MARK||'')+'<h1>Kulturkalendern</h1><p>Det här är teknikernas schemavy. Öppna den personliga länk du har fått av den som bokar dig.</p></div></main>';
  return;
}
var tomt={ev:{},ls:{},img:{}},data=(function(){
  if(!D||!cs){return Promise.resolve(tomt);}
  var enc=new TextEncoder();
  return cs.digest('SHA-256',enc.encode('kk-pub-id:'+KOD)).then(function(h){
    var r=D.b[hex(h).slice(0,24)];if(!r){throw new Error('okänd länk');}
    return cs.importKey('raw',enc.encode(KOD),'PBKDF2',false,['deriveKey']).then(function(k){
      return cs.deriveKey({name:'PBKDF2',salt:fran64(r.s),iterations:D.it,hash:'SHA-256'},k,{name:'AES-GCM',length:256},false,['decrypt']);
    }).then(function(k){return cs.decrypt({name:'AES-GCM',iv:fran64(r.iv)},k,fran64(r.c));});
  }).then(function(p){return JSON.parse(new TextDecoder().decode(p));}).catch(function(){return tomt;});
})();
function dok(id,d){return {id:id,exists:true,data:function(){return d;},metadata:{fromCache:false}};}
function nej(){return Promise.reject({code:'not_granted'});}
var db={
  collection:function(c){return {onSnapshot:function(next){
    data.then(function(p){
      var a=c==='events'?Object.keys(p.ev).map(function(k){return dok(k,p.ev[k]);}):c==='lists'?Object.keys(p.ls).map(function(k){return dok(k,{items:p.ls[k]});}):[];
      next({docs:a,metadata:{fromCache:false}});
    });return function(){};}};},
  doc:function(){return {get:function(){return Promise.resolve({exists:false,data:function(){}});},set:nej,update:nej,delete:nej,acquire:nej};}
};
var downloads={save:function(o){return new Promise(function(klar,fel){try{
  var u=URL.createObjectURL(new Blob([o.data],{type:'application/pdf'})),a=document.createElement('a');a.href=u;a.download=o.filename||'schema.pdf';
  document.body.appendChild(a);a.click();setTimeout(function(){URL.revokeObjectURL(u);a.remove();},4000);klar();}catch(e){fel(e);}});}};
window.claude={use:function(n){return Promise.resolve(n==='db'?db:n==='downloads'?downloads:null);}};
/* Bilderna i Venue-fliken ligger krypterade i egna filer. De hämtas först när de ska visas. */
var TOM='data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7#',bilder={};
window.KK_BILD=function(id){
  if(bilder[id]===undefined){
    bilder[id]='';
    data.then(function(p){
      var b=(p.img||{})[id];if(!b){return;}
      return fetch(b.f).then(function(r){if(!r.ok){throw new Error('bild');}return r.arrayBuffer();}).then(function(buf){
        return cs.importKey('raw',fran64(b.k),'AES-GCM',false,['decrypt']).then(function(k){return cs.decrypt({name:'AES-GCM',iv:new Uint8Array(buf,0,12)},k,new Uint8Array(buf,12));});
      }).then(function(p2){
        bilder[id]=URL.createObjectURL(new Blob([p2],{type:b.t}));
        Array.prototype.forEach.call(document.querySelectorAll('img'),function(i){if(i.getAttribute('src')===TOM+id){i.src=bilder[id];}});
      });
    }).catch(function(){delete bilder[id];});
  }
  return bilder[id]||TOM+id;
};
window.KK_STAMPEL=D?D.at:'';
var s=document.createElement('script');s.textContent=document.getElementById('pg-code').textContent;document.body.appendChild(s);
})();
