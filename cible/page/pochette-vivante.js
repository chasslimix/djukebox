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
// Page du DJ : une barre a deux curseurs a la place des deux listes d'annees. Aux deux bouts, toutes les annees sont prises
function barreAnnees(focus){
  const z=document.querySelector('.periode');if(!z||z.querySelector('.annees')||djAnnees.length<2)return;
  const min=djAnnees[0],max=djAnnees[djAnnees.length-1],borne=v=>Math.min(max,Math.max(min,v)),el=(t,c)=>{const e=document.createElement(t);e.className=c||'';return e};
  const v=reg.de?[borne(reg.de),borne(reg.a||max)]:[min,max],texte=el('b','anval'),barre=el('div','annees'),plein=el('i'),pos=y=>(y-min)/(max-min);
  const c=['Première année','Dernière année'].map((nom,k)=>{const i=el('input');i.type='range';i.min=min;i.max=max;i.step=1;i.setAttribute('aria-label',nom);
    i.addEventListener('input',()=>{bouge(k,+i.value)});i.addEventListener('change',e=>{e.stopPropagation();valide(k)});return i});
  function peint(){c.forEach((i,k)=>{i.value=v[k]});plein.style.left=pos(v[0])*100+'%';plein.style.right=100-pos(v[1])*100+'%';
    texte.textContent=v[0]===min&&v[1]===max?'Toutes les années':v[0]===v[1]?'Seulement '+v[0]:`De ${v[0]} à ${v[1]}`}
  function bouge(k,y){v[k]=k?Math.max(v[0],borne(y)):Math.min(v[1],borne(y));peint()}
  function valide(k){if(v[0]===min&&v[1]===max)reg.de=reg.a=0;else[reg.de,reg.a]=v;document.dispatchEvent(new Event('annees'));dessine(1);barreAnnees(k)}
  // Le doigt attrape le curseur le plus proche, meme en touchant la barre a cote
  let pris=null,depart=0;const annee=e=>{const r=barre.getBoundingClientRect();return Math.round(min+(e.clientX-r.left-16)/(r.width-32)*(max-min))};
  barre.addEventListener('pointerdown',e=>{if(e.button)return;e.preventDefault();barre.setPointerCapture(e.pointerId);const y=depart=annee(e),a=Math.abs(y-v[0]),b=Math.abs(y-v[1]);
    pris=a<b?0:b<a?1:y>v[1]?1:y<v[0]?0:-1;if(pris>=0)bouge(pris,y)});
  barre.addEventListener('pointermove',e=>{if(pris===null)return;const y=annee(e);if(pris<0){if(y===depart)return;pris=y>depart?1:0}bouge(pris,y)});
  barre.addEventListener('pointerup',()=>{const k=pris;pris=null;if(k!==null&&k>=0)valide()});
  barre.addEventListener('pointercancel',()=>{if(pris!==null){pris=null;dessine(1)}});
  const piste=el('div','piste');piste.append(plein);
  for(let d=Math.ceil(min/10)*10;d<=max;d+=10){const s=el('span');s.textContent=d;s.style.left=pos(d)*100+'%';piste.append(s)}
  barre.append(piste,...c);z.replaceChildren(texte,barre);peint();if(focus>=0)c[focus].focus()}
new MutationObserver(suit).observe($('#encours'),{childList:true});
new MutationObserver(()=>{tuiles();barreAnnees()}).observe($('#vue'),{childList:true});
suit();tuiles();barreAnnees();
})();
