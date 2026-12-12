# Workflow fonctionnel de la plateforme AMEE

Ce document décrit le fonctionnement métier de la plateforme. Les mots employés suivent le [glossaire de l'interface](vocabulaire.md) : **appel à mission**, **candidature**, **invitation**, **mise en relation**, **mission** (réservé à la collaboration confirmée).

Objectif : faciliter la mise en relation entre pourvoyeurs d'emploi et consultants validés du réseau AMEE, sans intervenir dans l'exécution contractuelle des missions.

Parcours d'ensemble :

```
Inscription ─► Adhésion et cotisation ─► Dossier roster ─► Consultant validé
                                                              │
Pourvoyeur ─► Appel à mission ─► Candidature ─► Invitation ─► Mission ─► Retour d'expérience
      │                                                  ▲
      └──────────► Mise en relation ◄────────────────────┘ (consultant ↔ consultant aussi)
                        │
                        ├─ Messagerie
                        └─ Blocage

À tout moment : signalement ─► incident ─► sanction · ticket d'assistance · notifications
```

---

## 1. Rôles et statuts d'un compte

| Rôle | Qui | Comment on l'obtient |
|---|---|---|
| `VISITEUR` | Candidat à l'adhésion | Inscription publique, adresse e-mail confirmée |
| `MEMBER` | Membre AMEE | Adhésion enregistrée par la trésorerie |
| `CONSULTANT` | Membre dont le profil est validé dans le roster | Validation du dossier par le Bureau |
| `POURVOYEUR` | Pourvoyeur d'emploi (organisation) | Inscription publique, adresse e-mail confirmée |
| `BUREAU`, `COMPTA`, `SUPERADMIN` | Équipe de l'association | Attribué par l'administration |

Les membres du **mandat en cours** (avec une adhésion active) accèdent aussi aux écrans du Bureau, y compris les paramètres du site et la file d'e-mails, sans changer de rôle. **Passage de mandat sans contrainte** : le mandat « en cours » est le mandat actif s'il a déjà ses membres, sinon le dernier mandat qui en a. La date de fin ne coupe rien (les mandats sont souvent reconduits) et activer ou clôturer un mandat vide n'enferme personne dehors : l'équipe sortante garde son accès jusqu'à ce que le nouveau Bureau soit saisi, ce qu'elle peut faire elle-même dans « Mandats ».

Chaque compte porte un **statut qualité** : `NORMAL`, `SURVEILLANCE`, `SUSPENDU` ou `BANNI` (voir §12). Un compte suspendu ou banni est **restreint** : il garde l'accès à ses données mais ne peut plus engager de nouvelle relation.

---

## 2. Inscription et accès

1. **Inscription publique** : un pourvoyeur ou un candidat à l'adhésion remplit un formulaire protégé contre les abus (délai minimal, limites par adresse IP et par e-mail). Le compte est créé **inactif**, sans mot de passe utilisable.
2. **Confirmation** : l'utilisateur reçoit un lien à usage unique, confirme son adresse et choisit son mot de passe. Le compte devient actif. Pour un **pourvoyeur**, la confirmation valide aussi son profil et ouvre son espace, **sans approbation préalable du Bureau**. Pour un **candidat**, elle n'active pas l'adhésion : l'examen du dossier et une cotisation valide restent nécessaires.
3. **Adresse déjà inscrite** : la réponse est identique à une inscription normale ; le titulaire reçoit un e-mail l'invitant à se connecter ou à réinitialiser son mot de passe. Rien n'indique au visiteur qu'un compte existe.
4. **Mot de passe oublié** : la page répond de la même façon pour toute adresse. L'e-mail de réinitialisation n'est envoyé qu'à un **compte actif** ; une adresse inconnue ou un compte jamais confirmé ne reçoit rien. La page oriente alors vers le renvoi du lien de confirmation. Ce comportement est voulu : il empêche de deviner quelles adresses ont un compte.
5. **Comptes créés par la trésorerie ou le Bureau** : l'utilisateur reçoit un lien pour définir son mot de passe ; aucun mot de passe n'est jamais envoyé.

Les comptes jamais confirmés et les candidats sans dossier sont purgés automatiquement (§14).

---

## 3. Adhésion (pilotée par la trésorerie)

L'adhésion est une opération comptable portée par une `Transaction`, regroupée dans une `PaymentOperation` idempotente :
- `type_transaction=ENTREE`
- `categorie=ADHESION`
- `statut=BROUILLON` puis validation en `VALIDEE`

La validation passe par `tresorerie.services.valider_transaction`, qui applique les effets une seule fois. Pour une entrée `ADHESION`, le service retrouve ou crée le compte via `email_payeur` si aucun membre n'est rattaché, crée la fiche `Membership`, attribue un identifiant membre (rôle `MEMBER`) et envoie un lien de définition de mot de passe au nouveau membre si l'envoi est demandé. Cette écriture ne crée pas de période de cotisation. La transaction conserve son rattachement au compte. Un envoi en échec est journalisé ; la validation comptable n'est pas annulée pour autant.

---

## 4. Cotisation (activation et renouvellement)

La cotisation est également une `Transaction` (`categorie=COTISATION`).

Au passage `BROUILLON -> VALIDEE`, le service crée une `MembershipPeriod` unique pour cette transaction. La période dure 365 jours et commence au lendemain de la dernière période valide encore en cours, ou à la date du jour si aucune période valide ne couvre aujourd'hui. L'accès membre dépend de la présence d'une période `VALIDE` en cours lorsque des périodes existent. Les champs `date_activation` et `date_expiration` sont conservés comme projection de compatibilité.

La suppression d'une transaction de cotisation clôture la période qu'elle a émise (`ANNULEE`) et met à jour les dates de compatibilité. Le comptable peut ensuite saisir une nouvelle cotisation. Le snapshot de la transaction supprimée et la clôture sont inscrits dans l'application d'audit, consultable uniquement par le SUPERADMIN ; la COMPTA peut supprimer l'écriture sans consulter cet audit. Les paiements des organisations utilisent les catégories `ENROLEMENT_ORG` et `COTISATION_ORG`. Les montants affichés sur le site (frais d'adhésion, cotisations) se règlent dans les paramètres du site ; les montants réellement encaissés restent saisis par la trésorerie.

