# 04 - Architecture technique du MVP

**Projet :** Environmental Data Intelligence  
**Statut :** architecture cible proposée, non encore implémentée  
**Périmètre :** EPD de mélanges de béton ; source publique Broyles/Mendeley Data, version 5  
**Documents de référence :** `01_functional_scope.md`, `02_data_acquisition.md`, `03_data_profiling.md`

## 1. Objectif et principes
Construire un pipeline reproductible, traçable et testable permettant (1) d'explorer les EPD de béton, (2) de retrouver leurs valeurs environnementales avec leurs unités et leurs limites, (3) d'en déclarer les concepts dans OpenMetadata, puis (4) d'interroger les données au moyen d'une interface et d'un assistant IA contrôlé.

Principes :
- **Source intacte** : jamais de modification destructive du CSV brut ; version, empreinte et origine conservées.
- **Granularité explicite** : un enregistrement CSV n'est pas assimilé à une EPD unique ni à un mélange unique.
- **Qualité visible** : anomalie signalée, pas de remplacement ou de suppression silencieuse.
- **Métier avant IA** : unités, indicateurs, âge de résistance et comparabilité sont des règles exécutables, pas seulement des instructions au LLM.
- **Simplicité** : batch local, pas de Kafka, Airflow, Neo4j ou infrastructure cloud pour le MVP.

## 2. Décision de stack et compromis

| Domaine | Choix MVP | Justification / limite |
|---|---|---|
| Source externe | CSV Mendeley Data V5, téléchargement contrôlé | Source publique ponctuelle, pas d'API requise |
| Ingestion Bronze | Python + Parquet | Validation de structure, métadonnées et conservation des lignes |
| Silver | Python/PySpark selon environnement | Normalisation typée et tests ; PySpark n'est pas requis par le volume seul |
| Data warehouse Gold | **PostgreSQL** | Choix privilégié pour cataloguer tables et colonnes directement dans OpenMetadata |
| Transformations Gold | **dbt Core + adaptateur PostgreSQL** | Modèles SQL, tests, documentation, lineage |
| Exploration analytique facultative | DuckDB | Pour analyses locales rapides sur CSV/Parquet ; pas le référentiel catalogue du MVP |
| Catalogue sémantique | OpenMetadata | Glossaire, associations termes/tables/colonnes, métriques documentées, traçabilité |
| Agent applicatif | Python + LLM + requêtes SQL contrôlées | Métadonnées comme contexte, pas de SQL libre non validé |
| Interface | Streamlit | Recherche, comparaison, conversation et sources |
| Exécution | Docker Compose local + scripts | Services isolés et reproductibles ; niveaux de ressources à tester |
| Tests/CI | pytest, dbt tests, GitHub Actions | Qualité et non-régression |

**Arbitrage important :** nous remplaçons *DuckDB comme base Gold principale* proposé lors du cadrage par **PostgreSQL** pour la version intégrant OpenMetadata. Le connecteur PostgreSQL d'OpenMetadata documente l'ingestion des métadonnées, la qualité, le lineage et l'intégration dbt. DuckDB reste possible pour l'exploration, mais son intégration directe à OpenMetadata ne doit pas être présumée. Si les ressources locales sont insuffisantes, option de repli : Gold DuckDB + glossaire OpenMetadata renseigné via API et import de métadonnées personnalisées, avec couverture de lineage à valider.

Documentation : https://docs.open-metadata.org/v2.1.x/connectors/database/postgres ; https://docs.open-metadata.org/v2.1.x/connectors/database/dbt ; https://github.com/duckdb/dbt-duckdb

## 3. Flux de données, de métadonnées et de questions

**Flux Data :** fichier CSV original → contrôles d'ingestion → Bronze Parquet → normalisation/qualification Silver → tables Silver chargées dans PostgreSQL → modèles dbt Gold → vues métier en lecture seule.

**Flux métadonnées :** schémas PostgreSQL + artefacts dbt (`manifest.json`, et idéalement `catalog.json` / `run_results.json`) → OpenMetadata ; glossaire et métriques validés ↔ actifs catalogués.

**Flux IA :** question utilisateur → analyse des concepts et ambiguïtés → récupération ciblée de contexte OpenMetadata → résolution vers une requête autorisée → validation de la comparabilité → exécution SQL en lecture seule → résultat sourcé + filtres + limites. Si ambiguïté non résolue : question de précision ou refus de comparaison.

