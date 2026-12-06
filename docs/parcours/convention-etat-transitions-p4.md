# Revue des statuts et transitions — P4

**Statut : implémentation partielle de l’étape 6.** Les règles communes et les transitions des parcours candidature, invitation/collaboration, clôture de mission, demande directe, incident et transaction sont en place. Les cycles d’adhésion, roster/éligibilité, compte, publication et newsletter restent à raccorder avant la validation finale.

## Recommandation

Conserver des statuts **propres à chaque modèle**, avec des conventions communes pour leur nommage, leurs transitions, leur historique et leur présentation. Un statut d’adhésion, un statut de paiement et un statut de candidature ne représentent pas la même chose; les forcer dans un enum global créerait des combinaisons artificielles.

Chaque parcours devrait avoir une source de vérité et un graphe de transitions explicite. Le statut ne devrait représenter que la phase du dossier. L’état d’accès, l’échéance, la publication, l’éligibilité ou la présence d’un paiement doivent rester des données distinctes, ou être calculés depuis la source métier désignée.

## Inventaire initial — constats vérifiés

| Modèle / parcours | États actuels | Point de cohérence à examiner |
|---|---|---|
| `Mission` | `BROUILLON`, `ACTIVE`, `TERMINEE`, `ANNULEE` | `ACTIVE` ne garantit pas à elle seule la visibilité publique : `type_publication`, `publie_le` et `date_fin` interviennent aussi. Définir quelles dimensions déterminent le cycle de publication. |
| `MissionApplication` | `EN_ATTENTE`, `RETENU`, `REFUSE`, `MISSION_CLOTUREE` | Le nouveau terminal `MISSION_CLOTUREE` signifie qu’une candidature encore en attente n’a pas reçu de décision avant la clôture. `RETENU` reste consultable comme décision, et l’invitation est liée par FK quand elle est créée depuis cette candidature. Les anciennes invitations ne sont pas liées rétroactivement, car mission + consultant ne prouve pas leur origine. |
| `ContactRequest` — invitation / collaboration de mission | `ENVOYE`, `MISSION_CONFIRME`, `MISSION_TERMINEE`, `SANS_SUITE`, `REFUSE` | `est_collaboration_validee` est maintenant une propriété calculée depuis les deux états de collaboration; l’ancien booléen est retiré. Les transitions sont historisées. |
| `DemandeContact` — accès direct aux coordonnées | `EN_ATTENTE`, `ACCEPTEE`, `REFUSEE`, `RETIREE` | `ACCEPTEE` accorde l’accès; `RETIREE` révoque cet accès. Clarifier les transitions autorisées, la nouvelle demande après refus/retrait et le sens terminal de chaque état. Ce parcours ne crée pas une collaboration de mission. |
| `Membership` | `EN_ATTENTE`, `VALIDE`, `REFUSE` | Une adhésion `VALIDE` peut expirer sans changement de statut. L’accès membre actif est une condition calculée du statut et de la date d’expiration; ne pas ajouter un pseudo-statut `EXPIREE` sans définir ses conséquences et sa source de vérité. |
| `ConsultantProfile` + `eligibilite_decision` | Profil : `BROUILLON`, `SOUMIS`, `VALIDE`, `REFUSE`; éligibilité : `NON_EVALUEE`, `ELIGIBLE_OPTION1`, `ELIGIBLE_OPTION2`, `SOUMIS_CONSEIL`, `NON_ELIGIBLE` | Les deux cycles restent distincts. `eligibilite_validee` est dérivé de la décision. `SOUMIS_CONSEIL` n’est pas une décision finale; le résultat du Conseil est consigné avec auteur/référence, date de séance, motif et opérateur qui l’enregistre. |
| `IncidentReview` | `OUVERT`, `ENQUETE`, `ANALYSE`, `CLOTURE` | Définir les transitions et les champs obligatoires à la clôture (`date_cloture`, décision, rapport) ainsi que le lien avec une éventuelle sanction et une décision du Conseil. |
| `Transaction` | `BROUILLON`, `VALIDEE`, `ANNULEE` | `appliquee_le` protège l’application d’un paiement contre un double effet; les ajustements référencent la transaction. Préciser l’immutabilité d’une transaction validée, les annulations et les corrections comptables sans écraser l’historique. |
| `ClientProfile.statut_onboarding` | `EMAIL_A_CONFIRMER`, `AUTO`, `EN_ATTENTE`, `VALIDE`, `REFUSE`, `SUSPENDU` | L’historique est désormais journalisé par transition; refus reste terminal et suspension ne se confond pas avec `User.is_active`. |
| `User.statut_qualite` | `NORMAL`, `SURVEILLANCE`, `SUSPENDU`, `BANNI` | Les sanctions, levées et décisions du Conseil passent par le graphe commun. La durée de suspension reste portée par `Signalement`. |
| `AbonneNewsletter.statut` | `EN_ATTENTE`, `CONFIRME`, `DESABONNE` | Double confirmation et nouveau consentement sont historisés; un nouvel abonnement après désabonnement revient en attente. |
| Inscription, compte et publication CMS | Plusieurs étapes sont calculées ou portées par booléens/dates (`EMAIL_A_CONFIRMER`, `DOSSIER_A_COMPLETER`, `publie`, `date_publication`) | Séparer phase de workflow et conditions de publication/accès; documenter les transitions sans créer des statuts redondants. |

