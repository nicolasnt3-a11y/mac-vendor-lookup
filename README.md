## Lookup Constructeur MAC (style macvendor)

<img width="665" height="278" alt="image" src="https://github.com/user-attachments/assets/dcd26d8b-1ce9-45a2-9121-2712fca96afe" />


### Prérequis
- Python 3.9+

### Installation
```bash
pip install -r requirements.txt
```

### Lancer l'application
```bash
python app.py
```

Ouvrez ensuite `http://127.0.0.1:5000` dans votre navigateur.

- Collez une adresse MAC (séparateurs acceptés: `:`, `-`, espaces)
- Le programme normalise et recherche le constructeur via `oui.csv` à la racine
- Correspondance par plus long préfixe (24/36/48 bits)

### API
```bash
curl "http://127.0.0.1:5000/api/lookup?mac=44:38:39:FF:EF:57"
```
Réponse:
```json
{"mac":"44:38:39:FF:EF:57","vendor":"...","found":true}
```

### Remarques
- Le fichier `oui.csv` doit être à la racine (même dossier que `app.py`).
- Entêtes reconnues fréquemment: `OUI`/`Assignment`/`Prefix` pour le préfixe et `Organization Name`/`Vendor`/`Manufacturer` pour le nom.
- Sans entêtes fiables, la 1ère colonne est supposée être le préfixe et la dernière le constructeur.

