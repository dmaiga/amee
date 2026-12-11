/* Recherche locale dans un select d'entités. Le select natif reste utilisable sans JavaScript. */
(function () {
  "use strict";

  function sansAccents(texte) {
    return texte.normalize("NFD").replace(/[\u0300-\u036f]/g, "").toLocaleLowerCase("fr");
  }

  function initialiser(select) {
    if (select.multiple || select.dataset.searchableReady) return;
    select.dataset.searchableReady = "1";
    var label = select.id ? document.querySelector('label[for="' + CSS.escape(select.id) + '"]') : null;
    var nom = label ? label.textContent.trim() : "une option";
    var racine = document.createElement("div");
    racine.className = "amee-searchable-select";
    select.parentNode.insertBefore(racine, select);
    racine.appendChild(select);

    var bouton = document.createElement("button");
    bouton.type = "button";
    bouton.className = "amee-searchable-declencheur";
    bouton.setAttribute("aria-haspopup", "listbox");
    bouton.setAttribute("aria-expanded", "false");
    bouton.setAttribute("aria-label", "Choisir " + nom);
    racine.appendChild(bouton);

    var panneau = document.createElement("div");
    panneau.className = "amee-searchable-panneau";
    panneau.hidden = true;
    racine.appendChild(panneau);

    var recherche = document.createElement("input");
    recherche.type = "search";
    recherche.className = "amee-searchable-recherche";
    recherche.placeholder = "Rechercher…";
    recherche.setAttribute("aria-label", "Rechercher dans " + nom);
    panneau.appendChild(recherche);

    var liste = document.createElement("div");
    liste.className = "amee-searchable-options";
    liste.setAttribute("role", "listbox");
    liste.setAttribute("aria-label", nom);
    panneau.appendChild(liste);

    function afficherChoix() {
      var choisi = select.options[select.selectedIndex];
      bouton.textContent = choisi ? choisi.textContent.trim() : "Choisir dans la liste…";
    }
    function fermer() {
      panneau.hidden = true;
      bouton.setAttribute("aria-expanded", "false");
      recherche.value = "";
    }
    function choisir(option) {
      select.value = option.value;
      select.dispatchEvent(new Event("change", { bubbles: true }));
      afficherChoix();
      fermer();
      bouton.focus();
    }
    function filtrer() {
      var terme = sansAccents(recherche.value.trim());
      liste.replaceChildren();
      Array.from(select.options).forEach(function (option) {
        if (option.disabled || (terme && !sansAccents(option.textContent).includes(terme))) return;
        var ligne = document.createElement("button");
        ligne.type = "button";
        ligne.className = "amee-searchable-option";
        ligne.setAttribute("role", "option");
        ligne.setAttribute("aria-selected", option.selected ? "true" : "false");
        ligne.textContent = option.textContent.trim();
        ligne.addEventListener("click", function () { choisir(option); });
        ligne.addEventListener("keydown", function (event) {
          if (event.key === "Escape") { fermer(); bouton.focus(); }
          if (event.key === "ArrowDown" || event.key === "ArrowUp") {
            event.preventDefault();
            var lignes = Array.from(liste.querySelectorAll("button"));
            var index = lignes.indexOf(ligne) + (event.key === "ArrowDown" ? 1 : -1);
            (lignes[index] || recherche).focus();
          }
        });
        liste.appendChild(ligne);
      });
      if (!liste.children.length) {
        var vide = document.createElement("p");
        vide.className = "amee-searchable-vide";
        vide.textContent = "Aucun résultat";
        liste.appendChild(vide);
      }
    }
    bouton.addEventListener("click", function () {
      if (!panneau.hidden) { fermer(); return; }
      document.dispatchEvent(new CustomEvent("amee:searchable:ouvrir", { detail: racine }));
      filtrer();
      panneau.hidden = false;
      bouton.setAttribute("aria-expanded", "true");
      recherche.focus();
    });
    document.addEventListener("amee:searchable:ouvrir", function (event) {
      if (event.detail !== racine) fermer();
    });
    recherche.addEventListener("input", filtrer);
    recherche.addEventListener("keydown", function (event) {
      if (event.key === "Escape") { fermer(); bouton.focus(); }
      if (event.key === "ArrowDown") { event.preventDefault(); (liste.querySelector("button") || recherche).focus(); }
      if (event.key === "Enter") { event.preventDefault(); var premier = liste.querySelector("button"); if (premier) premier.click(); }
    });
    document.addEventListener("pointerdown", function (event) {
      if (!racine.contains(event.target)) fermer();
    });
    select.addEventListener("change", afficherChoix);
    if (label) label.addEventListener("click", function (event) { event.preventDefault(); bouton.focus(); });
    afficherChoix();
  }

  function demarrer() {
    document.querySelectorAll("select.js-searchable").forEach(initialiser);
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", demarrer);
  else demarrer();
})();
