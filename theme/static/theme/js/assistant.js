/* Formulaire en plusieurs étapes. Structure attendue :
   <form data-assistant> ... <ol class="stepper" data-assistant-etapes> <li>…</li> … </ol>
   <section data-etape data-titre="Identité"> champs .field </section> … (la dernière : data-recap, remplie par ce script)
   boutons : [data-assistant-prec], [data-assistant-suiv], [data-assistant-envoi].
   Chaque étape est contrôlée avant de passer à la suivante ; après une erreur serveur, l'étape du premier champ en erreur s'ouvre. */
(function(){
  var form = document.querySelector('form[data-assistant]');
  if(!form) return;
  var etapes = Array.prototype.slice.call(form.querySelectorAll('[data-etape]'));
  var puces = document.querySelectorAll('[data-assistant-etapes] li');
  var prec = form.querySelector('[data-assistant-prec]'), suiv = form.querySelector('[data-assistant-suiv]'), envoi = form.querySelector('[data-assistant-envoi]');
  var courante = 0;

  function valeur(el){
    if(el.tagName === 'SELECT'){ var o = el.options[el.selectedIndex]; return o && o.value ? o.textContent.trim() : ''; }
    if(el.type === 'file'){ return el.files && el.files.length ? el.files[0].name : ''; }
    if(el.type === 'checkbox'){ return el.checked ? 'Oui' : 'Non'; }
    return (el.value || '').trim();
  }
  function recap(cible){
    cible.innerHTML = '';
    etapes.forEach(function(sec, i){
      if(sec.hasAttribute('data-recap')) return;
      var bloc = document.createElement('div'); bloc.className = 'recap';
      var tete = document.createElement('div'); tete.className = 'recap__head';
      var t = document.createElement('strong'); t.textContent = sec.getAttribute('data-titre') || '';
      var b = document.createElement('button'); b.type = 'button'; b.className = 'btn btn--secondary btn--sm'; b.textContent = 'Modifier';
      b.addEventListener('click', function(){ aller(i); });
      tete.appendChild(t); tete.appendChild(b); bloc.appendChild(tete);
      var dl = document.createElement('dl'); dl.className = 'kv';
      sec.querySelectorAll('.field').forEach(function(f){
        if(f.hidden || f.closest('[hidden]')) return;
        var champ = f.querySelector('input:not([type=hidden]),select,textarea'); var lab = f.querySelector('label');
        if(!champ || !lab) return;
        var dt = document.createElement('dt'); dt.textContent = lab.textContent.replace(/\*|\(obligatoire\)|\(facultatif\)/g, '').trim();
        var dd = document.createElement('dd'); dd.textContent = valeur(champ) || '—';
        dl.appendChild(dt); dl.appendChild(dd);
      });
      bloc.appendChild(dl); cible.appendChild(bloc);
    });
  }
  function afficher(){
    etapes.forEach(function(e, i){ e.hidden = i !== courante; });
    puces.forEach(function(li, i){
      li.classList.toggle('is-done', i < courante); li.classList.toggle('is-current', i === courante);
      if(i === courante) li.setAttribute('aria-current', 'step'); else li.removeAttribute('aria-current');
    });
    var derniere = courante === etapes.length - 1;
    if(prec) prec.hidden = courante === 0;
    if(suiv) suiv.hidden = derniere;
    if(envoi) envoi.hidden = !derniere;
    if(derniere && etapes[courante].hasAttribute('data-recap')){ recap(etapes[courante].querySelector('[data-recap-cible]')); }
  }
  function aller(i){ courante = i; afficher(); window.scrollTo(0, 0); }
  function etapeValide(){
    var champs = etapes[courante].querySelectorAll('input,select,textarea');
    for(var i = 0; i < champs.length; i++){
      if(champs[i].closest('[hidden]')) continue;
      if(!champs[i].checkValidity()){ champs[i].reportValidity(); return false; }
    }
    return true;
  }
  if(suiv) suiv.addEventListener('click', function(){ if(etapeValide() && courante < etapes.length - 1) aller(courante + 1); });
  if(prec) prec.addEventListener('click', function(){ if(courante > 0) aller(courante - 1); });
  form.addEventListener('submit', function(){ if(envoi){ envoi.disabled = true; } });

  function etapeDe(el){ var s = el && el.closest('[data-etape]'); return s ? etapes.indexOf(s) : 0; }
  var premiere = form.querySelector('.is-invalid, .field .error');
  if(premiere) courante = etapeDe(premiere);
  document.querySelectorAll('#resume-erreurs a').forEach(function(a){
    a.addEventListener('click', function(e){
      var c = document.getElementById(a.getAttribute('href').slice(1)); if(!c) return;
      e.preventDefault(); aller(etapeDe(c)); c.focus();
    });
  });
  afficher();
})();
