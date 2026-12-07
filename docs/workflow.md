# Workflow Fonctionnel - Plateforme AMEE

Ce document decrit le fonctionnement metier principal de la plateforme AMEE.

Objectif: faciliter la mise en relation entre pourvoyeurs d'emploi et consultants valides du reseau AMEE, sans intervenir dans l'execution contractuelle des missions.

---

## 1. Inscription utilisateur

Un utilisateur cree un compte sur la plateforme et confirme son adresse email pour activer son compte.

Selon son usage, il obtient un compte `POURVOYEUR` (pourvoyeur d'emploi) ou `MEMBER` (membre AMEE). La confirmation email valide egalement le profil client et ouvre son espace, sans approbation prealable du Bureau. Pour un membre, elle n'active pas l'adhesion: l'examen du dossier et une cotisation valide restent necessaires. `CONSULTANT` designe un membre dont le profil a ete valide dans le roster.

---

## 2. Adhesion (pilotee par la tresorerie)

L'adhesion est une operation comptable portee par une `Transaction`, regroupee dans une `PaymentOperation` idempotente:
- `type_transaction=ENTREE`
- `categorie=ADHESION`
- `statut=BROUILLON` puis validation en `VALIDEE`

La validation passe par `tresorerie.services.valider_transaction`, qui applique les effets une seule fois. Pour une entree `ADHESION`, le service retrouve ou cree le compte via `email_payeur` si aucun membre n'est rattache, cree la fiche `Membership`, attribue un identifiant membre et envoie un lien de definition de mot de passe au nouveau membre si l'envoi est demande. Cette ecriture ne cree pas de periode de cotisation. La transaction conserve son rattachement au compte. Un envoi en echec est journalise ; la validation comptable n'est pas annulee pour autant.

---

## 3. Cotisation (activation / renouvellement)

La cotisation est egalement une `Transaction` (`categorie=COTISATION`).

Au passage `BROUILLON -> VALIDEE`, le service cree une `MembershipPeriod` unique pour cette transaction. La periode dure 365 jours et commence au lendemain de la derniere periode valide encore en cours, ou a la date du jour si aucune periode valide ne couvre aujourd'hui. L'acces membre depend de la presence d'une periode `VALIDE` en cours lorsque des periodes existent. Les champs `date_activation` et `date_expiration` sont conserves comme projection de compatibilite.

La suppression d'une transaction de cotisation cloture la periode qu'elle a emise (`ANNULEE`) et met a jour les dates de compatibilite. Le comptable peut ensuite saisir une nouvelle cotisation. Le snapshot de la transaction supprimee et la cloture sont inscrits dans l'application d'audit, consultable uniquement par le SUPERADMIN; la COMPTA peut supprimer l'ecriture sans consulter cet audit. Les paiements des organisations utilisent les categories `ENROLEMENT_ORG` et `COTISATION_ORG`.

---

## 4. Enrolement roster (consultant)

Le membre soumet son profil consultant, choisit ses expertises et langues, puis renseigne les secteurs et zones depuis le catalogue ou dans les champs libres « Autre ».

Le Bureau AMEE:
- valide ou refuse la candidature

La validation complete est faite une fois. Ensuite, le consultant peut modifier librement son profil sans revalidation automatique. Le Bureau voit la date, l'auteur et l'historique des changements; s'il constate un probleme, il peut suspendre la visibilite et demander une nouvelle verification complete avec motif. Si le profil est valide, il est accessible aux pourvoyeurs connectes sous reserve d'une adhesion active, de la disponibilite et de l'absence de sanction bloquante. Le nom et la photo avant mise en contact dependent d'un choix facultatif du consultant.

---

## 5. Creation d'une mission (client)

Un client cree un besoin:
- titre
- description
- domaine
- localisation
- duree estimee

La mission represente un besoin, pas un contrat.

---

## 6. Mise en relation

Le client selectionne un consultant disponible.

La recherche dans le roster enregistre une `DemandeContact`, avec une mission facultative. Le consultant peut accepter, refuser ou retirer ensuite l'acces. Ses coordonnees professionnelles et son CV partageable sont accessibles au pourvoyeur concerne seulement apres son acceptation. Le Bureau suit les demandes dans `/backoffice/demandes-contact/`. Une invitation ou candidature liee a une mission utilise aussi le modele distinct `ContactRequest` pour le suivi de cette mission.

La recherche client combine le texte (titre, presentation, expertise, secteur et valeurs libres « Autre »), le filtre par secteur catalogue, la localisation, les collaborations precedentes et les recommandations AMEE. Les filtres de texte ne rendent le nom recherchable que si le consultant a autorise sa publication ou si le client a deja acces a son profil.

AMEE agit uniquement comme facilitateur.

---

## 7. Reponse du consultant

Pour une invitation ou candidature de mission (`ContactRequest`), le consultant peut indiquer:
- mission confirmee
- refus
- sans suite

Une mission confirmee devient une collaboration validee.

---

## 8. Suivi et feedback

Apres confirmation:
- le systeme envoie une demande d'evaluation au client
- les feedbacks alimentent la qualite du reseau

---

## 9. Controle qualite

Apres la fin d'une mission, un client peut fournir un feedback:
- note (1 a 5)
- commentaire
- signalement d'incident (optionnel)

Si un incident est signale:
- un `IncidentReview` est cree pour analyse
- un signalement peut etre genere avec des niveaux de gravite

Effets possibles:
- consultant sous surveillance
- suspension temporaire
- examen par le conseil AMEE

---

## 10. Gestion de contenu (CMS)

La plateforme permet de publier:
- articles (actualites, evenements, opportunites, etc.)
- ressources (guides, rapports, etudes de cas)
- opportunites (emplois, appels d'offres, partenariats)

Chaque contenu peut etre:
- publie immediatement ou programme
- reserve aux membres AMEE
- accompagne de fichiers joints ou liens externes

---

## 11. Pilotage backoffice (web)

Le workflow metier est pilote dans l'interface web backoffice:

- authentification: `/login/`
- suivi global: `/backoffice/dashboard/`
- enrolement et paiements: `/backoffice/tresorerie/dashboard/`
- gestion membres: `/backoffice/membres/`
- validation roster: `/backoffice/roster/`
- suivi missions et feedbacks: `/backoffice/missions/`
- suivi des demandes de mise en contact: `/backoffice/demandes-contact/`
- qualite et incidents: `/backoffice/qualite/incidents/`
- CMS interne: `/backoffice/cms/`
- organisations: `/backoffice/organisations/`

Reference detaillee des ecrans et routes:
- `docs/backoffice.md`

---

## Principe fondamental

AMEE:
- facilite la mise en relation
- assure la credibilite du reseau
- ne gere pas les contrats ni l'execution des missions
