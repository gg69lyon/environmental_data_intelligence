# environmental_data_intelligence

## Objectif:
Permettre à un utilisateur de poser des questions en langage naturel sur les impacts environnementaux des matériaux de construction.

Par exemple :

« Quels sont les bétons de résistance supérieure à 40 MPa présentant les émissions de CO₂ les plus faibles ? »

L'application devra :

Comprendre la question métier.
Exploiter les définitions sémantiques.
Identifier les données pertinentes.
Vérifier les règles de comparabilité environnementale.
Exécuter les requêtes appropriées.
Restituer des résultats fiables et traçables.



1. Les données publiques à utiliser

Source 1 : Concrete EPD Dataset (MIT)

C'est celle que je recommande pour commencer.

Accéder au dataset sur Mendeley Data

Ce jeu de données contient :

47 413 déclarations EPD de mélanges de béton américains.
Des informations sur les classes de résistance.
Les indicateurs environnementaux, notamment GWP.
Les unités déclarées.
Les fabricants et les sites de production.
D'autres informations techniques relatives aux mélanges.

Il est disponible en CSV et Excel, sous licence CC BY 4.0


2. Ce que l'utilisateur pourra faire

Je limiterais volontairement le MVP à quatre fonctionnalités.

Fonctionnalité	Exemple
Recherche sémantique	Trouver les bétons d'une classe de résistance donnée
Analyse environnementale	Afficher la distribution du GWP
Comparaison	Comparer deux mélanges selon des critères compatibles
Assistant IA	Interroger les données en langage naturel

Exemple de conversation

Utilisateur :

Quels sont les bétons avec une résistance de 40 MPa présentant les émissions de CO₂ les plus faibles ?

Assistant :

Identifie la résistance recherchée.
Détermine les champs métier correspondants.
Vérifie les unités et les règles de comparabilité.
Génère une requête SQL.
Restitue les mélanges compatibles et leurs indicateurs.

3. Architecture technique du MVP

Je te recommande une architecture suffisamment complète pour démontrer tes compétences, mais sans complexité inutile.

Composant	Technologie	Rôle
Ingestion	Python	Récupération du CSV
Bronze	Parquet	Stockage brut
Silver	PySpark	Normalisation
Gold	dbt + DuckDB	Modèles analytiques
Semantic Layer	YAML + SQL	Concepts et règles métier
IA	LLM avec outils SQL	Interrogation naturelle
Interface	Streamlit	Application utilisateur
Tests	pytest + dbt tests	Qualité des données