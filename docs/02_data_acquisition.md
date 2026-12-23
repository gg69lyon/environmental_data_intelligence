# 02 - Acquisition et provenance des données

## Objectif
Obtenir une source publique, reproductible et traçable pour le MVP Environmental Data Intelligence. Le fichier d’origine est conservé sans transformation avant la phase Bronze.

## Source sélectionnée
- **Jeu de données :** Compiled Dataset of Concrete Mixture Environmental Product Declarations in the U.S.A.
- **Auteur :** Jonathan Broyles
- **Dépôt :** Mendeley Data
- **URL :** https://data.mendeley.com/datasets/r4jgxk2mhn/5
- **Version du dépôt :** 5, publiée le 3 avril 2026
- **Licence annoncée :** CC BY 4.0, attribution de l'auteur et de la source requise
- **Fichier :** `Compiled_Concrete_EPD_Data_Version_4c_Final_Published.csv`
- **Format :** CSV, environ 92,7 Mo selon le dépôt
- **Périmètre :** déclarations environnementales de mélanges de béton aux États-Unis.

## Inventaire vérifié dans le fichier transmis
- **47 413 lignes et 148 colonnes** ; l'en-tête contient 148 noms de colonnes distincts.
- Champs d’intérêt : fabricant, usine, mélange, résistance en psi, unité déclarée, dates EPD, GWP A1-A3 et composantes A1/A2/A3, lien source.
- Unité déclarée observée : `1 m3 of concrete` sur toutes les lignes.

## Procédure d'acquisition retenue
1. Télécharger le CSV de la version 5 depuis Mendeley Data.
2. Conserver le fichier original, sans modifier le contenu, dans `data/raw/`.
3. Enregistrer dans `data/source_metadata.yaml` : source, DOI, version, date de téléchargement réelle, nom et taille du fichier, licence et SHA-256 calculé localement.
4. Exclure `data/raw/` du dépôt Git standard ; documenter la procédure de récupération pour reproduire le projet.
5. Pour les traitements, créer des fichiers dérivés distincts ; ne jamais écraser le CSV original.

## Contrôles d'ingestion
- Fichier lisible avec un parseur CSV ; 148 colonnes présentes ; aucun nom de colonne dupliqué.
- Contrôle de la volumétrie contre la version source sélectionnée ; une différence est à investiguer, pas à corriger automatiquement.
- Vérification SHA-256 à chaque ré-ingestion par rapport à l'empreinte de référence enregistrée.

## Limites et décisions
- La source originale sert de vérité d'ingestion, pas de vérité métier sans validation.
- L'historisation initiale s'appuie sur la version du fichier et la position de ligne ; elle ne prouve pas qu'une nouvelle date EPD correspond à une nouvelle version de produit.