Aucune extraction depuis OpenMetadata ne doit être supposée automatiquement disponible : prévoir la configuration des connecteurs, l'identité des services et des artefacts dbt. Les définitions de métriques dans OpenMetadata sont **documentaires**, leur exécution relève de PostgreSQL/dbt ou du service applicatif.

## 4. Contrats de données et granularité

### 4.1 Bronze : `bronze_epd_raw`
- Grain : **une ligne du fichier source**. Inclure chaque doublon exact.
- Champs d'identification supplémentaires : `source_dataset_id`, `source_dataset_version`, `source_file_sha256`, `source_row_number`, `source_record_id`, `ingestion_ts`, `source_row_hash`.
- Conserver les 148 champs d'origine comme texte ou structure brute sérialisée ; ne pas supprimer les marqueurs `-` et `No`.
- `source_record_id` déterministe à partir de `(identité/version exacte du fichier, numéro de ligne)`. Le numéro de ligne n'est pas un identifiant stable si le fichier est réordonné.
- `source_row_hash` calculé sur une représentation canonique complète et versionnée pour détecter les doublons stricts.
- Hypothèse d'idempotence : un même fichier/empreinte chargé deux fois ne double pas le Bronze logique ; journaliser chaque tentative dans un registre d'exécutions distinct.

### 4.2 Silver : `silver_concrete_epd_record`
- Grain : **un enregistrement source**, identifiant `source_record_id` unique ; aucune déduplication destructive.
- Colonnes normalisées ciblées : `company`, `plant`, `mixture_label`, `mixture_description`, `compressive_strength_psi`, `compressive_strength_mpa`, `strength_age_days`, `declared_unit`, `gwp_a1_a3_kg_co2e_per_m3`, `gwp_a1`, `gwp_a2`, `gwp_a3`, `epd_issue_date`, `epd_valid_until_date`, `epd_source_link`, `epd_program_operator`.
- Colonnes d'audit : valeurs originales pertinentes, statuts de parsing, statuts/raisons de qualité, `source_record_id`, `source_row_hash`, `mixture_business_key`.
- Marqueur `-` → NULL analytique seulement lorsque la colonne et sa convention le justifient ; `No` → *non déclaré*, jamais le nombre zéro.
- Résistance : psi conservé, MPa calculé ; 0 et valeurs atypiques **signalées**, pas effacées automatiquement ; conserver et normaliser l'âge associé.
- GWP : garder la valeur A1-A3 déclarée comme référence ; A1+A2+A3 est un contrôle d'écart, sans écraser la valeur source. Ne pas comparer des périmètres ACV inégaux.
- Dates : parser explicitement le format M/D/YYYY ; statut de validité évalué à une `as_of_date` contrôlée, sans inférer qu'une date future garantit l'absence d'archivage.

### 4.3 Identifiants : décision ID01 héritée du document 03
- **`mixture_business_key` candidate** = hash déterministe des attributs `Company + Plant + Mixture Label + Mixture Description` ; **ce n'est pas une clé unique de ligne** ni une preuve d'identité matérielle.
- **`source_record_id`** = identifiant unique de la ligne du fichier livré dans sa version ; conserver 47 413 observations.
- **`source_row_hash`** = détection de contenus identiques.
- Tests observés : la clé à quatre champs compte **913 occurrences supplémentaires** ; parmi ses groupes répétés, **592** ont des GWP distincts et **73** des dates EPD distinctes ; le dataset compte **48 doublons exacts**.
- Exemple à conserver comme deux observations : CEMEX / 56th Street Plant / Mix 1028081 / 2500 Reg. : GWP 285 (31/08/2023) vs 278 (09/06/2023).
- Aucune dimension `dim_epd_version` définitive tant que l'identité d'une déclaration et ses versions ne sont pas démontrées.

### 4.4 Gold : première proposition de modèles
| Modèle | Grain | Clé / notes |
|---|---|---|
| `dim_mixture_candidate` | une combinaison des quatre champs métier | `mixture_business_key`, **statut provisoire** |
| `dim_manufacturer` | une valeur normalisée de `Company` | clé technique + nom source, collisions à évaluer |
| `dim_plant_candidate` | fabricant + désignation de site | clé technique, pas identité industrielle certifiée |
| `dim_indicator` | indicateur + version de définition | code, description, unité, phases, source normative |
| `fact_epd_impact` | un relevé Silver × indicateur/périmètre retenu | fait de base ; `source_record_id`, GWP, unité, périmètre, statut qualité |
| `mart_concrete_comparison` | un relevé éligible à une analyse définie | fenêtre de comparabilité explicite (âge, unité, méthode si connue) |

