# Revue des statuts et transitions — P4

**Statut : étape 6 implémentée.** Les cycles métier retenus, leurs transitions, les historiques et les protections de rôle sont raccordés. La revue statique des écrans concernés est terminée.

## Convention retenue

Les statuts restent propres à chaque modèle : ils décrivent une phase métier et ne remplacent pas une permission, une échéance, une publication ou l’état d’un autre objet. Chaque parcours a une source de vérité et un graphe explicite. Les écritures passent par des commandes métier protégées côté serveur; les changements importants sont journalisés.

Une écriture validée erronée peut être supprimée par le comptable; son snapshot reste dans l’application d’audit. Si elle a produit une période d’adhésion, la période est clôturée avant qu’une nouvelle cotisation puisse être saisie. L’expiration d’une adhésion valide est calculée depuis sa période. Les décisions d’éligibilité sont distinctes du statut de validation du profil. Les anciennes données redondantes sont réalignées depuis leur source de vérité avant retrait du champ.

## Parcours couverts

| Modèle / parcours | États et contrat |
|---|---|
| `Mission` | `BROUILLON → ACTIVE/ANNULEE`; `ACTIVE → TERMINEE/ANNULEE`. Les états terminaux ne se réouvrent pas implicitement. Publication et visibilité restent déterminées par les champs dédiés. |
| `MissionApplication` | `EN_ATTENTE → RETENU/REFUSE/MISSION_CLOTUREE`. La clôture sans décision ne remplace pas une décision déjà prise. Une invitation issue d’une candidature y est liée par FK. |
| `ContactRequest` (invitation/collaboration) | `ENVOYE → MISSION_CONFIRME/SANS_SUITE/REFUSE`; `MISSION_CONFIRME → MISSION_TERMINEE`. Le booléen de collaboration est calculé depuis les états métier. |
| `DemandeContact` (accès direct) | `EN_ATTENTE → ACCEPTEE/REFUSEE/RETIREE`; `ACCEPTEE → RETIREE`. Le retrait révoque l’accès; une nouvelle demande est un nouveau dossier. Ce parcours ne crée pas une collaboration de mission. |
| `Membership` | `EN_ATTENTE → VALIDE/REFUSE`; l’accès membre actif tient aussi compte de la date d’expiration. |
| `ConsultantProfile.statut` | `BROUILLON → SOUMIS/REFUSE`; `SOUMIS → VALIDE/REFUSE`; `VALIDE/REFUSE → SOUMIS` pour une nouvelle soumission. |
| `ConsultantProfile.eligibilite_decision` | `NON_EVALUEE → ELIGIBLE_OPTION1/SOUMIS_CONSEIL/NON_ELIGIBLE`; `SOUMIS_CONSEIL → ELIGIBLE_OPTION2/NON_ELIGIBLE`. Une modification des pièces concernées relance une évaluation et conserve l’historique. |
| `IncidentReview` | `OUVERT → ENQUETE/ANALYSE/CLOTURE`; `ENQUETE ↔ ANALYSE`; ces deux états peuvent aller à `CLOTURE`. |
| `Transaction` | `BROUILLON → VALIDEE/ANNULEE`. Une transaction validée n’est pas modifiée directement. |
| `ClientProfile.statut_onboarding` | Transitions explicites entre `EMAIL_A_CONFIRMER`, `AUTO`, `EN_ATTENTE`, `VALIDE`, `REFUSE` et `SUSPENDU`; le refus reste terminal et la suspension est distincte de `User.is_active`. |
| `User.statut_qualite` | Transitions explicites entre `NORMAL`, `SURVEILLANCE`, `SUSPENDU` et `BANNI`; la durée d’une suspension reste portée par `Signalement`. |
| `AbonneNewsletter.statut` | `EN_ATTENTE → CONFIRME/DESABONNE`; `CONFIRME → DESABONNE`; un nouvel abonnement après désabonnement repart en attente. |

Les codes restent propres à leur modèle, en majuscules et sans accent. `workflow.transition_status` vérifie le graphe, verrouille l’enregistrement et consigne l’acteur, la date, l’ancien/nouvel état et le motif dans `StatusTransitionHistory`. Les décisions d’éligibilité disposent aussi de leur registre métier avec date, auteur/référence, opérateur et motif.

## Corrections et écrans livrés

- L’examen local a révélé 19 profils consultant dont `eligibilite_validee` contredisait `eligibilite_decision`. La décision étant la source de vérité, la migration réaligne le booléen dérivé avant de retirer la colonne.
- Le booléen `est_collaboration_validee` est retiré et calculé depuis les états de collaboration. Une valeur historique redondante ne bloque pas la migration.
- Les migrations normalisent les valeurs historiques connues `Mission.statut="TERMINEE "` et `IncidentReview.statut="EN_ANALYSE"`.
- La clôture d’une mission termine les collaborations actives, ferme les invitations sans suite et clôt les candidatures encore en attente sans inventer de décision.
- Les écrans de suivi affichent et filtrent `MISSION_CLOTUREE`; aucune invitation n’est proposée après clôture. Les compteurs, filtres, libellés et prochaines étapes sont alignés sur les statuts disponibles.
- Les opérations métier et les actions d’administration sont protégées selon les rôles. `seed_members_be` ignore les comptes existants sans les modifier ni leur envoyer de courriel; les créations absentes sont atomiques.

Les contrôles de clôture sont une revue statique et des vérifications de configuration et de migrations. La suite de tests automatisés n’a pas été exécutée.
