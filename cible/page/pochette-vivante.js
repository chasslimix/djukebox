'use strict';
// Style « Pochette vivante » : tire du morceau en cours un fond flou et une couleur d'accent, lisibles avec du texte blanc.
// Le flou est calcule une fois par pochette sur une toute petite image, pour rester fluide sur la tablette.
(()=>{
const F=96,racine=document.documentElement.style,vues=new Map();
let couche=null,voulu=null;
const image=src=>new Promise((ok,non)=>{const i=new Image();i.onload=()=>ok(i);i.onerror=non;i.src=src});
// Sans pochette, la page en dessine une : on la transforme en image
function source(a){if(a.p)return url(a,a.p);const b=document.createElement('div');b.innerHTML=poch(a);const e=b.firstChild;e.setAttribute('width',300);e.setAttribute('height',300);
  return URL.createObjectURL(new Blob([new XMLSerializer().serializeToString(e)],{type:'image/svg+xml'}))}
const lin=v=>(v/=255)<=.04045?v/12.92:((v+.055)/1.055)**2.4;
const lum=(r,g,b)=>.2126*lin(r)+.7152*lin(g)+.0722*lin(b);
function tsl(r,g,b){r/=255;g/=255;b/=255;const x=Math.max(r,g,b),n=Math.min(r,g,b),d=x-n,l=(x+n)/2;if(!d)return[0,0,l];
  return[(x===r?(g-b)/d+6:x===g?(b-r)/d+2:(r-g)/d+4)%6*60,d/(1-Math.abs(2*l-1)),l]}
function lit(i){
  const c=document.createElement('canvas');c.width=c.height=F;const x=c.getContext('2d',{willReadFrequently:true});
  // Couleur d'accent : la teinte vive la plus presente
  x.drawImage(i,0,0,F,F);let p=x.getImageData(0,0,F,F).data;const cases=Array.from({length:24},()=>[0,0,0,0]);
  for(let k=0;k<p.length;k+=16){const [t,s,l]=tsl(p[k],p[k+1],p[k+2]),vif=s*(1-Math.abs(2*l-1));if(vif<.12)continue;const v=vif*(.35+l),z=cases[Math.floor(t/15)%24];z[0]+=v;z[1]+=t*v;z[2]+=s*v;z[3]+=l*v}
  const m=cases.reduce((a,b)=>b[0]>a[0]?b:a),gris=m[0]<6,t=gris?35:m[1]/m[0],s=gris?.35:Math.min(.92,Math.max(.5,m[2]/m[0]));
  // Fond : la pochette tres floue, assombrie la ou le texte blanc ne se lirait plus
  x.filter='blur(11px) saturate(1.35)';x.drawImage(i,-24,-24,F+48,F+48);x.filter='none';
  const d=x.getImageData(0,0,F,F);p=d.data;
  for(let k=0;k<p.length;k+=4){const l=lum(p[k],p[k+1],p[k+2]),q=Math.min(1,(.07/(l+.02))**.42);p[k]*=q;p[k+1]*=q;p[k+2]*=q;p[k+3]=255}
  x.putImageData(d,0,0);
  return{fond:c.toDataURL('image/jpeg',.9),t:Math.round(t),s:Math.round(s*100)}}
async function ambiance(a){
  if(!a||voulu===a.id)return;voulu=a.id;let r=vues.get(a.id);
  if(!r){try{r=lit(await image(source(a)))}catch(e){r={fond:'',t:35,s:35}}if(vues.size>60)vues.clear();vues.set(a.id,r)}
  if(voulu!==a.id)return;
  const n=document.createElement('div');n.className='ambiance';n.style.backgroundImage=r.fond?`url(${r.fond})`:'linear-gradient(#3a2f2a,#171210)';document.body.prepend(n);n.offsetWidth;n.classList.add('on');
  const v=couche;couche=n;if(v)setTimeout(()=>v.remove(),1300);
  racine.setProperty('--ambre',`hsl(${r.t} ${r.s}% 72%)`);racine.setProperty('--encre',`hsl(${r.t} 45% 11%)`);
  racine.setProperty('--fond',`hsl(${r.t} 22% 9%)`);racine.setProperty('--opaque',`hsl(${r.t} 20% 14%)`);
  document.querySelector('meta[name=theme-color]')?.setAttribute('content',`hsl(${r.t} 22% 9%)`)}
// La pochette posee devant le vinyle, sur l'ecran de lecture
const devant=document.createElement('div');devant.className='pochv';$('#scene').append(devant);let montree=null;
function pochetteDevant(a){if(montree===a.id)return;const premiere=montree===null||$('#grand').hidden;montree=a.id;
  const vieux=[...devant.children],b=document.createElement('div');b.innerHTML=poch(a).replace(' loading="lazy"','');const n=b.firstChild;
  if(premiere)return devant.replaceChildren(n);
  n.style.opacity=0;devant.append(n);n.getBoundingClientRect();n.style.opacity=1;setTimeout(()=>vieux.forEach(x=>x.remove()),850)}
function suit(){const a=cours?A[cours.a]:accueil.find(x=>x.p)||A[0];if(!a)return;ambiance(a);if(cours)pochetteDevant(a)}
// Une pochette du bon style sur chaque tuile « Envie de quoi ? »
let choix=null;
function pochettesGenres(){
  choix=new Map();const parStyle=new Map(),deja=new Set(),repli=melange(vrais.filter(a=>a.p));
  for(const x of DJT)if(x.st){const a=x.a;if(a.p&&a.c!=='04')(parStyle.get(x.st)||parStyle.set(x.st,new Set()).get(x.st)).add(a)}
  for(const g of genres){const n={};for(const x of DJT)if(x.a===g&&x.st)n[x.st]=(n[x.st]||0)+1;
    const st=Object.entries(n).sort((x,y)=>y[1]-x[1])[0];let l=st?melange(parStyle.get(st[0])||[]):[];if(!l.length)l=repli;const a=g.p?g:l.find(x=>!deja.has(x.id))||l[0];if(a){deja.add(a.id);choix.set(g.id,a)}}}
function tuiles(){const l=document.querySelectorAll('.genre[data-al]');if(!l.length)return;if(!choix)pochettesGenres();
  l.forEach(b=>{const a=choix.get(+b.dataset.al);if(a&&!b.querySelector('.poch'))b.insertAdjacentHTML('beforeend',poch(a))})}
new MutationObserver(suit).observe($('#encours'),{childList:true});
new MutationObserver(tuiles).observe($('#vue'),{childList:true});
suit();tuiles();
})();
