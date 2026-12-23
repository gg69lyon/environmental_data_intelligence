# 03 - Data profiling et décisions métier

## Objectif et méthode
Profiling technique et métier du CSV original transmis, pour préparer les modèles Bronze, Silver et Gold. Lecture des 47 413 lignes comme chaînes pour diagnostiquer les valeurs brutes, puis conversions numériques/dates exploratoires sans modification de la source. Les règles ci-dessous restent à implémenter et tester.

## Profil général
| Mesure | Résultat |
|---|---:|
| Lignes | 47 413 |
| Colonnes | 148 |
| Colonnes `str` d'après le profil initial | 102 |
| Colonnes `float64` | 17 |
| Colonnes `int64` | 3 |
| Colonnes `bool` | 26 |
| Colonnes avec au moins une valeur NULL dans le profil initial | 54 |
| Colonnes avec taux de NULL >= 90 % | 26 |
| Doublons exacts des lignes brutes | 48 |
| Fabricants distincts (`Company`) | 83 |
| Usines distinctes (`Plant`) | 639 |
| Libellés `Mixture Label` distincts | 16 760 |

**Précaution :** le profil initial ignore des marqueurs de non-renseignement tels que `-` et `No` dans plusieurs colonnes ; `0 % NULL` ne signifie pas `100 % de valeurs exploitables`.

## Profil métier ciblé
### Résistance à la compression
- Colonne : `Concrete Compressive Strength (psi)` ; 47 413 valeurs convertibles en nombre.
- Min 0 psi ; médiane 4 000 psi ; moyenne ≈ 4 225,53 psi ; max 18 000 psi.
- 28 valeurs égales à zéro ; petites valeurs non nulles (par exemple 25, 28, 40, 50 psi) à examiner.
- Conversion Silver proposée : `compressive_strength_mpa = psi * 0.006894757293168` ; conserver les psi sources.
- La colonne `Concrete Curation Time` comporte plusieurs âges, notamment `PSI at 28 days` (44 922 lignes) et `PSI at 56 days` (2 067 lignes). Les comparaisons de résistance doivent tenir compte de cet âge.

### Impact carbone GWP
- Colonne : `A1-A3 Global Warming Potential (kg CO2-eq)` ; 47 413 valeurs numériques, sans valeur négative ni valeur manquante détectée.
- Min 6,5 ; moyenne ≈ 351,28 ; médiane 342 ; max 2 608.
- `Declared Unit` vaut `1 m3 of concrete` sur les 47 413 lignes. Interprétation pratique : kg CO2e par m³ pour le périmètre A1-A3, sous réserve des conventions de la déclaration.
- A2 GWP : une valeur `-` non numérique ; A3 GWP : 34 valeurs `-`.
- Pour 47 378 lignes, A1+A2+A3 est calculable ; médiane de l'écart absolu avec A1-A3 = 0,3 ; 80 lignes avec écart > 1 ; aucun écart > 5 ; maximum 1,4. Un arrondi est une hypothèse, non un diagnostic établi.
- Conserver **A1-A3 déclaré** comme valeur de référence et utiliser les composantes pour un contrôle de cohérence avec seuil documenté.

### Unités, dates et autres formats
- `Declared Unit` : une seule valeur `1 m3 of concrete`.
- Dates source au format américain mois/jour/année ; toutes les dates EPD d'émission et de fin de validité sont convertibles dans l'analyse exploratoire. Émission : du 05/01/2021 au 03/11/2025 ; fin : du 05/01/2026 au 03/11/2030.
- `A1-A3 Abiotic Depletion, fossil (MJ)` : 48 valeurs non convertibles sans normalisation, dont `2,224`, `1,625` ; vérifier l'usage du séparateur de milliers.
- `W/C Specified?` contient `No` sur 44 243 lignes ; `Percent Fly Ash Specified?` sur 43 899 ; `Percent Slag Specified?` sur 45 805. `No` signifie non spécifié, jamais zéro par défaut.

## DÉCISION ID01 : dissocier identité métier du mélange et identité du relevé source
### Hypothèse de clé métier du mélange
`Company + Plant + Mixture Label + Mixture Description` est retenue comme **clé candidate**, sans garantie d'identification physique parfaite ni d'unicité des lignes.

