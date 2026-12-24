# Raven AI Company · Docusaurus

Helyi vizuális dokumentációs felület. A meglévő Markdown/JSON állományokat nem módosítja és nem helyettesíti: build előtt automatikusan készít belőlük egy eldobható, kereshető nézetet. Az eredeti architektúraábra, színek, ikonok és nyilak a megjelenítés részei. A 21 modul és 45 kapcsolat a tervezési térkép bővített nézete; nem futó Raven-implementáció.

## Indítás (Windows / Linux)

Node.js 20+ és Python 3 szükséges. A `Documentation` mappában:

```sh
npm ci
npm run build
npm run serve
```

Nyisd meg a http://127.0.0.1:3000 címet. A csomagok első telepítése internetet igényel; a buildelt dokumentáció helyben, internet nélkül fut. Nincs felhős publikálás, LLM-hívás vagy külső keresőszolgáltatás.

A `build` tartalma önálló statikus kiadás. Node/npm nélkül is kiszolgálható a `build` mappában: `python -m http.server 3000 --bind 127.0.0.1`.

## Forrás és nyelv

- A projekt eredeti Markdown-, JSON-, SVG- és korábbi PDF-forrásai a helyi checkoutból kerülnek a generált nézetbe. A forráskönyvtár és a kereső helyben működik.
- A `src/data/architecture-map.json` a vizuális térkép összefoglaló adata; nem új kanonikus memóriatároló. A stabil csomópontazonosítók a forrásdokumentumokra mutatnak.
- A magyar kiadás készült el; Docusaurus i18n konfigurációja előkészíthető teljes angol fordításhoz. A nyelvi váltó csak ellenőrzött fordítás után kapcsolandó be (nem automatikus fordítás).
- A helyi build és a generált fájlok nincsenek commitolva. A repó forrásait használja minden újrageneráláskor.

[Docusaurus dokumentáció](https://docusaurus.io/docs)
