/* Photo introuvable (fichier absent ou illisible) : l'avatar affiche les initiales au lieu d'une image cassée.
   Les initiales viennent de data-initiales, sinon du nom voisin (.person__name, .expert__name) ou du titre de la page. */
(function () {
  function initiales(texte) {
    var mots = (texte || "").replace(/\s+/g, " ").trim().split(" ").filter(Boolean);
    if (!mots.length) return "?";
    return (mots[0].charAt(0) + (mots.length > 1 ? mots[mots.length - 1].charAt(0) : "")).toUpperCase();
  }
  function remplacer(img) {
    if (img.__remplace || !img.classList.contains("avatar")) return;
    img.__remplace = true;
    var zone = img.closest(".person, .fiche, .item-card, .conv") || img.parentNode;
    var nom = img.dataset.initiales || (zone.querySelector(".person__name, .expert__name, h1, .conv__name") || {}).textContent || img.alt;
    var span = document.createElement("span");
    span.className = img.className;
    span.setAttribute("aria-hidden", "true");
    span.textContent = initiales(nom);
    img.replaceWith(span);
  }
  document.addEventListener("error", function (e) { if (e.target && e.target.tagName === "IMG") remplacer(e.target); }, true);
  document.addEventListener("DOMContentLoaded", function () {
    document.querySelectorAll("img.avatar").forEach(function (img) { if (img.complete && img.naturalWidth === 0) remplacer(img); });
  });
})();