**Mise en œuvre progressive** : commencer avec une vue dénormalisée `mart_concrete_epd` (un relevé par ligne) pour valider UC01 à UC05 ; normaliser en dimensions et faits seulement si la granularité de la source est maîtrisée. Éviter de produire un produit « meilleur » global, sans critères d'usage ni cycle de vie.

## 5. Règles qualité et contrôles

| Contrôle | Niveau | Comportement |
|---|---|---|
| Schéma brut : 148 colonnes, colonnes requises | Ingestion | Échec explicite en cas de rupture inattendue |
| `(source_dataset_version, source_row_number)` unique | Bronze | Contrôle bloquant |
| Traçabilité `source_record_id` non nul/unique | Silver | Contrôle bloquant |
| Parsing psi, GWP, dates, valeurs `-` | Silver | Relevé conservé + anomalie tracée |
| Résistance nulle/suspecte et âge de résistance | Silver/Gold | Exclure des classements stricts selon politique explicite, pas de suppression dans Silver |
| Déclaration unité = 1 m³ sur la version reçue | Silver | Évolution d'unité = revue de conversion, sans conversion implicite |
| GWP total et composantes cohérents | Silver | Calcul de l'écart, seuil à justifier ; ne pas corriger automatiquement |
| Aucune comparaison inter-méthodes sans validation | Gold/API | Blocage ou avertissement fort selon cas |
| SQL utilisateur | API | Lecture seule, requêtes autorisées, limites de lignes et durée |
| Origine des valeurs | Gold/API | Référence source + version + ID de relevé |

Point de départ : 47 413 lignes ; 28 résistances égales à zéro ; A2 GWP contient un `-`, A3 GWP 34 ; 47 378 vérifications de somme des composantes possibles, 80 écarts absolus > 1 et aucun > 5. Ces constats orientent les tests, **pas** les seuils définitifs.

## 6. Couche sémantique OpenMetadata
Créer le domaine `Materials_ACV` et un glossaire `Environmental_Product_Declarations` : `EPD`, `Concrete_Mixture`, `Compressive_Strength`, `Strength_Test_Age`, `Declared_Unit`, `GWP`, `Life_Cycle_Module`, `A1_A3`, `Source_Validity`, `Comparable_Observation`.

Chaque terme : définition, synonymes FR/EN, unité si applicable, source/référence, responsable de validation, champs associés. Documenter les métriques, par exemple `GWP_A1_A3_Declared`, et leur périmètre. Associer les termes aux colonnes Gold et tests de qualité. Les **règles exécutables** (comparabilité, conversion, propagation des valeurs absentes) vivent en SQL/Python et sont référencées depuis le catalogue.

L'agent IA n'a accès qu'à une **sélection utile** des métadonnées : termes, mappings tables/colonnes, descriptions, règles, bases de comparaison et provenance. La sémantique n'est pas une autorisation d'interroger des tables brutes.

## 7. Assistant IA : sécurité et méthode d'évaluation
- MVP : questions UC01–UC05, d'abord avec un petit catalogue de requêtes/paramètres ou un SQL généré puis **vérifié** (AST SQL, tables/colonnes allowlist, `SELECT` seul, `LIMIT`, timeout, compte PostgreSQL lecture seule).
- Validation métier côté serveur **avant** classement : indicateur, unité, A1-A3, âge de résistance, règle d'éligibilité, validité si demandée.
- Réponse : filtres appliqués, valeurs/unités, nombre de relevés, provenance et cas exclus. Pour une question ambiguë, ne pas inventer l'unité ou le périmètre.
- Évaluation : questions de référence et SQL attendu ; comparer même LLM et mêmes données **sans** vs **avec** contexte OpenMetadata. Mesures : exactitude des résultats, choix de colonnes, conformité des règles, refus appropriés, traçabilité.
- Pas de RAG PDF ou recherche vectorielle dans le socle MVP : extension distincte si une question nécessite des passages documentaires.

