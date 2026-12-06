# Europos išorės vandenys

Žemėlapio testas geografijos egzaminui: 11 Europos jūrų, 9 įlankos ir sąsiauriai, 19 salų ir pusiasalių. Atidaryk `index.html` arba https://radionimations.github.io/geografijos-egzaminas/

- **Mokymasis**: visos vietos su pavadinimais.
- **Testas**: jūros, įlankos ir sąsiauriai, salos ir pusiasaliai arba viskas kartu. Kai vietos rodomos, renkiesi teisingą iš pažymėtų; tuščiame žemėlapyje žymi iš atminties (jūrai ar sąsiauriui užtenka pataikyti per 60 km, salai ar pusiasaliui per 40 km).
- Nuorodos tiesiai į režimą: `#mokytis`, `#juros`, `#ilankos`, `#salos`, `#viskas`.

Objektai yra tie, kurie egzamino sąraše.

- Jūros: Barenco, Baltoji, Baltijos, Norvegų, Šiaurės, Viduržemio, Tirėnų, Adrijos, Jonijos, Egėjo, Juodoji.
- Įlankos, sąsiauriai: Botnijos įl., Suomių įl., Kategato sąs., Skagerako sąs., La Manšo sąs., Biskajos įl., Gibraltaro sąs., Dardanelų sąs., Bosforo sąs.
- Salos, pusiasaliai: Kolos, Skandinavijos, Islandija, Farerai, Šetlandas, Jutlandijos, Britanija, Airija, Bretanės, Pirėnų, Korsika, Sardinija, Apeninų, Sicilija, Malta, Balkanų, Pelonopeso, Kreta, Krymo.

## Iš ko tai padaryta

- `map/europe.jpg` yra Natural Earth `HYP_LR_SR_W_DR` rastras (viešoji nuosavybė), perprojektuotas į Lamberto azimutinę lygiaplotę projekciją su centru 52° š. pl., 22° r. ilg. `map/europe.js` saugo skaičius, kuriais puslapis platumą ir ilgumą paverčia paveikslėlio taškais.
- `data.js` yra jūrų, įlankų ir sąsiaurių plotai iš Natural Earth 10m `geography_marine_polys`, o salos ir pusiasaliai yra tikra kranto linija iš `land` ir `minor_islands`, apkirpta pagal `geography_regions_polys`. Apeninų pusiasalio Natural Earth neturi, tai jis yra Italija į pietus nuo linijos Genuja–Riminis. Gibraltaro sąsiauris nubraižytas ranka, nes duomenyse yra tik jo skiautės.

Perdaryti:

```
pip install pyshp numpy pillow shapely
python tools/make_features.py <katalogas su išpakuotais Natural Earth shapefile> data.js
python tools/make_map.py HYP_LR_SR_W_DR.tif map/europe.jpg map/europe.js
```

Ankstesnės versijos liko git istorijoje: Europos vidaus vandenys (upės ir ežerai) commit `2322b98`, pasaulio upės, ežerai ir kalnai commit `dfb554d`.
