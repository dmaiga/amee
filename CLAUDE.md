# AMEE — plateforme de l'association (backend)

Plateforme de l'Association Malienne des Évaluations Environnementales : site public, CMS du Bureau, espaces membre, consultant et pourvoyeur (Django, rendu côté serveur, sans API).

## Où lire
- Règles : [rules/CONVENTIONS.md](rules/CONVENTIONS.md)
- Documentation : [README.md](README.md) (installation, build du CSS, déploiement), puis le tableau ci-dessous ; ne pas tout charger par défaut
- Suivi : [TODO.md](TODO.md) (tient le rôle de ROADMAP : seul document à cases à cocher)
- Décisions : [docs/JOURNAL_DECISIONS.md](docs/JOURNAL_DECISIONS.md)
- Incidents : [docs/JOURNAL_INCIDENTS.md](docs/JOURNAL_INCIDENTS.md)

## Correspondance avec l'arborescence du skill
Le projet garde ses noms existants (rien n'a été déplacé à l'adoption).

| Rôle (skill) | Document du projet |
|---|---|
| ROADMAP | [TODO.md](TODO.md) et [docs/audit/suivi-ecarts-restants.md](docs/audit/suivi-ecarts-restants.md) |
| Architecture, règles métier | [docs/conception/](docs/conception/README.md) (un document par sujet), docs/parcours/, [docs/vocabulaire.md](docs/vocabulaire.md) |
| Sécurité et exploitation | [docs/deploy/attentions.md](docs/deploy/attentions.md), [checklist](docs/deploy/checklist.md), [cron](docs/deploy/cron.md), [performance](docs/deploy/performance.md), [docs/deploy.md](docs/deploy.md) |
| Lots livrés (figé, sans autorité) | [docs/archive/lots-livres.md](docs/archive/lots-livres.md), [lots-livres-18-24.md](docs/archive/lots-livres-18-24.md) |
| Charte graphique | [docs/charte-ui/](docs/charte-ui/charte-graphique-site-public.md) |
| Audits et écarts | docs/audit/ |

## Incidents
Quand une erreur survient (outil, commande, environnement, règle non respectée), ajouter une ligne au journal d'incidents au moment où elle survient, pas en fin de session. Au démarrage, lire les règles actives en tête du journal. Le format est dans l'en-tête du journal.

## Documentation
Avant de modifier un document de docs/, lire son en-tête et appliquer son régime : journal (ajout seul), vivant (mis à jour avec le code), opérationnel (éditable), figé daté (jamais réécrit). Les documents existants du projet gardent leur graphie ; leur régime n'est pas encore marqué en en-tête (voir TODO.md, section « Mise en conformité de la documentation »).