---

## 5. Dossier roster (consultant)

**Dépôt.** Le membre remplit son dossier dans un formulaire en **5 étapes** avec récapitulatif modifiable : éligibilité et CV → formation → profil professionnel (titre, résumé, séniorité, secteurs et zones du catalogue ou en champ libre « Autre ») → langues (liste répétable, sans valeur pré-remplie) et domaines d'expertise → coordonnées professionnelles, choix de visibilité et acceptation du règlement. L'acceptation du **règlement du roster** est obligatoire ; sa date et sa version sont conservées.

**Éligibilité.** Option 1 : licence ou plus en environnement (ou domaine connexe) et 2 ans d'expérience. Option 2 : 5 ans d'expérience avec un autre diplôme, dossier soumis au Conseil. Le Bureau décide, et la décision est enregistrée à la date du jour au nom de l'utilisateur connecté, y compris celle rapportée du Conseil (`NON_EVALUEE`, `ELIGIBLE_OPTION1`, `SOUMIS_CONSEIL`, `ELIGIBLE_OPTION2`, `NON_ELIGIBLE`) ; un motif n'est exigé que pour un refus ou une soumission au Conseil.

**Statut du dossier** : `BROUILLON` → `SOUMIS` → `VALIDE` ou `REFUSE`. Le Bureau valide ou refuse ; le rôle du compte passe à `CONSULTANT` et un identifiant consultant est attribué à la première validation.

**Après validation.** La validation complète est faite une fois. Ensuite le consultant modifie librement son profil sans revalidation automatique. Le Bureau voit la date, l'auteur et l'historique des changements ; s'il constate un problème, il peut suspendre la visibilité et demander une nouvelle vérification complète avec motif (`VALIDE` → `SOUMIS`).

**Visibilité.** Un profil est présenté aux pourvoyeurs connectés s'il est validé, que le consultant est **disponible**, que son adhésion est active et qu'il n'est ni suspendu ni banni. Le consultant peut se déclarer indisponible depuis son espace. Son nom et sa photo ne sont montrés avant une mise en relation que s'il l'a choisi (case facultative, non cochée par défaut) ; il peut retirer ce choix. Le Bureau peut marquer un profil « Recommandé par l'AMEE ».

---

## 6. Appel à mission (pourvoyeur)

Un pourvoyeur publie un **appel à mission** : il représente un besoin, pas un contrat. Il se crée en **4 étapes** avec récapitulatif modifiable :

