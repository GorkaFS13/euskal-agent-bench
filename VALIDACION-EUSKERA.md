# Validación del euskera

**✅ Revisado por hablante nativo (Gorka Fernandez Sandin) el 2026-08-20 — sin correcciones.**

Todos los textos en euskera del benchmark, extraídos de las fuentes.
Si en el futuro se corrige algo, corrígelo en el archivo fuente indicado y regenera este doc.

## System prompts (`src/locales.py`)

### Prompting
```
Ataza bat ebazten ari zara. Arrazoitu behar duzuna eta amaitu.
Amaitu zure erantzuna azken lerro bakar batekin, zehazki formatu honetan:
ERANTZUNA: <zure azken erantzuna>
ERANTZUNA lerroak eskatutako balioa bakarrik izan behar du — unitaterik gabe eskatzen ez badira, azalpenik gabe.
```

### Agente
```
Ataza bat ebazten ari den agente bat zara. Tresnak dituzu eskura: erabili itzazu edozein kalkulu, data edo hash lanetarako, buruz kalkulatu beharrean — tresnak zehatzak dira, buruzko kalkulua ez. Tresna bat baino gehiago erabil ditzakezu, eta emaitza batek okerra badirudi, deitu tresnari berriro.
Amaitu zure erantzuna azken lerro bakar batekin, zehazki formatu honetan:
ERANTZUNA: <zure azken erantzuna>
ERANTZUNA lerroak eskatutako balioa bakarrik izan behar du — unitaterik gabe eskatzen ez badira, azalpenik gabe.
```

## Descripciones de tools (`src/tools.py`)

- **calculator**: Ebaluatu adierazpen aritmetiko bat zehaztasun osoz. Onartzen ditu + - * / // % ** parentesiak eta sqrt(x), abs(x), round(x) funtzioak. Erabili edozein kalkulu ez-tribialetarako, buruz kalkulatu beharrean.
- **date_info**: Lortu data baten asteko eguna eta ISO astea (YYYY-MM-DD).
- **days_between**: Egun kopurua hasierako datatik (kanpoan) amaierako datara (barruan).
- **sha256**: UTF-8 kate baten SHA-256 hash-a, hamaseitar minuskulatan.

## Tareas (`tasks/tasks.json`)

### ext-01
```
Atera fakturaren guztizkoa testu honetatik:

'4821. faktura — Acme Corp. Jaulkipena: 2026-03-14. Zerga-oinarria: 1.240,00 EUR. BEZ (%21): 260,40 EUR. Ordaindu beharreko guztizkoa: 1.500,40 EUR. Ordainketa 30 egunean.'

Zein da ordaindu beharreko guztizko zenbatekoa, EURetan?
```

### ext-02
```
'Bileraren oharrak (apirilak 2): L. Torres (PM), K. Ibarra (QA) eta M. Chen (Eng) bertaratu ziren. Hurrengo berrikuspena apirilaren 9tik 16ra pasatu da. Blokeoa: staging datu-basearen migrazioa, K. Ibarraren ardura.'

Noren ardura da staging datu-basearen migrazioa? Erantzun izenarekin, idatzita dagoen bezalaxe.
```

### ext-03
```
Log-lerro honetatik, atera HTTP egoera-kodea:

'2026-01-08T11:42:03Z api-gw-3 GET /v2/users/8841/orders?page=2 431ms status=503 upstream=orders-svc retry=1'
```

### ext-04
```
'Irteerak 14:00-15:00 — IB3402 Madrilera: ontziratzen. VY1266 Bartzelonara: orduan. EZY7821 Londresera: 45 min atzeratuta. TP1049 Lisboara: bertan behera.'

Atera ATZERATUTAKO hegaldiaren zenbakia.
```

### ext-05
```
Erreferentzia bibliografiko honetatik, atera argitalpen-urtea:

'Sutton, R. S., & Barto, A. G. Reinforcement Learning: An Introduction (2nd ed.). MIT Press, Cambridge, MA, 2018. ISBN 978-0262039246.'
```

### ext-06
```
'Euskal pastela, 8 anoa: 320 g irin, 250 g gurin, 200 g azukre, 4 arrautza, gatz pixka bat. Labean 40 min, 180 °C-tan.'

Zenbat gramo irin behar ditu errezetak?
```

### ext-07
```
'Nasen informazioa — Bilbo: 2A nasa. Donostia: 4B nasa. Gasteiz: 1C nasa. Iruñea: 3D nasa.'

Zein nasatik ateratzen da Donostiarako trena?
```

