# Workflow Fonctionnel - Plateforme AMEE

Ce document decrit le fonctionnement metier principal de la plateforme AMEE.

Objectif: faciliter la mise en relation entre pourvoyeurs d'emploi et consultants valides du reseau AMEE, sans intervenir dans l'execution contractuelle des missions.

---

## 1. Inscription utilisateur

Un utilisateur cree un compte sur la plateforme.

Selon son usage, il obtient un compte `CLIENT` (pourvoyeur d'emploi) ou `MEMBER` (membre AMEE). `CONSULTANT` designe un membre valide dans le roster. L'inscription et la confirmation de l'email ne valident pas a elles seules l'adhesion ou le roster.

---

## 2. Adhesion (pilotee par la tresorerie)

L'adhesion est une operation comptable portee par une `Transaction`:
- `type_transaction=ENTREE`
- `categorie=ADHESION`
- `statut=BROUILLON` puis validation en `VALIDEE`

La validation passe par `tresorerie.services.valider_transaction`, qui applique les effets une seule fois. Pour une entree `ADHESION`, le service retrouve ou cree le compte via `email_payeur` si aucun membre n'est rattache, cree la fiche `Membership`, attribue un identifiant membre et envoie un lien de definition de mot de passe au nouveau membre si l'envoi est demande. La transaction conserve son rattachement au compte. Un envoi en echec est journalise ; la validation comptable n'est pas annulee pour autant.

---

## 3. Cotisation (activation / renouvellement)

La cotisation est egalement une `Transaction` (`categorie=COTISATION`).

Au passage `BROUILLON -> VALIDEE`:
- la fiche `Membership` passe au statut `VALIDE` ;
- la date d'expiration est prolongee de 365 jours depuis la date d'expiration future, ou depuis la date du jour si elle est echue.

Une cotisation validee avant l'adhesion peut creer la fiche `Membership`; la validation ulterieure de l'adhesion ne doit pas ajouter une seconde annee. Les paiements des organisations utilisent les categories `ENROLEMENT_ORG` et `COTISATION_ORG`.

---

## 4. Enrolement roster (consultant)

Le membre soumet son profil expert.

Le Bureau AMEE:
- valide ou refuse la candidature

Si valide, le profil est accessible dans le roster aux pourvoyeurs connectes et actifs, sous reserve d'une adhesion en cours, de la disponibilite et de l'absence de sanction bloquante. Le nom et la photo avant mise en contact dependent d'un choix facultatif du consultant.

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
