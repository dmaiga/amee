# Decisions - Ecarts CDC Roster

> **Décisions du 2026-12-04 :** le roster n'est plus publié sur la vitrine. Sa liste et sa fiche sont réservées aux pourvoyeurs d'emploi connectés et actifs ; le Bureau conserve son accès dans le backoffice. Le nom et la photo ne sont visibles aux pourvoyeurs avant une mise en contact que si le consultant active le choix facultatif, non coché par défaut. Ses coordonnées et son CV de partage ne sont accessibles au pourvoyeur concerné qu'après son acceptation ; il peut retirer cet accès. Il n'y a pas de relecture préalable du résumé par le Bureau. Le règlement du roster reste obligatoire, avec une case non précochée et un texte validé par le responsable du projet dans sa version `2026-12-04.1`. Pour la protection des données, la référence de travail est le cadre malien et l'APDP. Les paragraphes de 2026-11-01 et 2026-11-02 ci-dessous sont historiques ; voir [suivi-ecarts-restants.md](suivi-ecarts-restants.md) pour le reste à faire.

Date: 2026-11-01
Complete `ecarts-cdc-roster.md`. Ce fichier tranche, point par point, ce qui est un vrai ecart a corriger et ce qui est une evolution assumee du cahier des charges (CDC) initial. Les decisions viennent du responsable du projet.

Statuts utilises:
- **ECART**: a corriger dans le code.
- **EVOLUTION**: le CDC initial est depasse, le code actuel est la regle. A documenter, rien a corriger.
- **HORS PERIMETRE**: non pris en charge pour l'instant.
- **A CONFIRMER**: decision pas encore prise ou deduite, a valider.

## 1. Principes retenus

1. **Le contact passe par la plateforme.** Les profils du roster sont publies sans identifiant ni moyen de contact. Une fois connecte, un utilisateur eligible voit l'experience et les autres donnees qui ne permettent pas le contact. Le contact est initie dans la plateforme, puis accepte ou refuse par le consultant. Les echanges qui sortent de la plateforme ne sont pas le probleme d'AMEE.
2. **Le feedback est optionnel.** Pour les missions initiees dans la plateforme, un feedback est demande au pourvoyeur d'emploi, sans obligation de repondre. Il alimente un classement des consultants qui doit etre equitable et resister aux abus.
3. **Un incident ne sanctionne pas directement.** Une declaration d'incident ne publie rien sur le consultant. Une enquete est menee, et si elle se confirme, une sanction est appliquee puis suivie dans le temps. Le suivi est assure par le Bureau, pas seulement par le pourvoyeur d'emploi.
4. **Deux profils distincts.** Le consultant a un profil personnel qu'il modifie librement, et un profil roster qui doit etre valide. Une modification d'un champ du profil roster repasse par la validation, et le consultant est prevenu avant.

## 2. Decisions par theme

### Enrolement et eligibilite