1. informations de base (titre, objectif, description) ;
2. compétences et secteur (domaine d'expertise, niveau d'expérience requis, livrables attendus) ;
3. conditions (localisation, mode de travail, charge estimée en jours, budget et devise) ;
4. visibilité et date limite.

**Visibilité.** Un appel est **public par défaut** : tous les consultants du roster le voient jusqu'à sa date limite (obligatoire pour un appel public). Le pourvoyeur peut le rendre **privé** : seuls les consultants qu'il désigne le voient. Il les choisit parmi les consultants avec qui il est déjà en relation (mise en relation acceptée), à la création ou plus tard depuis la fiche de l'appel, où il peut aussi en retirer. Un appel privé sans consultant désigné n'est visible de personne. Un consultant désigné est notifié ; un appel public notifie tous les consultants validés.

**Statuts de l'appel** : `BROUILLON`, `ACTIVE` (affiché « Ouvert »), `TERMINEE` (« Clôturé »), `ANNULEE`. **Clôturer** un appel termine les missions confirmées, classe sans suite les invitations en attente et clôture les candidatures sans décision.

Un compte restreint (§12) ne peut plus publier d'appel.

---

## 7. De la candidature à la mission

Deux chemins mènent à une invitation :

- **Candidature.** Un consultant répond à un appel public (ou à un appel privé qui lui est réservé) avec une note de motivation (50 à 500 mots) et au moins une proposition technique ou financière. Le pourvoyeur la retient ou la refuse (`EN_ATTENTE` → `RETENU` ou `REFUSE`, ou `MISSION_CLOTUREE` si l'appel est clôturé sans décision). Une candidature retenue crée une **invitation** et notifie le consultant.
- **Invitation directe.** Le pourvoyeur invite un consultant du roster à l'un de ses appels.

**Invitation** (`ContactRequest`) : `ENVOYE` → le consultant l'**accepte** (`MISSION_CONFIRME`), la **décline** (`REFUSE`), ou elle devient `SANS_SUITE` si l'appel est clôturé. L'acceptation vaut accord pour partager ses coordonnées avec le pourvoyeur : la **mission** démarre, la mise en relation entre les deux est accordée automatiquement et chacun reçoit un e-mail de confirmation (récapitulatif et interlocuteur à joindre), une seule fois.

**Fin de mission.** Le pourvoyeur termine la mission (`MISSION_CONFIRME` → `MISSION_TERMINEE`), seul ou en clôturant l'appel. Une mission terminée ouvre le retour d'expérience (§10).

Un compte restreint ne peut ni postuler ni inviter.

---

## 8. Mise en relation et réseau

La **mise en relation** (`DemandeContact`) est le lien accepté entre deux personnes pour échanger. Elle existe dans deux cas :

- **Pourvoyeur → consultant** : depuis la recherche dans le roster, avec une mission facultative. Si le consultant accepte, le pourvoyeur accède à ses coordonnées professionnelles et à son CV partageable ; le consultant peut **retirer** cet accès à tout moment. Les diplômes, pièces d'adhésion et CV d'évaluation ne sont jamais transmis.
- **Consultant ↔ consultant**, dans les deux sens, depuis le **réseau** (annuaire des autres consultants du roster). L'acceptation crée une relation de réseau **sans partage de coordonnées ni de CV**. Un consultant qui n'a pas choisi de se montrer apparaît sous son identifiant et son titre, et son nom n'est révélé qu'après acceptation.

Statuts : `EN_ATTENTE` → `ACCEPTEE`, `REFUSEE` ou `RETIREE` (accès retiré).

Règles communes :
- une seule demande vivante par couple demandeur / destinataire ; une demande reçue empêche l'envoi de la demande inverse ;
- après un refus ou un retrait, une nouvelle demande n'est possible qu'après **30 jours** ;
- le nombre de demandes en attente est plafonné (**20 par défaut**, réglable dans les paramètres du site) ; le Bureau voit les demandeurs qui approchent du plafond ;
- un compte restreint ne peut plus en envoyer.

**Blocage.** Toute personne peut en bloquer une autre : les demandes en cours entre elles sont closes (en attente refusées, accès retirés), plus aucune demande n'est possible dans aucun sens, et chacune disparaît des listes de l'autre sans être prévenue. Un blocage est distinct d'un signalement. Les collaborations de mission déjà confirmées ne sont pas affectées.

---

## 9. Messagerie interne

Deux personnes dont une mise en relation est **acceptée** peuvent échanger dans une conversation unique par paire, avec pièces jointes (PDF, JPG, PNG, WebP, **5 Mo** maximum, type réel contrôlé, images recompressées sans métadonnées, stockage privé).

- Seuls les deux participants lisent la conversation ; le Bureau n'y a pas accès. Pour échanger avec le Bureau : ticket d'assistance (§13).
- Si la relation prend fin, la conversation reste lisible en **lecture seule** ; après un blocage, elle disparaît des écrans de part et d'autre ; un compte restreint ne peut plus écrire.
- Le nombre de messages non lus s'affiche dans la barre latérale et la liste se met à jour par rafraîchissement périodique (pas de temps réel). Aucun e-mail par message.

---

## 10. Retour d'expérience

Après une mission terminée, le pourvoyeur reçoit un e-mail (une seule fois) l'invitant à donner :
- une note de 1 à 5 ;
- un commentaire.

Le consultant ne voit un résumé **anonymisé** de ses évaluations qu'à partir de 10 évaluations. Un problème sérieux ne se déclare plus dans le feedback : il se **signale** séparément (§11). Le Bureau peut relancer la demande de retour si elle n'est pas partie.

---

## 11. Signalement, incident et sanction

**Signalement.** Depuis la fiche d'une mission confirmée ou terminée, le pourvoyeur **ou** le consultant peut signaler un problème : catégorie et description (20 caractères minimum). Un seul signalement en cours par auteur et par mission. La personne visée n'en voit ni le contenu ni l'auteur. Le Bureau est notifié.

**Incident.** Chaque signalement ouvre un incident instruit par le Bureau : `OUVERT` → affectation d'un enquêteur (`ENQUETE`, l'enquêteur est prévenu par notification, e-mail et tâche du tableau de bord ; il doit avoir accès à la gestion, et lui seul peut statuer) → décision de l'enquêteur → `CLOTURE`. Décision : *non-lieu* ou *sanction*. Chaque action du Bureau (réception, affectation, passage en analyse, clôture, sanction, médiation, levée de suspension, décision du Conseil) est consignée dans un **journal** (qui, quoi, quand) visible dans le dossier de l'incident.

