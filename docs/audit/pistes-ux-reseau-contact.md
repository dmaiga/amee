# Pistes d'évolution — interface et réseau de contacts (notes du 2026-12-07)

> **Nature de ce document** : notes prises par le responsable du projet pendant une tournée des interfaces, en parallèle du travail en cours sur la phase backend (P4-1). Ce n'est pas encore une liste de décisions tranchées comme `decisions-ecarts-roster.md` : plusieurs points changent le modèle du produit et doivent être confirmés avant tout développement. Statuts utilisés :
> - **BUG** : correctif, pas de débat.
> - **A FAIRE** : évolution admise, reste à cadrer dans le détail.
> - **A CONFIRMER** : décision à prendre, notamment quand elle revient sur un choix déjà acté ailleurs.
> - **DEJA FAIT** : la fonctionnalité existe déjà, signalé pour éviter un doublon.

## 0. Ce qui existe déjà et répond en partie à la demande

Avant de lister les écarts, un point important : la demande « la mise en contact ne doit pas être forcément liée à une mission » est **DEJA FAIT**. Voir `a-traiter-backend.md`, section 7 ter : `interactions.DemandeContact` permet déjà une demande directe pourvoyeur → consultant, mission optionnelle, avec garde-fous (une demande vivante par couple, délai de 30 jours après refus/retrait, plafond de 20 demandes en attente par pourvoyeur). Le point qui reste réellement ouvert, ce n'est pas le lien à la mission, mais : la demande consultant → consultant (n'existe pas), la messagerie interne (n'existe pas, voir section 4), et le fait que le pourvoyeur ne doit pas voir les autres pourvoyeurs (à vérifier dans l'état actuel du roster/espace pourvoyeur).

## 1. Correctifs rapides (BUG, pas de débat)

| Point | Détail |
|---|---|
| Dashboard pourvoyeur | Retirer le bloc actualités : ce rôle n'a pas accès à cette rubrique, elle ne doit pas apparaître sur son tableau de bord. |
| Brouillon de formulaire consultant (zone géographique) | Le mécanisme de brouillon (`web_public/static/web_public/js/amee-forms.js`, décrit au point 9 de `a-traiter-backend.md`) affiche un message « Ancienne saisie conservée : Bamako, Mali... » qui bloque visuellement le formulaire sans action possible. Il faut une action claire (reprendre la saisie / effacer le brouillon), pas un bandeau qui couvre le formulaire sans suite. A vérifier si le bug est générique au mécanisme de brouillon ou spécifique à ce formulaire. |
| Langue(s) du profil consultant | Remplacer le champ actuel par un formset répétable (bouton « + ajouter une langue »), sans valeur pré-remplie de type « je ne parle pas cette langue » : liste vide par défaut, choix réel de l'utilisateur. |

## 2. Formulaires : wizard et secteur (A FAIRE)

- **Formulaire de mission et formulaire de profil consultant** : remplacer le formulaire long par un parcours en plusieurs étapes (wizard), découpé par bloc métier cohérent (par exemple pour la mission : informations de base → compétences/secteur → conditions → visibilité), avec un récapitulatif final modifiable avant envoi. **A CONFIRMER** : découpage exact des étapes, et si on applique aussi le mécanisme de brouillon (`data-draft`) à chaque étape.
- **Secteur d'activité** : remplacer la saisie libre par une liste de référence (table dédiée ou choix fixes), avec une option « Autre » qui ouvre un champ texte libre si rien ne convient. **A FAIRE** : modéliser le référentiel de secteurs.
- **Champs « standard international » pour la mission** : la demande est d'enrichir le formulaire même si tous les champs ne sont pas toujours utiles, pour se rapprocher d'un standard international de description de mission. Proposition : ne pas importer un référentiel complet (ISO, O*NET...) qu'on ne maintiendrait pas, mais retenir quelques champs à forte valeur et faciles à exploiter (durée estimée, devise, mode de travail à distance/présentiel, niveau d'expérience requis). **A CONFIRMER** : liste définitive des champs retenus.

## 3. Visibilité des missions (A FAIRE)