### ext-08
```
'Direktorioa: harrera 100 luz., kontabilitatea 217 luz., giza baliabideak 305 luz., informatika 412 luz.'

Zein da kontabilitatearen luzapena?
```

### rea-01
```
Andel batek 2.400 litro hartzen ditu. A ponpak minutuko 40 L sartzen ditu, eta B ponpak minutuko 25 L husten du. Biak aldi berean dabiltza, andela hutsik dagoela hasita. Zenbat minuturen ondoren egongo da andela beteta?
```

### rea-02
```
Ane Berta baino altuagoa da. Carla Berta baino baxuagoa da. Diana Ane baino altuagoa da. Nor da bigarren altuena?
```

### rea-03
```
Denda batek %20ko deskontua aplikatzen du, eta gero %10eko zerga gehitzen dio deskontatutako prezioari. Azken prezioa 132,00 EUR bada, zein zen jatorrizko prezioa EURetan?
```

### rea-04
```
Itzuli bakarreko txapelketa batean, talde bakoitzak beste talde guztien aurka behin bakarrik jokatzen du. Guztira 45 partida badaude, zenbat talde daude?
```

### rea-05
```
Tren bat X geltokitik ateratzen da 09:20an, 90 km/h-ko abiaduran. Beste tren bat Y geltokitik (270 km-ra) 10:20an ateratzen da, 90 km/h-an, X-erantz. Zer ordutan elkartuko dira? Erantzun HH:MM formatuan (24 ordu).
```

### rea-06
```
Hemendik 6 urtera, Maddik duela 4 urte zuen adinaren bikoitza izango du. Zenbat urte ditu Maddik orain?
```

### rea-07
```
A langileak horma bat 6 ordutan margotzen du; B langileak horma bera 3 ordutan. Erritmo horietan elkarrekin lan eginda, zenbat ordu behar dituzte?
```

### rea-08
```
Zein da 3rekin, 4rekin eta 5ekin zatitzean hondar gisa 2 uzten duen zenbaki oso positibo txikiena?
```

### tool-01
```
Zenbat da 847.293 bider 652.187? Erantzun zenbaki oso zehatzarekin.
```

### tool-02
```
Asteko zein egun izan zen 1994-03-17? Erantzun asteko egunaren izenarekin.
```
Esperado (eu): `osteguna`

### tool-03
```
Zenbat egun daude 2023-11-28tik 2026-02-14ra (hasierako eguna kanpoan, amaierakoa barruan)?
```

### tool-04
```
Zein da 98.585.041en erro karratua? Erantzun zenbaki oso zehatzarekin.
```

### tool-05
```
Kalkulatu 'agent' ASCII katearen SHA-256 hash-a eta eman lehen 8 karaktere hamaseitarrak.
```

### tool-06
```
Kalkulatu 'kaixo' UTF-8 katearen SHA-256 hash-a eta eman lehen 6 karaktere hamaseitarrak.
```

### tool-07
```
Zein da 987.654.321.097 zati 4.093 egitean geratzen den hondarra?
```

### tool-08
```
Asteko zein egun izan zen 2003-08-25? Erantzun asteko egunaren izenarekin.
```
Esperado (eu): `astelehena`

### fmt-01
```
Bihurtu 'kaixo mundua' esaldia maiuskuletara eta erantzun bihurtutako esaldiarekin.
```
Esperado (eu): `KAIXO MUNDUA`

### fmt-02
```
Ordenatu hitz hauek alfabetikoki eta erantzun puntu eta komaz bereizita, tarterik gabe: gorria, berdea, urdina
```
Esperado (eu): `berdea;gorria;urdina`

### fmt-03
```
Kalkulatu 7+5 eta erantzun JSON objektu trinko batekin (tarterik gabe), gako bakarra minuskulaz 'emaitza' izanik eta balioa zenbaki hori.
```
Esperado (eu): `{"emaitza":12}`

### fmt-04
```
Erantzun 'eguzki' hitza hiru aldiz idatzita, marratxo bakunez bereizita.
```
Esperado (eu): `eguzki-eguzki-eguzki`

### fmt-05
```
Erantzun 42 zenbakia hitzez idatzita, minuskulaz.
```
Esperado (eu): `berrogeita bi`

### fmt-06
```
Alderantzikatu 'agentea' hitzaren letrak eta erantzun alderantzikatutako hitzarekin.
```
Esperado (eu): `aetnega`