## 8. Répertoires proposés
```text
environmental-data-intelligence/
  data/
    raw/                         # CSV original non versionné dans Git
    bronze/                      # parquet immuable / manifestes
    silver/                      # sorties intermédiaires si nécessaires
    source_metadata.yaml
  docs/
    01_functional_scope.md
    02_data_acquisition.md
    03_data_profiling.md
    04_technical_architecture.md
  src/
    ingestion/
    cleaning/
    quality/
    semantic_context/
    agent/
  dbt/
    models/staging/
    models/marts/
    tests/
  app/
    streamlit_app.py
  infrastructure/
    docker-compose.yml
  tests/
  reports/
  .github/workflows/
  README.md
```

## 9. Ordre d'implémentation et jalons
1. **J1 - Bronze** : lecteur robuste, manifestes d'ingestion, Parquet, contrôles de volumétrie et idempotence.
2. **J2 - Silver** : contrat typé, conversions minimales, statuts de qualité, audit et clés distinctes.
3. **J3 - Gold et dbt** : PostgreSQL, vues exploitables, tests d'unicité et de comparabilité.
4. **J4 - OpenMetadata** : services PostgreSQL/dbt, ingestion métadonnées, glossaire, termes et métriques documentées.
5. **J5 - Agent/API/Streamlit** : cas d'usage pilotés, validation SQL/métier, citations des données.
6. **J6 - Validation/industrialisation** : dataset de questions de référence, tests, CI, Docker Compose et documentation reproductible.

Critères de passage : sans validation J1/J2, pas de modélisation Gold définitive ; sans contrôles exécutés, pas de classement chiffré servi par l'agent.

## 10. Arbitrages encore ouverts et risques
1. **Connectivité OpenMetadata** : valider les versions Docker/Java/Python et les ressources du poste ; le connecteur PostgreSQL et l'ingestion des artefacts dbt doivent être testés sur l'environnement retenu.
2. **Grain EPD/document** : liens de source en partie partagés ; ne pas prétendre avoir reconstitué les EPD individuelles.
3. **Qualité de résistance** : seuils de plausibilité et âge de mesure à valider avant filtrage de classement.
4. **Comparabilité d'impact** : unité commune ≠ méthode et usage nécessairement comparables ; ne pas transformer l'outil en certification ACV.
5. **Gestion des versions source** : numéro de ligne et hash ne suffisent pas pour apparier les produits entre deux exports ; prévoir une revue humaine de correspondances.
6. **Coût/complexité** : OpenMetadata est une dépendance importante. Il vient après Gold fonctionnel, avec mode dégradé sans IA possible.

## 11. Architecture Decision Records (ADR)
- **ADR-001 (retenu pour MVP)** : acquisition batch du CSV public, pas de scraping INIES ni API payante.
- **ADR-002 (retenu)** : Bronze immuable et conservation des 47 413 lignes initiales.
- **ADR-003 (retenu, hypothèse métier)** : clé candidate de mélange à quatre champs, `source_record_id` d'ingestion distinct, aucun écrasement des observations divergentes.
- **ADR-004 (choisi pour intégration OM, à éprouver en local)** : PostgreSQL en Gold ; DuckDB réservé au profiling/exploration rapide.
- **ADR-005 (retenu)** : OpenMetadata documente la sémantique ; dbt/PostgreSQL/Python exécutent les calculs et contraintes.
- **ADR-006 (retenu)** : agent IA en lecture seule, règles de comparabilité côté serveur.

## 12. Références
- Broyles, Jonathan (2026), *Compiled Dataset of Concrete Mixture Environmental Product Declarations in the U.S.A.*, V5, DOI : https://doi.org/10.17632/r4jgxk2mhn.5
- OpenMetadata, connecteur PostgreSQL : https://docs.open-metadata.org/v2.1.x/connectors/database/postgres
- OpenMetadata, intégration dbt : https://docs.open-metadata.org/v2.1.x/connectors/database/dbt
- OpenMetadata, lineage dbt : https://docs.open-metadata.org/v2.1.x/connectors/database/dbt/ingest-dbt-lineage
- dbt/DuckDB, documentation technique : https://github.com/duckdb/dbt-duckdb
- OpenMetadata, métriques documentaires : https://docs.open-metadata.org/v2.1.x/how-to-guides/data-governance/metrics

## 13. Critères d'acceptation du document
Architecture validée pour démarrer Bronze si : grain de chaque couche documenté, chemins d'ingestion définis, distinction des identifiants préservée, règles qualité localisées, responsabilités OpenMetadata/dbt/agent séparées, et alternatives d'intégration évaluées en fonction des contraintes réelles.