**Sanction** (consultant **ou** pourvoyeur). Le niveau suit le nombre de sanctions des 12 derniers mois de la personne :
1. avertissement : compte sous **surveillance** (rien n'est restreint), médiation hors plateforme dont la trace est consignée ;
2. suspension de 1 à 3 mois, avec date de fin et levée (automatique à l'échéance ou décidée par le Bureau) ;
3. suspension jusqu'à l'examen du **Conseil**, qui décide d'un bannissement ou d'une réintégration sous surveillance (décision prise hors plateforme, tracée).

**Compte restreint** (suspendu ou banni) : ne peut plus publier d'appel, postuler, inviter, demander une mise en relation ni écrire de message ; garde l'accès à ses données, à ses tickets et à la page de sa situation. Un consultant suspendu disparaît aussi du roster. Un pourvoyeur banni n'a plus de connexion. La personne sanctionnée est informée de la mesure (notification et e-mail) et peut la contester par un ticket.

---

## 12. Statut qualité

| Statut | Effet |
|---|---|
| `NORMAL` | Aucun |
| `SURVEILLANCE` | Informatif ; toutes les fonctions restent disponibles |
| `SUSPENDU` | Compte restreint ; un consultant n'apparaît plus dans le roster |
| `BANNI` | Compte restreint ; un pourvoyeur ne peut plus se connecter |

---

## 13. Assistance : tickets avec le Bureau

Un **ticket** est un échange avec le Bureau, jamais entre deux utilisateurs : utilisateur → Bureau, Bureau → utilisateur, ou **interne** entre membres du Bureau (invisible des utilisateurs). Statuts : `OUVERT` → `EN_COURS` → `RESOLU`. La première réponse du Bureau passe le ticket en cours ; une réponse de l'utilisateur sur un ticket résolu le rouvre ; l'utilisateur peut seulement indiquer que sa demande est résolue. Il n'y a pas d'assignation : tout le groupe de gestion voit et répond, et la liste indique à qui est le tour (le dernier message vient-il de l'utilisateur ou du Bureau). Un message peut porter une pièce jointe (PDF, Word, image) rangée en stockage privé et supprimée avec le ticket. Accessible aux membres, consultants et pourvoyeurs, même avec une adhésion expirée.

---

## 14. Notifications, e-mails et conservation

**Notifications internes** : invitations, candidatures, mises en relation, appels à mission, tickets, signalements, sanctions. Un e-mail ne part que pour les événements qui l'exigent : confirmation d'adresse, lien d'accès ou de réinitialisation, mise en relation demandée ou décidée, mission confirmée, demande de retour, réponse du Bureau à un ticket, sanction, newsletter.

**Envoi des e-mails.** Deux canaux. *Immédiat* : ce qui porte un lien secret (confirmation d'adresse, lien de mot de passe, mot de passe oublié, confirmation d'abonnement à la lettre), le formulaire de contact et « un compte existe déjà » ; l'e-mail part dans la requête et n'est jamais écrit en base. *Différé* : tout le reste ; l'e-mail est déposé dans une file et part dans la minute, par lots, sans dépasser le plafond horaire de l'hébergeur. Un e-mail ne peut être envoyé que par `amee/courrier.py::envoyer`, qui refuse un type non classé. Suivi dans « File d'e-mails » (Bureau et SUPERADMIN). Détail : `docs/deploy/cron.md`.

**Conservation.** Les durées se règlent dans les paramètres du site (valeurs par défaut) et la commande planifiée `purger_donnees_anciennes` supprime les données échues :

| Donnée | Durée |
|---|---|
| Messages et pièces jointes | 24 mois après le dernier message, si la relation n'est plus active |
| Tickets résolus | 24 mois après la résolution |
| Signalements classés sans suite | 12 mois après la clôture |
| Signalements avec sanction | 36 mois après la fin des effets de la sanction |
| Notifications lues | 12 mois |
| Journal des e-mails (destinataire, objet, statut ; contenu supprimé à l'envoi) | 30 jours (90 pour un échec) |
| Bannissement | tant que la mesure s'applique (revue tous les 5 ans) |
| Corbeille du CMS (articles, ressources, opportunités, galeries, photos, vidéos) | 30 jours, puis suppression définitive avec les fichiers |

Sont aussi purgés : comptes jamais confirmés (7 jours), candidats sans dossier (60 jours), journal anti-abus (7 jours), abonnements newsletter non confirmés (7 jours), fichiers privés sans ligne en base (conversions de vidéo abandonnées, pièces orphelines). Détail : `docs/deploy/cron.md`.

---

## 15. Gestion de contenu (CMS)

La plateforme permet de publier :
- articles (actualités, événements, opportunités, etc.)
- ressources (guides, rapports, études de cas)
- opportunités (emplois, appels d'offres, partenariats)

Chaque contenu peut être :
- publié immédiatement ou programmé
- réservé aux membres AMEE
- accompagné de fichiers joints ou liens externes

Les membres choisissent d'afficher ces contenus en cartes ou en liste (préférence mémorisée dans leur navigateur). La lettre d'information reprend les contenus publics aux abonnés confirmés.

---

## 16. Pilotage backoffice (web)

Le workflow métier est piloté dans l'interface web du backoffice :

- authentification : `/login/`
- suivi global : `/backoffice/dashboard/`
- enrôlement et paiements : `/backoffice/tresorerie/dashboard/`
- gestion des membres : `/backoffice/membres/`
- pourvoyeurs d'emploi : `/backoffice/pourvoyeurs/`
- validation du roster : `/backoffice/roster/`
- journal des appels à mission et des missions : `/backoffice/missions/`
- mises en relation et signalements : `/backoffice/demandes-contact/`
- incidents (dossier, journal) : `/backoffice/qualite/incidents/`
- sanctions : `/backoffice/qualite/sanctions/`
- tickets d'assistance : `/tickets/`
- CMS interne et newsletter : `/backoffice/cms/`, `/backoffice/newsletter/`
- mandats et fonctions du Bureau : `/backoffice/mandats/`, `/backoffice/fonctions/`
- organisations : `/backoffice/organisations/`
- paramètres du site (coordonnées, tarifs, plafond de demandes, référence APDP, durées de conservation) : `/backoffice/parametres/`

Référence détaillée des écrans et routes : [gestion.md](gestion.md).

---

## Principe fondamental

AMEE :
- facilite la mise en relation
- assure la crédibilité du réseau
- ne gère pas les contrats ni l'exécution des missions
