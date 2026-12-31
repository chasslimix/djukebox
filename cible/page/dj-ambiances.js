'use strict';
// Page du DJ : des ambiances a lancer d'un geste, puis une cabine a deux platines pendant que le DJ joue.
// Ce fichier complete index.html : il remplace la page du DJ et choisit le titre suivant des le debut du morceau, pour pouvoir le montrer.
(()=>{
const CLE='jukebox-ambiances',noms=djStyles.map(x=>x[0]);
const ORIGINE=[['Apéro',['Soul Funk','Jazz Blues']],['Soirée dansante',['House Électro','Soul Funk','Latino Afro Monde']],['Années 80',[],1980,1989],['Repas en famille',['Chanson','Pop Rock']],['Fin de soirée',['RnB','Slow Ambiance']]]
  .map(([n,st,de=0,a=0])=>({n,st:st.filter(s=>noms.includes(s)),de,a,ar:''})).filter(x=>x.st.length||x.de);
const propreG=g=>({st:noms.filter(s=>Array.isArray(g.st)&&g.st.includes(s)),de:+g.de||0,a:+g.a||0,ar:String(g.ar||'').slice(0,120)});
const propres=l=>Array.isArray(l)?l.filter(x=>x&&x.n).slice(0,40).map(x=>({n:String(x.n).slice(0,40),...propreG(x)})):null;
let miennes=null;try{miennes=propres(JSON.parse(localStorage.getItem(CLE)))}catch(e){}
// Ce que le jukebox dit a la telecommande en plus de l'etat habituel : titre suivant, reglage du DJ, ambiances
let loin={},apres=null,apresDe=null,sonde=null,mesures=0,mesuresDe='';
const ambiances=()=>(distant?loin.amb:miennes)||ORIGINE;
function garde(l){if(distant){loin.amb=l;ordre('amb',{l},'Ambiances enregistrées')}else{miennes=l;memorise(localStorage,CLE,JSON.stringify(l));if(roleJ)publie();dis('Ambiances enregistrées')}}
const reglage=()=>distant?loin.g||null:dj&&{st:dj.st,de:dj.de,a:dj.a,ar:dj.ar};

// ---------- Le titre suivant, choisi d'avance ----------
const tireChoix=djChoix;
djChoix=function(){if(pret&&pret.x.auto)return pret.x;const x=valable();apres=null;return x||tireChoix()};
function valable(){if(!apres||apresDe!==dj||cours&&apres.r===cours.r||file.some(x=>x.r===apres.r))return null;const f=fiches.get(apres.r);return f&&(soiree.vus.has(f.c)||soiree.non.has(f.c))?null:apres}
const prochain=()=>distant?loin.na||null:file[0]||(!dj?null:pret&&pret.x.auto?pret.x:valable());
function choisitApres(){
  if(distant||!dj||!cours||file.length||prochain())return;
  apres=tireChoix();apresDe=dj;if(!apres)return;
  if(mesuresDe!==cours.r){mesuresDe=cours.r;mesures=0}if(mesures++>=8)return;
  // Un titre trop court, trop long ou illisible est ecarte tout de suite, pas au moment d'enchainer
  const x=apres,a=A[x.a],s=sonde=new Audio();s.preload='metadata';
  const ecarte=()=>{if(s!==sonde||apres!==x)return;const f=fiches.get(x.r);if(f)soiree.vus.add(f.c);apres=null;etat()};
  s.onloadedmetadata=()=>{if(s.duration<DUREE_MIN||s.duration>DUREE_MAX)ecarte();else{s.onerror=null;s.removeAttribute('src');s.load()}};s.onerror=ecarte;s.src=url(a,a.f[x.i])}
function enchaineTout(){
  if(distant)return ordre('djsuite',{},'Le titre suivant arrive');if(!dj||!cours||fondu)return;if(!joue)return suivant();
  if(pret&&(file[0]?pret.x.r!==file[0].r:!pret.x.auto))pret=null;essais=0;
  if(pret&&pret.ok)return enchaine(4);if(pret)pret.vite=1;else prepare(1);
  dis('Le titre suivant arrive');const c=cours;setTimeout(()=>{if(cours===c&&joue&&!fondu&&dj&&!distant)suivant()},8000)}
function unAutre(){
  if(distant)return ordre('djautre');if(!dj||file.length)return;const x=prochain(),f=x&&fiches.get(x.r);if(f){soiree.vus.add(f.c);djGarde()}
  if(pret&&!fondu)libere(autre());if(!fondu)pret=null;essais=0;apres=null;etat()}
// Change le style ou l'epoque sans couper le titre en cours
function regleDJ(g){
  if(distant){loin.g=g;return ordre('djregle',{g})}if(!dj)return;const listes=djListe(g);
  if(!listes[0].length){dis('Aucun titre ne correspond');return dessine(1)}
  dj={...dj,...g,listes,nom:djNom(g)};if(pret&&!fondu){libere(autre());pret=null}apres=null;vuGrand='';etat();dessine(1)}

// ---------- Fonctions de la page completees ----------
const ancienLance=djLance;djLance=function(g){const avant=dj;if(vue.v==='dj')vue={v:'dj'};
  if(distant){ancienLance(g);return dessine()}
  ancienLance(g);if(dj!==avant&&dj){if(g.nom){dj.nom=String(g.nom).slice(0,40);etat()}if(vue.v==='dj'||vue.v==='accueil')dessine()}};
const ancienEtat=etat;etat=function(){choisitApres();ancienEtat();peintCabine()};
const ancienDessine=dessine;dessine=function(x){ancienDessine(x);peintCabine(1)};
const ancienPoste=poste;poste=function(c,o){if(c.startsWith('/etat?')){const x=prochain();o={...o,x:{na:x?cleT(A[x.a],x.i):'',f:!!file[0],g:reglage(),amb:miennes}}}return ancienPoste(c,o)};
const ancienObeit=obeit;obeit=function(o){
  if(o.c==='djsuite')enchaineTout();else if(o.c==='djautre')unAutre();
  else if(o.c==='djregle'&&o.g)regleDJ(propreG(o.g));
  else if(o.c==='amb'){const l=propres(o.l);if(l)garde(l)}
  else if(o.c==='dj'&&o.g&&o.g.nom)djLance({...propreG(o.g),nom:String(o.g.nom)});
  else ancienObeit(o)};
const ancienMiroir=miroir;miroir=function(s){if(!distant)return;const x=s.x||{},t=titreDe(x.na),v=JSON.stringify([loin.g,loin.amb]);
  loin={ok:!!s.x,na:t?{a:t[0].id,i:t[1],r:ref(t[0],t[1])}:null,f:!!x.f,g:x.g?propreG(x.g):null,amb:propres(x.amb)};
  ancienMiroir(s);if(vue.v==='dj'&&!vue.m&&v!==JSON.stringify([loin.g,loin.amb]))dessine(1)};

// ---------- Affichage ----------
const vieille=vueDJ,couvertures=new Map();
let modif=null; // ambiance en cours d'ecriture : {i, n}
function deuxPochettes(g){const k=JSON.stringify(propreG(g));if(!couvertures.has(k)){const [un,deux]=djListe(g);couvertures.set(k,melange([...new Set([...un,...deux].map(x=>x.a))].filter(a=>a.p)).slice(0,2))}return couvertures.get(k).map(poch).join('')}
const sous=g=>g.ar||g.st.length?djNom(g):g.de?`De ${g.de} à ${g.a}`:'Toute la musique';
const champ=o=>{const e=document.createElement('input');for(const k in o)e.setAttribute(k,o[k]);return e.outerHTML};
function vueAmbiances(){const l=ambiances(),m=vue.m==='modif';
  return `<div class="djh"><h2>${m?'Laquelle modifier ?':'Quelle ambiance ?'}</h2><div class="actions">${dj&&!m?'<button class="contour" data-amb="cabine">Retour aux platines</button>':''}${m?'<button class="lien" data-amb="origine">Remettre celles d\'origine</button>':''}<button class="lien" data-amb="${m?'fini':'modif'}">${m?'Terminé':'Modifier'}</button></div></div>
  <div class="dj1">${l.map((g,i)=>`<button data-amb="${m?'ouvre':'joue'}" data-i="${i}"><b>${esc(g.n)}</b><span>${esc(sous(g))}</span>${deuxPochettes(g)}</button>`).join('')}
  ${m?'':`<button class="surprise" data-amb="surprise"><b>Surprends-moi</b><span>Le DJ choisit tout seul</span>${DISQUE.replace(/#ffb224/g,'#0002').replace(/#241700/g,'currentColor')}</button>`}</div>
  ${m?'':'<div class="regle"><div><b>Régler moi-même</b><small>Styles, années ou artiste</small></div><button class="contour" data-amb="regle">Ouvrir</button></div>'}`}
function vueReglage(){const d=dj;let h;dj=null;try{h=vieille()}finally{dj=d}
  const z=document.createElement('div');z.innerHTML=h;const r=z.querySelector('.lien[data-v="accueil"]'),b=z.querySelector('.lance'),info=b.querySelector('span');r.removeAttribute('data-v');r.dataset.amb='retour';
  if(modif){b.innerHTML=`${champ({id:'ambnom',maxlength:40,placeholder:"Nom de l'ambiance",'aria-label':"Nom de l'ambiance",autocomplete:'off',value:modif.n})}<button class="plein" data-amb="garde">Enregistrer</button>${modif.i>=0?'<button class="contour" data-amb="jette">Supprimer</button>':''}`;b.append(info)}
  else{const n=document.createElement('button');n.className='contour';n.dataset.amb='nouvelle';n.textContent='Garder comme ambiance';b.querySelector('.plein').after(n)}
  return z.innerHTML}
function vueCabine(){const g=reglage();if(g)reg={...g,st:[...g.st]};
  return `<div class="djh"><h2>${esc(dj.nom)}</h2><div class="actions"><button class="contour" data-amb="choix">Changer d'ambiance</button><button class="contour" data-dj="stop">Arrêter</button></div></div>
  <div class="cab"><div class="pl"><div class="rond" id="platA"></div><small>En ce moment</small><b id="nomA"></b><small id="artA"></small><button class="contour" data-dj="non">Pas celui-là</button></div>
  <div class="mil"><strong id="decompte" role="timer"></strong><small id="decomptetxt"></small><button class="plein" data-amb="enchaine">Enchaîner</button></div>
  <div class="pl suiv"><div class="rond" id="platB"></div><small id="titreB">Ensuite</small><b id="nomB"></b><small id="artB"></small><button class="contour" id="autreB" data-amb="autre">Un autre</button></div>
  <p id="cabavis" hidden>Pour voir le titre suivant et utiliser ces boutons, recharge la page sur la tablette du salon.</p>
  ${champ({id:'fondeur',type:'range',min:0,max:100,value:0,'aria-label':'Glisser vers la droite pour enchaîner'})}</div>
  ${!g?'':g.ar?'':`<div class="duo"><div><h2>Style</h2><div class="tris"><button data-cst="" aria-pressed="${!g.st.length}">Tous</button>${noms.map(s=>`<button data-cst="${esc(s)}" aria-pressed="${g.st.includes(s)}">${esc(s)}</button>`).join('')}</div></div><div><h2>Époque</h2><div class="periode"></div></div></div>`}`}
vueDJ=function(){return vue.m==='reg'?vueReglage():vue.m==='amb'||vue.m==='modif'||!dj?vueAmbiances():vueCabine()};

function vinyle(a){const f=forme;forme='vinyle';try{return fabrique(a)}finally{forme=f}}
let vuA='',vuB='',tourne=null,tient=false;
function peintCabine(neuf){const z=$('#platA');if(!z)return;if(neuf)vuA=vuB='';
  const ka=cours?cours.r:'-',x=prochain(),kb=x?x.r:'-';
  if(ka!==vuA){const glisse=!!vuA&&!calme.matches;vuA=ka;tourne=null;z.replaceChildren();$('#nomA').textContent=cours?A[cours.a].s[cours.i]:'';$('#artA').textContent=cours?A[cours.a].a||A[cours.a].t:'';
    if(cours){const d=vinyle(A[cours.a]);z.append(d);if(!calme.matches){tourne=d.firstChild.animate([{transform:'rotate(0deg)'},{transform:'rotate(360deg)'}],{duration:1800,iterations:Infinity});tourne.pause()}
      if(glisse)z.animate([{transform:`translateX(${$('#platB').getBoundingClientRect().left-z.getBoundingClientRect().left}px)`,opacity:.6},{transform:'none',opacity:1}],{duration:800,easing:'cubic-bezier(.6,0,.25,1)'})}}
  if(kb!==vuB){vuB=kb;$('#platB').replaceChildren(...(x?[vinyle(A[x.a])]:[]));$('#nomB').textContent=x?A[x.a].s[x.i]:'Le DJ cherche…';$('#artB').textContent=x?A[x.a].a||A[x.a].t:''}
  // La tablette n'a pas encore cette page : elle n'annonce pas le titre suivant et ignore les nouveaux boutons
  const ancienne=!!distant&&la&&loin.ok===false;$('#cabavis').hidden=!ancienne;$('.mil .plein').style.visibility=ancienne?'hidden':'';$('#fondeur').hidden=ancienne;
  const demande=distant?!!loin.f:!!file[0];$('#titreB').textContent=demande?'Ensuite, dans la file':'Ensuite';$('#autreB').style.visibility=demande||!x?'hidden':'';
  if(tourne)joue?tourne.play():tourne.pause();decompte()}
function decompte(){const z=$('#decompte');if(!z)return;const {d,c}=temps(),r=isFinite(d)&&d?Math.max(0,d-c-FONDU):NaN,f=$('#fondeur');
  z.textContent=isNaN(r)?'…':mn(r);$('#decomptetxt').textContent=!joue?'en pause':fondu||r===0?'enchaînement en cours':"avant l'enchaînement";
  if(!tient){const p=isNaN(r)||fondu?0:Math.round(Math.max(0,1-r/27)*100);f.value=p;f.style.setProperty('--p',p+'%')}}
setInterval(decompte,500);

document.addEventListener('input',e=>{if(e.target.id==='ambnom')modif.n=e.target.value;if(e.target.id==='fondeur'){tient=true;e.target.style.setProperty('--p',e.target.value+'%')}});
document.addEventListener('change',e=>{if(e.target.id!=='fondeur')return;const v=+e.target.value;tient=false;if(v>=70)enchaineTout();decompte()});
document.addEventListener('annees',()=>{if(vue.v==='dj'&&!vue.m&&dj)regleDJ({...reg,st:[...reg.st]})});
// « Mix DJ » sur la page d'un artiste ouvre les reglages, meme si le DJ joue deja
document.addEventListener('click',e=>{const b=e.target.closest('button[data-djart]');if(!b)return;e.stopImmediatePropagation();reg={st:[],de:0,a:0,ar:b.dataset.djart};if(vue.m!=='reg'){piles=[];modif=null}vue={v:'dj',m:'reg'};dessine()},true);
const nette=()=>{reg={st:[],de:0,a:0,ar:''}};
let aJeter=0,aOrigine=0;
document.addEventListener('click',e=>{const b=e.target.closest('button');if(!b)return;const d=b.dataset;
  if('cst'in d){const g=reglage();if(!g)return;const st=!d.cst?[]:g.st.includes(d.cst)?g.st.filter(s=>s!==d.cst):[...g.st,d.cst];regleDJ({...g,st});return dessine(1)}
  if(!d.amb)return;const l=ambiances(),va=m=>{vue=m?{v:'dj',m}:{v:'dj'};dessine()};
  if(d.amb==='joue'){const g=l[+d.i];if(g)djLance({...propreG(g),nom:g.n})}
  else if(d.amb==='surprise')djLance({st:[],de:0,a:0,ar:'',nom:'Surprends-moi'});
  else if(d.amb==='cabine')va('');
  else if(d.amb==='choix')va('amb');
  else if(d.amb==='modif')va('modif');
  else if(d.amb==='fini')va('amb');
  else if(d.amb==='regle'){modif=null;nette();va('reg')}
  else if(d.amb==='retour'){va(modif&&modif.i>=0?'modif':'amb');modif=null}
  else if(d.amb==='ouvre'){const g=l[+d.i];if(!g)return;modif={i:+d.i,n:g.n};reg={...propreG(g)};va('reg')}
  else if(d.amb==='nouvelle'){modif={i:-1,n:''};dessine(1);$('#ambnom').focus()}
  else if(d.amb==='garde'){const n=modif.n.trim();if(!n){dis('Donne un nom à cette ambiance');return $('#ambnom').focus()}const x={n:n.slice(0,40),...propreG(reg)},c=[...l];modif.i>=0?c[modif.i]=x:c.push(x);modif=null;garde(c);va('amb')}
  else if(d.amb==='jette'){if(Date.now()-aJeter>4000){aJeter=Date.now();return dis('Touche encore « Supprimer » pour confirmer')}aJeter=0;const c=l.filter((_,i)=>i!==modif.i);modif=null;garde(c);va('modif')}
  else if(d.amb==='origine'){if(Date.now()-aOrigine>4000){aOrigine=Date.now();return dis('Touche encore pour effacer tes ambiances')}aOrigine=0;garde(ORIGINE);va('amb')}
  else if(d.amb==='enchaine')enchaineTout();
  else if(d.amb==='autre')unAutre()});
if(vue.v==='dj')dessine(1);
// La telecommande a deja ete branchee par la page : on la rebranche pour lire aussi le titre suivant
if(distant)ecoute('telecommande');
})();