| Clé testée | Occurrences supplémentaires au-delà de la première par groupe |
|---|---:|
| Plant + Mixture Label + Mixture Description | 1 119 |
| Company + Plant + Mixture Label + Mixture Description | 913 |
| Clé précédente + EPD Date of Issue | 839 |
| Clé précédente + Concrete Compressive Strength (psi) | 911 |
| Clé précédente + date EPD + résistance | 839 |

- 206 groupes `Plant + Mixture Label + Mixture Description` sont associés à plusieurs fabricants : `Company` évite une partie des collisions.
- Parmi les groupes répétés de la clé à quatre attributs, 592 présentent plusieurs valeurs de GWP ; 73 présentent plusieurs dates d'émission.
- Exemple réel : `CEMEX`, `56th Street Plant`, `Mix 1028081`, `2500 Reg.` ; même résistance 2 500 psi, mais GWP 285 et 278 et dates respectives 31/08/2023 et 09/06/2023. Ne pas réduire ces lignes à une seule observation.

### Implémentation recommandée
1. **`source_record_id` / `epd_record_id` technique** : combinaison immuable (`source_dataset_version`, `source_row_number`) ; clé unique d'ingestion pour toutes les 47 413 lignes, y compris les 48 doublons exacts. Numéro de ligne relatif au fichier précis, pas identifiant universel interversions.
2. **`mixture_business_key` candidate** : hash déterministe des quatre champs métier, avec normalisation minimale documentée, sérialisation non ambiguë et traitement explicite des valeurs absentes.
3. **`source_row_hash`** : hash de l'enregistrement brut pour repérer les doublons exacts, en plus de l'ID technique.
4. Garder séparées les observations avec identités métier identiques mais valeurs environnementales ou dates différentes ; ne jamais effectuer une déduplication destructive sans preuve supplémentaire.
5. Ne pas présenter les dates différentes comme la preuve de versions successives d'une même EPD : la relation réelle reste à confirmer au niveau des documents sources.

### Conséquences sur le modèle cible
- Bronze : toutes les colonnes, toutes les lignes et l'identifiant d'enregistrement source.
- Silver : colonnes nettoyées, `mixture_business_key`, `source_record_id`, `source_row_hash`, indicateurs de doublon et de qualité.
- Gold : séparer une dimension de mélange **provisoire** des observations environnementales ; n'introduire une vraie dimension/version de déclaration qu'après validation de la granularité.
- OpenMetadata : documenter la définition, le statut de clé candidate et les restrictions sémantiques des deux identifiants.

## Registre des actions Silver à concevoir
| ID | Contrôle ou traitement | Décision |
|---|---|---|
| DQ01 | Typage numérique et valeurs `-` | NULL justifié avec traçabilité du brut, pas zéro |
| DQ02 | Séparateurs de milliers | Conversion sous règle explicite après inspection |
| DQ03 | Unités et résistance | Conserver psi + calculer MPa ; contrôle de plausibilité sans suppression automatique |
| DQ04 | Âge de résistance | Conserver et appliquer comme filtre de comparabilité |
| DQ05 | GWP total et composantes | Préserver la valeur déclarée ; mesurer l'écart |
| DQ06 | Dates EPD | Parser en dates ; statut d'expiration à date d'observation explicite |
| DQ07 | Doublons et identifiants | Appliquer décision ID01, aucune suppression automatique |
| DQ08 | Descripteurs de formulation `No` | Distinguer « non spécifié » de zéro |
| DQ09 | Provenance | Conserver la version du dataset et la ligne source |

## Risques et points restant à vérifier
- Quelle est la véritable granularité documentaire de l'EPD derrière les liens source (82 liens distincts dans le fichier) ?
- Les divergences de GWP au sein d'une même clé candidate traduisent-elles une révision, une variante ou un autre facteur ?
- Les dates et les conventions ACV suffisent-elles à établir la comparabilité ?
- Quels seuils de résistance et de tolérance GWP conviennent à un usage pédagogique sans exclure des valeurs valides ?

## Critère de fin
Le profiling est suffisamment avancé pour concevoir Silver, mais les hypothèses de clés et de comparabilité restent signalées comme **à valider**. Aucune correction destructive n'est autorisée à ce stade.