| Point du CDC | Decision | Detail |
|---|---|---|
| Diplomes, options 1 et 2, calcul d'eligibilite | ECART | A modeliser: diplome principal et annee, autre diplome et annee, annees d'experience, option d'eligibilite. |
| Decision a 4 issues (option 1 / option 2 / soumis conseil / non eligible) | ECART | A remplacer ou completer par des statuts qui reflètent ces issues. |
| Etape Secretariat distincte | EVOLUTION | En pratique le secretaire n'examine aucun dossier. Les personnes habilitees a se connecter au backoffice peuvent valider un candidat s'il a paye adhesion et cotisation. Seule la tresorerie valide les paiements. Pas de role `SECRETARIAT` a creer. |
| Reglement signe | ECART (simplifie) | Pas de signature: le candidat accepte les conditions (case a cocher horodatee) et c'est suffisant. |
| Structure d'inscription (colonnes du CDC) | ECART | Le formulaire d'enrolement est propre au roster et suit la structure definie dans `Roaster AMEE_VP001.docx`. Toute colonne non conforme est un ecart (diplomes, niveau CECRL des langues, mots-cles d'expertise standardises, email et telephone professionnels avec indicatif pays). |
| `ID_Consultant` | ECART (choix propose) | Voir section 3. |

Qui valide un candidat: le **Bureau** et la **tresorerie** peuvent tous les deux le faire. La condition premiere est que la tresorerie ait enregistre dans son registre que le candidat a paye et est membre de l'association. Sans cet enregistrement, la validation est refusee.

Consequence a traiter: aujourd'hui tout utilisateur connecte accede au backoffice (voir `dette-technique.md`, point 1), et le code mentionne un role `SECRETARIAT` qui n'existe pas. A aligner: roles `BUREAU` et `COMPTA` seulement, avec controle du paiement valide avant toute validation roster.

### Sanctions

| Point du CDC | Decision | Detail |
|---|---|---|
| Duree de suspension (1 a 3 mois) | ECART | Date de fin et levee de la suspension. |
| Compteur sur 12 mois | ECART | Comptage des signalements sur 12 mois et passage au niveau suivant. |
| Effet du niveau 3 (examen conseil, bannissement) | ECART | Aujourd'hui sans effet dans le code. |
| Mediation et formation | ECART | Voir la distinction ci-dessous. |

Distinction demandee entre ce qui se passe **dans** le systeme et **hors** du systeme:
- **Dans le systeme**: enregistrement du signalement, niveau, dates, statut du consultant, visibilite dans les suggestions, historique.
- **Hors systeme**: discussion de mediation, decision du conseil, webinaires et mentorat. Le systeme n'en garde que la trace (date, decision, commentaire).

Signalement par le client: laisse hors systeme pour cette phase. Un client qui veut signaler un probleme ecrit au Bureau ou l'appelle. Le Bureau ouvre ensuite l'incident et la sanction dans le systeme. Seule la declaration d'incident pendant le feedback (oui/non et details) reste dans la plateforme.

### Qualite et feedback

| Point du CDC | Decision | Detail |
|---|---|---|
| Feedback anonyme et cloisonne entre pourvoyeur et consultant | EVOLUTION | Jugee irrealiste: tout cloisonner rend le controle difficile. La plateforme garde le lien, le contact reste dans la plateforme. |
| Enquete automatique sur toute mauvaise note | EVOLUTION | L'enquete s'ouvre sur declaration d'incident, pas sur une simple mauvaise note. |
| Classement automatique et suggestions | EVOLUTION (retire) | Le classement automatique est abandonne. Une mission peut durer 2 ans pour un tres bon consultant, qui ne serait pas recompense, alors qu'un mauvais consultant enchainant des missions d'une semaine avec un client indulgent serait mis en avant. Pas de score, pas de sur-ingenierie. |
| Certification "Recommande par l'AMEE" | ECART (regle modifiee) | Plus de calcul automatique (ni 5 evaluations positives, ni 5 missions). Le Bureau designe lui-meme les consultants recommandes (marque manuelle). Filtrer par "recommande" affiche tous les recommandes. A retirer: la propriete `User.est_recommande_amee` actuelle. |
| Aide au Bureau | ECART | Donner aux membres du Bureau, et a eux seuls, la liste des consultants actifs et sollicites (et les infos utiles pour decider qui recommander). Le classement eventuel reste entre les mains du Bureau. |
| Declaration d'incident | OK | L'incident est declare pendant le feedback: le client indique oui ou non, et en cas de oui il donne les details (`incident_signale` et `description_incident`). Deja conforme. |
| DNACPN et commission | HORS PERIMETRE | Non pris en charge pour l'instant. |
| Resume anonymise des feedbacks (seuil de 10 consultations) | ECART | Conserve, et accessible dans l'espace du consultant. Absent du code aujourd'hui. Seuil de 10 conserve du CDC. |

### Donnees et vie privee

| Point du CDC | Decision | Detail |
|---|---|---|
| Consentement obligatoire de publication | ECART | A retirer. |
| Visibilite des profils | ECART | Site public: membres du roster valides, sans identifiant. Apres connexion: experience et donnees non permettant le contact. Est eligible toute personne identifiee possedant un compte actif; les visiteurs n'y ont pas acces. Le site public n'affiche aujourd'hui que des compteurs. |
| Blocage de l'impression et de l'edition | EVOLUTION | Pas de blocage de l'impression. La protection repose sur l'authentification: il faut etre connecte avec un compte actif pour voir un profil. Un utilisateur desactive perd l'acces, donc aussi la visibilite des profils. |
| Rappels periodiques de mise a jour | ECART | A conserver (pas encore implemente). |
| Modification d'un profil valide | ECART | Separer profil personnel (libre) et profil roster. Seuls les champs issus du formulaire d'integration au roster exigent une validation: pour changer une de ces informations, le consultant soumet de nouveau le formulaire. Les autres informations du profil personnel se modifient librement. Aujourd'hui toute modification remet le statut a `SOUMIS`. |

## 3. Choix proposes (a valider)

- **`ID_Consultant`**: le CDC donnait `1001, 1002...`, mais le projet identifie deja les membres par `MEM-AAAA-NNN`. Je propose le meme format pour les consultants: `CON-AAAA-NNN`, genere a la validation du profil roster (l'annee de validation, un compteur par annee), stocke dans un champ dedie et non reutilise. Cela garde un identifiant lisible, distinct de la cle interne, et coherent avec celui des membres. Si tu preferes `1001, 1002...`, c'est un simple compteur.

## 4. Points non tranches

- Contenu exact de la liste "consultants actifs et sollicites" pour le Bureau (colonnes, filtres, periode). Ce point releve du contenu et de l'interface: traite plus tard.

## 5. Points clos

- Definition de "mission menee dans le systeme", poids missions/evaluations, consultant sans feedback: sans objet, plus de classement automatique.
- Champs soumis a revalidation: ceux du formulaire d'integration au roster.
- Cadrage du signalement: hors systeme pour cette phase.
- Impression des profils: pas de blocage, l'acces authentifie suffit.
- Sanctions (duree de suspension, compteur sur 12 mois, effet du niveau 3, mediation): restent des ecarts a implementer, la partie contenu et interface etant faite plus tard.

## 6. Revision du 2026-11-02: le cloisonnement est retire petit a petit

Cette revision precise les principes 1 et la ligne « Visibilite des profils » ci-dessus:
- Plus d'attente d'une collaboration: une **demande de mise en contact acceptee** par le consultant donne au pourvoyeur d'emploi l'acces a ses informations de contact et a son CV.
- Le consultant peut **choisir (opt-in, facultatif)** de publier nom, prenom et photo sur le site public. Il faut se connecter pour voir le reste.
- Details et travaux a faire: `a-traiter-backend.md`, point 7 ter.
