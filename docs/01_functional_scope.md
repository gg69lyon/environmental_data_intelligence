
# Environmental Data Intelligence

## 1. Objectif
Développer une plateforme permettant d'interroger et d'analyser les données environnementales des bétons.
L'application utilisera une couche sémantique pour interpréter les questions métier.

## 2. Utilisateurs
- ingénieurs matériaux
- ingénieurs ACV
- Data Analysts

## 3. Cas d'utilisation
UC01 : Recherche des bétons selon leur résistance.
UC02 : Analyser la distribution des émissions de CO2.
UC03 : Comparer les impacts environnementaux de deux bétons
UC04 : Expliquer les concepts environnementaux avec OpenMetadata.
UC05 : Interroger les données en langage naturel.

## 4. Règles métier
BR01 : Vérifier les unités
BR02 : Vérifier la compatibilité des indicateurs et périmètres ACV.
BR03 : Ne pas inventer de valeur.
BR04 : Conserver la provenance des données.

## 5. Critères de réussite
- Les 5 cas d'utilisation fonctionnent.
- Les résultats SQL sont vérifiables.
- Les comparaisons invalides sont refusées.
- Les réponses indiquent leurs sources. 