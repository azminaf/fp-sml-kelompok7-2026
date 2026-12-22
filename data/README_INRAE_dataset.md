Ce fichier README a été généré le [2025-05-04] par [Carina Furusho-Percot].
Dernière mise-à-jour le : [2026-08-04].

# INFORMATIONS GÉNÉRALES

## Titre du jeu de données :

Daily and hourly climatic data from 54 stations of the INRAE Agroclim network

## DOI :

<https://doi.org/10.57745/BQ0BWB>

Le data paper avec les informations a été publié dans Data-in-Brief :

> Furusho-Percot C., Maury O., Minet V., De Decker T., Roux D., Beauvois C., Le Roux R., Décome J., Launay M., and García de Cortázar-Atauri I. French agroclimatic research network dataset. In: Data in Brief, Volume 61, August 2025. DOI: [10.1016/j.dib.2025.111809](https://doi.org/10.1016/j.dib.2025.111809)

## Adresse de contact :

agroclim-contact@inrae.fr

# INFORMATIONS MÉTHODOLOGIQUES (FR/EN)

## Description des sources et méthodes utilisées pour collecter et générer les données :

FR
Les données climatiques horaires et journalières sont collectées à partir de 54 stations en France, y compris en Corse, en Guadeloupe et en Guyane (<https://agroclim.inrae.fr/carto/>). Chaque station est composée de 12 capteurs et mesure la température de l'air sous abri, l'humidité de l'air sous abri, la vitesse et la direction du vent, les précipitations, le rayonnement solaire global, le rayonnement photosynthétiquement actif, la durée d'humectation des feuilles, la température de l'air à 10 et 50 cm, et la température du sol à 10 et 50 cm de profondeur. Les données sont filtrées pour éliminer les principales valeurs aberrantes, avec des seuils dépendant de la saison.

EN
Measured daily and hourly climatic data from 54 currently active stations of the INRAE Agroclim network in France, Guyana and Guadeloupe. Each station is composed by 12 sensors and measures air temperature under shelter, air humidity under shelter, wind speed and direction, precipitation, global solar radiation, photosynthetically active radiation, leaf wetness duration, air temperature at 10 and 50 cm, and soil temperature at 10 and 50 cm depths. The daily data is filtered to remove main outliers, with season-dependent thresholds. Hourly data is raw and not yet filtered or validated.

## Méthodes de traitement des données :

Les méthodes de filtrage ont été appliquées aux données journalières des variables principales et suivent les méthodes décrites dans l'article : « RESISTANT, ROBUST AND NON-PARAMETRIC TECHNIQUES FOR THE ANALYSIS OF CLIMATE DATA: THEORY AND EXAMPLES, INCLUDING APPLICATIONS TO HISTORICAL RADIOSONDE STATION DATA » (https://www.gfdl.noaa.gov/bibliography/related_files/jrl9602.pdf)

Les codes en Python pour appliquer les filtres utilisés sont disponibles : <https://forge.inrae.fr/agroclim/reseauagrometeo/climatikqc>.

# APERÇUS DES DONNÉES ET FICHIERS

## Convention de nommage des fichiers :

Les données sont séparées par station et par pas de temps.

Les fichiers sont nommées par le code de la station INRAE (<https://agroclim.inrae.fr/carto/>), le pas de temps et la période couverte selon ce motif : `Station_Agroclim_INRAE_{numéro de station}_{pas de temps}_{première année}_{dernière année}.csv`.

La liste des stations est disponible dans `stations_inrae_en_service.csv`.

# INFORMATIONS SPÉCIFIQUES AUX DONNÉES :

## Liste des variables/entêtes de colonne :

Voir le fichier `variables_brutes_et_elaborees.csv` issu de <https://agroclim.inrae.fr/carto/downloadData?name=variables>.

## Code des valeurs manquantes :

Vide