La lecture de la base locale a relevé les valeurs suivantes dans les champs `statut*` non vides : `User.statut_qualite=NORMAL`, `Membership=VALIDE/EN_ATTENTE`, `ConsultantProfile=VALIDE`, `statut_professionnel=OUVERT`, `Transaction=VALIDEE`, `ClientProfile.statut_onboarding=VALIDE`. Les autres tables sondées ne contenaient aucune ligne. Aucun état hors choix n’a été observé dans cet échantillon. La base locale n’est pas accessible depuis la session courante; cette observation ne décrit pas la production et doit être répétée sur une sauvegarde représentative avant migration.

Les clés de statut restent définies par modèle. `workflow.transition_status` valide le graphe, verrouille la ligne et écrit l’acteur, la date, l’ancien/nouvel état et le motif dans `StatusTransitionHistory`. Le changement de schéma et la normalisation de deux valeurs connues sont fournis par migrations. L’historique générique n’est pas encore raccordé à tous les cycles du tableau ci-dessus.

## Réalisé dans cette étape

- Graphe explicite et historique commun pour mission, candidature, invitation/collaboration, demande directe, incident, transaction, adhésion, profil roster, inscription client, qualité du compte et newsletter.
- Cycle d’éligibilité distinct du statut de validation du profil : Bureau → option 1, non-éligible ou soumission au Conseil; après soumission, seul le Conseil peut donner l’option 2 ou déclarer le dossier non-éligible.
- Les décisions du Conseil conservent l’organe, la date de séance, l’auteur/référence, le motif, l’heure d’enregistrement et l’utilisateur qui a consigné la décision. Les anciennes décisions option 2 sont identifiées comme Conseil, sans inventer leur date ou leur auteur manquants.
- Seuls les comptes autorisés dans l’espace Bureau peuvent enregistrer une décision; le compte `decide_par` identifie l’opérateur. Le Conseil n’a pas de rôle d’accès distinct dans l’application, donc son auteur réel est saisi comme auteur/référence de résolution.
- Une modification des pièces qui déterminent l’éligibilité remet la décision à `NON_EVALUEE`, journalise l’acteur et les champs modifiés, et conserve les décisions précédentes.
- `eligibilite_validee` devient une propriété calculée; la migration réaligne le booléen historique depuis `eligibilite_decision` avant de le supprimer, y compris en cas de divergence.
- Clôture atomique d’une mission : collaborations confirmées terminées, invitations envoyées closes sans suite et candidatures en attente closes sans décision.
- Lien `ContactRequest.application` pour relier les invitations générées depuis une candidature; les anciennes lignes restent nulles faute de preuve d’origine.
- Retrait du booléen persistant `est_collaboration_validee`; le KPI filtre désormais directement les états de collaboration.
- La migration refuse de supprimer ce booléen si une ligne historique le met à vrai hors des états de collaboration; ces cas doivent être examinés manuellement.
- La commande `seed_members_be` ne modifie désormais aucun compte existant; ses créations de comptes absents sont atomiques et n’envoient pas d’email. Les décisions d’éligibilité passent par leur registre dédié.
- Correction ciblée des valeurs historiques `Mission.statut="TERMINEE "` et `IncidentReview.statut="EN_ANALYSE"` par migration.
- Les écrans admin ne permettent plus d’éditer directement les états de ces modèles.

## Contrat actuellement appliqué

| Modèle | Transitions autorisées | Terminal / effet |
|---|---|---|
| `Mission` | `BROUILLON → ACTIVE/ANNULEE`; `ACTIVE → TERMINEE/ANNULEE` | `TERMINEE` et `ANNULEE` ne se réouvrent pas implicitement. |
| `ConsultantProfile.eligibilite_decision` | `NON_EVALUEE → ELIGIBLE_OPTION1/SOUMIS_CONSEIL/NON_ELIGIBLE`; `SOUMIS_CONSEIL → ELIGIBLE_OPTION2/NON_ELIGIBLE`; chaque décision finale → `NON_EVALUEE` seulement après modification des données d’éligibilité | Option 2 est interdite sans soumission au Conseil. Un résultat du Conseil exige auteur/référence, date, motif et opérateur; un changement de pièces est historisé comme réévaluation, il ne supprime pas l’ancienne décision. |
| `MissionApplication` | `EN_ATTENTE → RETENU/REFUSE/MISSION_CLOTUREE` | La clôture sans décision ne remplace pas une décision déjà prise. |
| `ContactRequest` | `ENVOYE → MISSION_CONFIRME/SANS_SUITE/REFUSE`; `MISSION_CONFIRME → MISSION_TERMINEE` | Confirmation accorde l’accès de contact; fin d’un contact ne clôt pas une autre mission. |
| `DemandeContact` | `EN_ATTENTE → ACCEPTEE/REFUSEE/RETIREE`; `ACCEPTEE → RETIREE` | Retrait révoque l’accès; une nouvelle demande est un nouveau dossier. |
| `IncidentReview` | `OUVERT → ENQUETE/ANALYSE/CLOTURE`; `ENQUETE ↔ ANALYSE`; les deux vers `CLOTURE` | Une clôture est terminale; les champs de décision doivent être fournis par le processus de décision. |
| `Transaction` | `BROUILLON → VALIDEE/ANNULEE` | Une transaction validée est immuable; toute correction passe par un ajustement lié. |