- Mission publique par défaut, avec option privée choisie par le pourvoyeur.
- Mission privée partageable à des consultants désignés nommément par le pourvoyeur (« déjà travaillé avec »).

Ce point dépend du point 4 : partager une mission à « ses » consultants suppose qu'on sache tracer cette relation (réseau de contacts acceptés), donc à ordonner après la section suivante.

## 4. Réseau de contacts : changement de modèle (A CONFIRMER — impact architecture)

Le modèle de matrice de contacts proposé :

| Relation | Sens de la demande | Résultat une fois acceptée |
|---|---|---|
| Bureau ↔ tout utilisateur | les deux sens | ticket (section 5) |
| Pourvoyeur ↔ Bureau | les deux sens | ticket (section 5) |
| Pourvoyeur → Consultant | initiée **uniquement** par le pourvoyeur | réseau + envoi de missions + messagerie (section 6) |
| Consultant ↔ Consultant | les deux sens | réseau + messagerie + partage de fichiers (section 6) |

Avec opacité stricte : un consultant ne voit pas la liste des pourvoyeurs (hors ceux qui l'ont déjà contacté), les pourvoyeurs ne se voient pas entre eux, les consultants ne se voient pas entre eux hors réseau accepté.

**Analyse** :
- La brique pourvoyeur → consultant existe déjà (`DemandeContact`, voir section 0) : il s'agit de l'étendre à un deuxième cas d'usage, consultant ↔ consultant, avec un sens d'initiation différent (les deux sens autorisés au lieu d'un seul).
- Il manque un état **bloquer/refuser durablement** un utilisateur, distinct du signalement (section 7) : sans ça, la seule réponse à un contact indésirable est le signalement, disproportionné pour un cas de simple refus de contact.
- Risque de sollicitation excessive côté pourvoyeur → consultant : un plafond de demandes en attente existe déjà (20, voir section 0) pour ce sens ; prévoir un plafond équivalent pour consultant → consultant.
- **A CONFIRMER explicitement** : l'opacité pourvoyeur-pourvoyeur et consultant-consultant (hors réseau) doit être vérifiée dans l'état actuel du code (espace pourvoyeur, liste du roster), pas seulement supposée acquise.

## 5. Système de ticket Bureau ↔ utilisateurs (A FAIRE)

Demande de relance/suivi structurée par sujet, dans les deux sens (utilisateur → Bureau et Bureau → utilisateur), accessible aussi aux membres du Bureau entre eux.

**A CONFIRMER** : la frontière avec la messagerie (section 6) si celle-ci existe aussi avec le Bureau. Proposition : le ticket sert pour une demande structurée avec statut et suivi (ex. « problème de paiement », « question d'éligibilité ») ; la messagerie sert à l'échange libre dans le cadre d'une mise en contact acceptée. Sans cette distinction, deux boîtes de réception se chevauchent pour l'utilisateur.

## 6. Messagerie interne et partage de fichiers (A FAIRE — nouveau, pas dans le périmètre actuel)

Nouveau brique : messagerie entre utilisateurs dont la demande de contact a été acceptée (pourvoyeur ↔ consultant, consultant ↔ consultant), avec partage de fichiers (5 Mo max par fichier évoqué dans la note).

**Point important à signaler** : le principe 1 de `decisions-ecarts-roster.md` dit aujourd'hui *« Les échanges qui sortent de la plateforme ne sont pas le problème d'AMEE »* — c'est-à-dire que le modèle actuel est « débloquer les coordonnées (email, téléphone, LinkedIn), puis la conversation continue hors plateforme ». Introduire une vraie messagerie interne est un **changement de ce principe**, pas un ajout neutre. A confirmer consciemment, car cela implique :
- un modèle de données conversation/message séparé, avec stockage et quota par utilisateur (pas seulement 5 Mo par fichier, aussi un quota global) ;
- un contrôle du type de fichier réel à l'upload (cf. point 8 de `a-traiter-backend.md`, déjà posé pour les autres pièces jointes) et une réflexion antivirus ;
- des notifications (in-app + email) pour chaque nouveau message, sinon la messagerie reste invisible pour un utilisateur qui ne revient pas spontanément ;
- un traitement RGPD/APDP supplémentaire : messages et fichiers échangés sont des données personnelles de plus à couvrir dans la politique de confidentialité.

## 7. Signalement, enquête et sanctions intégrés au système (A CONFIRMER — revient sur une décision déjà prise)

**Point important à signaler** : `decisions-ecarts-roster.md` (section Sanctions, et section 5 « Points clos ») indique une décision déjà actée : *« Cadrage du signalement : hors système pour cette phase »* — un pourvoyeur qui veut signaler un problème écrit ou appelle le Bureau, qui ouvre ensuite l'incident et la sanction dans le système lui-même. La note actuelle va plus loin : signalement **par les utilisateurs connectés entre eux** (pas seulement pourvoyeur → Bureau), avec enquête menée par le Bureau et sanction possible.

Ce n'est pas incohérent avec les principes déjà posés (*« Un incident ne sanctionne pas directement »*, enquête puis sanction suivie dans le temps, suivi assuré par le Bureau), mais c'est **un changement de périmètre explicite** : le signalement entrerait dans le système comme fonctionnalité utilisateur, et non plus seulement comme point d'entrée hors-ligne vers le Bureau. A confirmer avant tout développement, et si confirmé :
- traçabilité des actions du Bureau (qui a sanctionné quoi, pourquoi, quand) ;
- statut de compte restreint/suspendu réutilisable pour pourvoyeur et consultant (la base existe déjà côté sanctions consultant, voir `decisions-ecarts-roster.md` section Sanctions) ;
- articulation avec le signalement d'incident déjà existant pendant le feedback de mission (`incident_signale`, `description_incident`), pour ne pas créer deux circuits parallèles.

## 8. Profils enrichis (pourvoyeur et consultant) (A FAIRE)

Accord de principe pour enrichir les deux profils. Point d'attention : un profil enrichi n'a de valeur que s'il est consultable rapidement (voir section 9) — sinon la saisie s'alourdit sans que l'information soit lue. **A CONFIRMER** : liste des champs ajoutés par rôle.

## 9. Harmonisation de l'affichage (ressources / articles / opportunités) (A FAIRE)

Donner le choix liste/carte à l'utilisateur plutôt qu'imposer un format. **A CONFIRMER** : préférence mémorisée globalement pour toute l'application, avec possibilité de override par section, plutôt qu'un choix répété à chaque visite ou section par section sans mémorisation.

## 10. Vocabulaire (mission, contact, invitation) (A FAIRE, dépend des sections 4 et 6)

Si le contact/réseau devient le point d'entrée (et la mission une conséquence d'une relation établie, pas l'inverse), le vocabulaire de l'interface devrait suivre : parler de réseau, connexions, invitations avant de parler de missions, et réserver « mission » au moment où une collaboration concrète démarre. A traiter après que les sections 4 à 7 soient tranchées, pas avant, pour ne pas renommer deux fois.

## Récapitulatif des points à trancher avant tout développement

1. Opacité pourvoyeur-pourvoyeur / consultant-consultant hors réseau : à vérifier dans le code actuel, pas supposer acquis (section 4).
2. Ouverture de la demande de contact consultant ↔ consultant, dans les deux sens (section 4).
3. État « bloquer » un utilisateur, distinct du signalement (section 4).
4. Frontière ticket Bureau / messagerie (section 5).
5. Messagerie interne : confirmer le changement du principe « les échanges hors plateforme ne sont pas le problème d'AMEE » (section 6).
6. Signalement intégré entre utilisateurs + enquête + sanction : confirmer le changement de la décision « hors système pour cette phase » (section 7).
7. Liste des champs retenus pour l'enrichissement des formulaires mission/profil (sections 2 et 8).
8. Découpage des étapes des wizards mission et profil consultant (section 2).

**Why** : garder trace de ces notes avant qu'elles ne se perdent pendant que le travail en cours (P4-1) avance, et éviter que des décisions déjà prises (signalement hors système, demande de contact déjà directe) soient redéveloppées ou recadrées sans s'en rendre compte.
