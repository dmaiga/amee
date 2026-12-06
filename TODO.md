# TODO

## 2026-12-07 — UX des espaces connectés

### Backoffice

- [ ] Repenser la disposition et l'accès aux éléments du backoffice : l'organisation actuelle demande un vrai travail UX. Revoir les rubriques, leur ordre, les libellés et les accès par rôle en partant des tâches réelles.
- [ ] Rendre la rubrique **Finance** conditionnelle et l'afficher uniquement à COMPTA. **À concilier avec la décision précédente :** SUPERADMIN conserve l'accès à la trésorerie; déterminer comment cet accès est présenté si la rubrique de navigation est réservée à COMPTA.
- [ ] Revoir le tableau de bord : retirer les détails « Trésorerie globale », « 1 592 000 FCFA » et « +0 FCFA encaissés (30 j) » s'ils ne sont pas exploitables. Au minimum, ne pas exposer les montants aux rôles qui n'ont pas accès à la comptabilité.
- [ ] Retirer **Paramètres du site** du groupe Organisation et Membres et le placer dans **Administration**, réservé à SUPERADMIN.

### Espace membre/consultant

- [ ] Ajouter un contrôle afficher/masquer au champ de saisie du mot de passe (connexion, définition et réinitialisation). Cela révèle uniquement ce qui est saisi dans le formulaire, jamais le mot de passe enregistré.
- [ ] Intégrer les informations d'adhésion dans **Mon profil** et retirer l'entrée séparée **Adhésion** si toutes les informations utiles s'y trouvent.
- [ ] Depuis le bloc d'adhésion du profil, donner accès au statut et à l'historique des paiements; ne pas faire du statut un simple badge sans prochaine action ou détail utile.