## Convention proposée

1. **Clés stables et propres au domaine.** Conserver des codes internes explicites, en majuscules et sans accent; ne jamais faire dépendre la logique métier du libellé traduit. Ne pas réutiliser une même clé si son sens diffère entre modèles.
2. **Un statut = une phase.** Ne pas encoder dans le statut le rôle, l’échéance, la permission d’accès, la disponibilité ou l’état d’une autre entité.
3. **Un graphe par agrégat.** Pour chaque modèle, documenter les transitions permises, les transitions interdites, les états terminaux et les règles de réouverture. Les opérations métier doivent vérifier l’état courant et le rôle habilité côté serveur.
4. **Une transition = une commande métier.** Centraliser les changements dans des méthodes/services nommés (`accepter`, `refuser`, `cloturer`, etc.) plutôt que d’assigner des chaînes dans les vues. Les actions d’écriture passent en POST protégé CSRF et sont atomiques avec leurs effets métier.
5. **Historique pour les décisions importantes.** Définir quelles transitions exigent acteur, date, ancien/nouvel état et motif. Une notification ou un courriel part après validation de la transaction; il ne remplace jamais l’historique métier.
6. **Source de vérité unique ou lien explicite.** Quand deux modèles portent des étapes d’un même parcours, documenter leur relation dans la base plutôt que de la déduire durablement de plusieurs identifiants. Décider notamment du lien candidature ↔ invitation ↔ collaboration.
7. **Fin et annulation sans faux états.** La terminaison d’une mission ne crée pas une terminaison de candidature. Les refus, retraits, expirations et annulations gardent des significations distinctes; une correction comptable ne réécrit pas une transaction validée.
8. **Migrations contrôlées et observables.** Avant un changement de codes, inventorier les valeurs réelles en base, définir une correspondance exhaustive, prévoir une migration de données, contrôler les valeurs restantes et rendre explicite toute valeur non mappable.
9. **Écrans dérivés du même contrat.** Les filtres, compteurs, badges, prochaines étapes, notifications et destinations sont alignés sur le graphe; aucun écran ne doit inventer une valeur d’état ou un rôle attendu.

## Livrables de l’étape 6

- Une matrice par modèle : clé et libellé, sens, état initial, transitions permises/interdites, rôle qui agit, préconditions, effets, destination suivante, terminalité et règle d’historique.
- Un arbitrage d’architecture sur la relation entre `MissionApplication`, `ContactRequest` et collaboration, ainsi que sur les états séparés de `DemandeContact`.
- Une vérification des états redondants ou dérivés (notamment `est_collaboration_validee`, `eligibilite_validee`, expiration d’adhésion et publication CMS) et une règle de source de vérité pour chacun.
- Les migrations préparées incluent une garde contre la perte silencieuse du booléen incohérent. Elles ne remplacent pas l’audit des statuts inconnus sur les données déployées.
- Un plan d’implémentation : commandes de transition, permissions, historique, notifications après commit, filtres et libellés des écrans concernés.
- Des critères de validation couvrant chaque transition valide, refusant les transitions illégales, les répétitions d’action, les transitions sans rôle et les valeurs héritées; la validation doit confirmer qu’aucun état n’est orphelin ou sans prochaine étape définie.

## Décisions retenues et travaux encore ouverts

- Les statuts restent propres à chaque modèle, avec un service commun de transitions; les candidatures retenues restent des dossiers séparés reliés par FK à leur invitation lorsqu’elle est créée.
- Une adhésion valide peut expirer par date sans statut `EXPIREE`; la prochaine décision porte sur la réactivation et le renouvellement, pas sur une nouvelle phase artificielle.
- Une transaction validée reste immuable et toute correction passe par un ajustement/contrepassation lié à l’originale.
- La migration réaligne automatiquement `eligibilite_validee` depuis le code de décision avant de retirer le booléen; une sauvegarde reste recommandée avant le déploiement.
- Auditer les écritures directes restantes hors vues métier et vérifier les permissions aux frontières de chaque action avant validation complète.
- Inventorier la base de production ou une sauvegarde représentative, vérifier les valeurs non mappées et confirmer le plan de migration avant déploiement. Aucune migration de production n’a été exécutée.
