# Hamburg: propozycja artykułu o przeniesieniu modelu i strategiach AI

Plan drugiego artykułu: model ruchu statków z Antwerpii przeniesiony na Łabę i port w Hamburgu oraz dwie nowe strategie
zarządzania ruchem oparte na sieciach neuronowych. Stan na 14 grudnia 2026.

> **Pilne.** Serwis [aisstream.io](https://aisstream.io/documentation), z którego pochodzą nasze dane AIS, **kończy
> działanie 31 grudnia 2026**, a nowych kluczy już nie wydaje. Danych wstecz nie udostępnia. Kolektor dla Hamburga trzeba
> uruchomić od razu albo znaleźć inne źródło ([punkt 4](#4-dane-dla-hamburga)).

## Spis treści

- [1. Pomysł w skrócie](#1-pomysł-w-skrócie)
- [2. Co różni Hamburg od Antwerpii](#2-co-różni-hamburg-od-antwerpii)
- [3. Co zmienić w obecnym modelu przed przeniesieniem](#3-co-zmienić-w-obecnym-modelu-przed-przeniesieniem)
- [4. Dane dla Hamburga](#4-dane-dla-hamburga)
- [5. Strategia S5: uczenie ze wzmocnieniem](#5-strategia-s5-uczenie-ze-wzmocnieniem)
- [6. Strategia S6: sieć przewidująca skutki decyzji](#6-strategia-s6-sieć-przewidująca-skutki-decyzji)
- [7. Eksperymenty](#7-eksperymenty)
- [8. Plan artykułu](#8-plan-artykułu)
- [9. Zastosowania](#9-zastosowania)
- [10. Zalety i wady projektu](#10-zalety-i-wady-projektu)
- [11. Literatura](#11-literatura)
- [12. Harmonogram i punkty decyzji](#12-harmonogram-i-punkty-decyzji)

## 1. Pomysł w skrócie

**Roboczy tytuł:** *Learning to Manage Port Traffic: Transferring a Simulation Model and Neural Guidance Policies from
Antwerp to Hamburg*

**Pytanie główne:** czy strategia zarządzania ruchem, której sieć neuronowa nauczyła się w jednym porcie, działa w innym?

**Teza:** jeśli sieć widzi statki i wspólne zasoby (pilotów, nabrzeża, miejsca mijania) jako graf, a nie jako konkretny
port, to strategię z Antwerpii da się użyć w Hamburgu bez uczenia od zera albo po krótkim douczeniu.

**Dwie nowe strategie:**

| | S5: uczenie ze wzmocnieniem (RL) | S6: sieć przewidująca skutki |
|---|---|---|
| Czego uczy się sieć | Samej decyzji | Skutków każdej możliwej decyzji |
| Jak się uczy | Próbuje w symulacji i dostaje nagrodę | Na przykładach z symulacji, z nadzorem |
| Kto wybiera decyzję | Sieć | Algorytm z S4, który korzysta z przewidywań sieci |
| Odpowiednik bez AI | S3 (te same decyzje) | S4 (to samo przeszukiwanie) |
| Ryzyko | Wysokie | Średnie |

Pary S3–S5 i S4–S6 różnią się tylko jednym elementem. Dzięki temu widać, ile daje sama sieć, a nie inny zakres uprawnień.

**Wkład naukowy:**

1. Model portu zbudowany i sprawdzony w dwóch portach, z pomiarem, ile kalibracji wymaga przeniesienie.
2. Strategia RL przeniesiona między prawdziwymi portami w trzech wersjach: bez zmian, po douczeniu i uczona od zera.
3. Uczciwe porównanie AI z prostymi regułami, teorią gier i algorytmem genetycznym na tych samych statkach i pogodzie.

Nie znaleźliśmy pracy, która łączy te trzy elementy, ale to wynik kilkunastu wyszukiwań, a nie pełnego przeglądu.

## 2. Co różni Hamburg od Antwerpii

| Cecha | Antwerpia (obecny model) | Hamburg | Skutek dla modelu |
|---|---|---|---|
| Droga od morza | Skalda, z morza przez Vlissingen | Łaba, [ok. 100 km](https://www.hafen-hamburg.de/en/port-of-hamburg-magazine/river-passage/gamechanger-passingbox/); rejs kontenerowca w górę 6–6,5 h, masowca 8 h i więcej | Nowa siatka, podobna budowa |
| Główne wąskie gardło | Śluzy i piloci | **Mijanie dużych statków** na wąskim torze | Nowy mechanizm, patrz [3.3](#33-nowe-mechanizmy-dla-hamburga) |
| Śluzy | 8 kompleksów na trasach do doków i kanałów | Główne terminale kontenerowe bez śluz | Moduł śluz prawie nieużywany |
| Pływ | Silny | [Prawie 4 m](https://www.hafen-hamburg.de/en/port-of-hamburg-magazine/river-passage/gamechanger-passingbox/) w porcie | Moduł pływu bez zmian metody |
| Piloci | Strefy: morze, rzeka, doki | Zmiana w Brunsbüttel, potem piloci portowi; [309 pilotów łabskich i 69 portowych](https://www.hafen-hamburg.de/en/port-of-hamburg-magazine/river-passage/navigators-on-a-special-mission/) | Inne strefy i liczebność |
| Dwóch pilotów na statku | ULCV (od 350 m długości lub 51 m szerokości) | [Zwykle od 350 m, na każdym odcinku](https://www.hafen-hamburg.de/en/port-of-hamburg-magazine/river-passage/titans-of-the-river/) | Nowy próg |
| Terminale kontenerowe | MPET, DP World, PSA Noordzee, PSA Europa | [Burchardkai, Altenwerder, Tollerort, EUROGATE](https://www.hafen-hamburg.de/en/portofhamburg/terminals/) | Nowe nabrzeża i dźwigi |
| Dzisiejsze zarządzanie | W modelu: kto pierwszy, ten lepszy | **HVCC z góry ustala kolejność dużych statków** | Inna strategia bazowa, patrz niżej |

**Zasady mijania i zanurzenia** z [komunikatu portu z 2022 r.](https://www.hafen-hamburg.de/en/press/news/new-fairway-drafts-offer-shipping-greater-flexibility-on-lower-and-outer-elbe/):

- mijanka pod Wedel: 8 km, łączna szerokość dwóch statków poniżej 104 m,
- odcinek od Wedel do ujścia Stör: łączna szerokość poniżej 92 m,
- zanurzenie bez względu na pływ do 13,10 m; z pływem do 15,40 m na wejściu i 14,10 m na wyjściu.

Od kwietnia 2025 r. trwał [test z limitem 110 m](https://hansa.news/hamburg-tests-wider-meeting-box-for-container-ships/) na
odcinku 6,5 km, a port podaje, że w 2025 r. zwiększono dopuszczalne zanurzenia. **Aktualne wartości trzeba wziąć z
oficjalnych przepisów GDWS**, bo powyższe mogą być już nieaktualne.

**HVCC zmienia punkt odniesienia.** Hamburg Vessel Coordination Center [układa kolejność ok. 2 700 dużych statków
rocznie](https://www.hafen-hamburg.de/en/port-of-hamburg-magazine/port-services/coordinated-collaboration/), które nie mogą się
swobodnie mijać. Gdyby porównywać AI z prostą kolejką, zysk byłby zawyżony. Hamburg potrzebuje więc dwóch punktów odniesienia:

- **S0:** kolejka jak w Antwerpii, dla porównania portów,
- **S0-H:** kolejka z wcześniejszym ustaleniem mijania dużych statków, jako przybliżenie dzisiejszej praktyki.

## 3. Co zmienić w obecnym modelu przed przeniesieniem

Przegląd kodu z 14 grudnia 2026. Czas pracy to szacunek dla jednej osoby.

### 3.1 Naprawy, bez których AI nauczy się błędów modelu

Sieć wykorzysta każdą lukę, która obniża koszt. Reguły S1–S4 tego nie robią, dlatego dotąd te braki szkodziły mniej.

| Nr | Problem | Dlaczego przeszkadza AI | Co zrobić | Czas |
|---|---|---|---|---|
| N1 | Kontenerowce płyną za szybko: na rzece 14,6 wobec 12,3 węzła w AIS, paliwo o 30–37 % za wysokie | Samo zwalnianie tych statków daje pozorną oszczędność | Decyzja zespołu, patrz niżej | 1–3 tyg. |
| N2 | Paliwo przed wejściem do obszaru nie jest liczone (P4 w [planie strategii](docs/strategies/port_management_strategies.md)) | Trzymanie statków na morzu wygląda na darmowe | Doliczyć paliwo odcinka dojściowego | 2–4 dni |
| N3 | Statek, który przegapił pływ, po 13 h płynie mimo zbyt małej głębokości | Sieć może celowo czekać na to zwolnienie | Odesłać statek na kotwicowisko lub do następnej wysokiej wody | 3–5 dni |
| N4 | Inne zawory awaryjne, np. zignorowanie zakazu mijania po 1 h | W Hamburgu zakaz mijania jest najważniejszą zasadą | Dla limitów szerokości wyłączyć; każde użycie zaworu karać w nagrodzie | 2–3 dni |
| N5 | Strategia widzi statek dopiero na granicy obszaru | HVCC planuje wcześniej, więc AI miałaby mniej informacji niż dzisiejsza praktyka | Dodać zapowiedzi przypłynięć 6, 12 i 24 h wcześniej, z błędem prognozy | 1–2 tyg. |
| N6 | Prognoza pogody jest doskonała | Sieć nauczy się polegać na wiedzy, której nikt nie ma | Dodać błąd prognozy | 2–3 dni |
| N7 | Zgodność obecnej strategii bazowej z modelem sprzed interfejsu VTS nie jest sprawdzona ([VTS_API.md §10](docs/VTS_API.md)) | Bez tego nie wiadomo, od czego liczyć różnice | Jeden przebieg porównawczy | 1 dzień |

**N1 wymaga Waszej decyzji.** W listopadzie ustaliliście, że model ruchu nie będzie zmieniany z powodu prędkości
kontenerowców ([PINNED.md](docs/PINNED.md)). Dla RL to ustalenie jest ryzykowne. Są dwie możliwości:

- **Zalecana:** poprawić ruch i powtórzyć walidację. Wyniki S0–S4 trzeba wtedy policzyć od nowa.
- **Minimalna:** zostawić ruch, a każdy wynik podawać także bez rejsu kontenerowców. W Antwerpii oszczędność S3 spada
  wtedy z 3,0 % do 1,2 %.

### 3.2 Oddzielenie portu od kodu

Dziś opis Antwerpii jest rozrzucony po wielu plikach:

| Plik | Co jest wpisane na stałe |
|---|---|
| [antwerp_port.py](src/environment/antwerp_port.py) | Układ UTM 31N, granice obszaru, osie torów, doki, terminale, śluzy, mareografy, kotwicowiska, głębokości zastępcze |
| [navigation_rules.py](src/environment/navigation_rules.py) | Odcinki z zakazami mijania, prędkości planowe i współczynniki prędkości, punkty odniesienia |
| [engine.py](src/sim/engine.py) | Ścieżka do grafu, porty pośrednie, pary śluz, podział ruchu na kilometry rzeki, stacje pilotów, zapasowe terminale, główny mareograf |
| [generator.py](src/agents/generator.py) | Kody terminali, strefy portu, skalowanie barek z kanałów |
| [vts.py](src/agents/vts.py) | Okna pływowe dla punktu CP, Zandvliet i Kieldrecht |
| [services.py](src/agents/services.py) | Podział holowników i cumowników między bazy |
| [currents.py](src/environment/currents.py), [tide.py](src/environment/tide.py) | Dwa odcinki Skaldy, stały przepływ rzeki 120 m³/s, poziomy wody w dokach |
| [_common.py](src/strategies/_common.py) | Czasy cykli i progi śluz używane przez S1–S4 |
| [validate.py](src/sim/validate.py) | Przekroje rzeki, śluzy i liczby porównawcze |
| `src/data/` | Pole zbierania AIS, strefy wejścia i postoju oraz dopasowane rozkłady zapisane jako moduły Pythona |

**Docelowy układ:**

```text
ports/
├── antwerp/
│   ├── port.yaml          obszar, układ współrzędnych, osie torów, strefy, terminale, śluzy, mareografy
│   ├── rules.yaml         mijanie, odstępy, okna pływowe, progi pilotów i holowników
│   ├── calibration.yaml   współczynniki prędkości, czasy śluz, przesunięcia
│   ├── validation.yaml    przekroje i wskaźniki
│   └── fitted/            rozkłady dopasowane do AIS
└── hamburg/               ten sam układ
```

Kolejność prac:

1. **Test regresji (2–3 dni).** Zapisać wyniki Antwerpii dla 3 ziaren i krótkich przebiegów.
2. **Przeniesienie stałych do `ports/antwerp/` (3–5 tyg.).** Po każdym pliku wyniki mają być identyczne co do bitu.
3. **Nazwy stref (1 tydz.).** Strefy pilotów `sea`, `river`, `dock` zamienić na listę z opisu portu.
4. **Sprawdzenie na małym, sztucznym porcie (1 tydz.).** Prosta rzeka z jednym terminalem i bez śluz ujawni ukryte
   założenia, zanim powstanie Hamburg.
5. **[MODEL.md](docs/MODEL.md).** Rozdzielić część ogólną od opisu Antwerpii.

### 3.3 Nowe mechanizmy dla Hamburga

| Mechanizm | Co już mamy | Co dodać |
|---|---|---|
| **Limit łącznej szerokości przy mijaniu** | Zakazy mijania dla par statków na odcinkach | Warunek „suma szerokości < limit odcinka”. Sam warunek jest prosty, trudniejsze jest planowanie poniżej |
| **Planowanie mijania przed wejściem na rzekę** | Pięć sprawdzeń VTS | **Szóste sprawdzenie:** czy na całej trasie statek spotka inne duże statki tylko tam, gdzie wolno. Statek 400 m nie może czekać godzinę na środku toru |
| **Miejsca oczekiwania** | Kotwicowiska, postój przy stacji pilotów | Reda w Zatoce Niemieckiej, czekanie przy nabrzeżu na wyjście |
| **Kanał Kiloński** | Kanały jako źródła ruchu | Brunsbüttel jako źródło i ujście ruchu. Same śluzy kanału na początek poza modelem |
| **Obrotnice** | Czas cumowania | Zajęcie obrotnicy przy Waltershofie, dziś [480 m średnicy](https://www.hafen-hamburg.de/en/port-of-hamburg-magazine/river-passage/gamechanger-passingbox/) |
| **Wysokość nad wodą** | Brak | Most Köhlbrand na drodze do Altenwerder. Limit do sprawdzenia w przepisach |
| **Zmienny przepływ rzeki** | Stała wartość | Szereg czasowy przepływu Łaby |
| **Prędkości dozwolone** | Mediana z AIS w dokach i kanałach | Limity na Łabie, dostępne w [narzędziu portalu Tideelbe](https://www.kuestendaten.de/Tideelbe/DE/dynamisch/Allgemeine_Informationen/Hoechstgeschwindigkeiten_im_Tideelbebereich/index.php) |

Planowanie mijania to najważniejsza nowa część modelu i zarazem najciekawsze zadanie dla AI: decyzja o jednym statku
wpływa na inne kilka godzin później.

### 3.4 Przygotowanie pod uczenie maszynowe

Zalety na start: strategie mają już wspólny interfejs, każda decyzja jest sprawdzana przez silnik, losowość jest
rozdzielona na strumienie, a środowisko `venv` ma PyTorch z CUDA i Gymnasium. Komputer ma kartę RTX 4060 z 8 GB pamięci.

| Nr | Co zrobić | Po co | Czas |
|---|---|---|---|
| M1 | Nakładka Gymnasium na `View` i `Control` | Standardowy dostęp dla algorytmów RL | 1 tydz. |
| M2 | Zapis każdej rundy: stan, możliwe decyzje, wybór, skutek | Dane do naśladowania S3 i do S6. Zapisane przebiegi drugiej iteracji nie mają tych danych | 3–5 dni |
| M3 | **Szybki symulator** | Pełny model liczy 25 dni w ok. 22 minuty. Milion rund po 15 minut to ok. 150 h jednego procesu | 3–5 tyg. |
| M4 | Zapis i odtworzenie stanu symulacji | Porównanie „co by było, gdyby” z tego samego momentu | 1–2 tyg. |
| M5 | Osobne ziarna: trening, strojenie, test | Uczciwa ocena | 1 dzień |

**Szybki symulator (M3)** ma liczyć statki jako zdarzenia na uproszczonej sieci odcinków i kolejek, a nie ruch po
69 tys. punktów siatki. Można go zbudować na istniejącym [grafie zgrubnym](src/environment/coarse_graph.py). Warunki przyjęcia:

- działa co najmniej 100 razy szybciej niż pełny model,
- czasy rejsu i czekania różnią się od pełnego modelu o mniej niż 10 %,
- ustawia S0, S1 i S3 w tej samej kolejności co pełny model.

**Wszystkie wyniki w artykule muszą pochodzić z pełnego modelu.** Szybki służy tylko do treningu.

## 4. Dane dla Hamburga

### 4.1 AIS: najważniejsze ryzyko

Jeśli kolektor ruszy 15 grudnia, do końca roku zbierze najwyżej 17 dni, w tym nietypowy okres świąteczny. To tyle, ile
miała kalibracja Antwerpii (26 października – 12 listopada), ale słabszej jakości i bez osobnych dni do sprawdzenia.

| Źródło | Co daje | Ograniczenia | Ocena |
|---|---|---|---|
| [aisstream.io](https://aisstream.io/documentation) | Cały obszar, na żywo, obecny kolektor po zmianie pola | Tylko do 31.12.2026; zasięg na Łabie niesprawdzony | **Uruchomić od razu** |
| Zakup danych historycznych | Dowolny okres, najlepiej 8–12 tygodni | Koszt nieznany, licencja na publikację | **Najpewniejsze, poprosić o wycenę uczelnianą** |
| Współpraca: HPA, WSV, HVCC, uczelnia z Hamburga | Dane i wiedza o przepisach | Długi czas odpowiedzi | Napisać od razu |
| [AISHub](https://www.aishub.net/join-us) | Wspólna sieć odbiorników, zapytania co minutę | Wymaga własnego działającego odbiornika; surowych danych nie wolno przekazywać; brak archiwum | Rezerwa |
| Dane BSH ze stacji w Wedel (2015, 2019) | Przejścia statków koło mijanki | Prawdopodobnie tylko okolice Wedel; katalog nie odpowiadał, warunki niepotwierdzone | Uzupełnienie |

Warto też wznowić zbieranie dla Antwerpii do końca roku. W repozytorium dane kończą się 15 listopada, a dłuższy okres
wzmocniłby również artykuł na SGEM.

### 4.2 Pozostałe dane

| Dane | Źródło | Stan |
|---|---|---|
| Poziomy wody, bieżące | [PEGELONLINE](https://www.pegelonline.wsv.de/webservice/ueberblick): otwarte API, licencja DL-DE Zero 2.0 | Potwierdzone; tylko 31 dni wstecz i dane surowe |
| Poziomy wody, historyczne | [Portal Küstendaten](https://www.kuestendaten.de/DE/Services/Messreihen_Dateien_Download/Download_Zeitreihen_node): sprawdzone szeregi w plikach ASCII, ta sama licencja | Potwierdzone; stacje i rozdzielczość do sprawdzenia |
| Głębokości | [DGM-W 2016 Łaby](https://gdk.gdi-de.org/geonetwork/srv/api/records/E8109C8F-AAAC-4BB2-8E11-E76267CBAEC9), według katalogu raster 1 m | Strona nie odpowiadała; sprawdzić pobieranie, licencję i nowszą wersję z 2022 r. |
| Głębokości w dokach | Hamburg Port Authority | Nie znaleziono otwartego źródła; zapytać |
| Pogoda | Niemiecka służba DWD, stacja przy ujściu Łaby | Do sprawdzenia |
| Rozkłady kontenerowców | Listy zawinięć terminali HHLA i EUROGATE | Do sprawdzenia: dostępność i prawo użycia |
| Przepisy | SeeSchStrO i obwieszczenia GDWS | Pełny aktualny tekst do zdobycia |
| Zużycie paliwa na morzu | EU MRV, jak w Antwerpii | Metoda gotowa |
| **Emisje zmierzone na Łabie** | [Krause i in. 2021](https://amt.copernicus.org/articles/14/5791/2021/): rok pomiarów pod Wedel, 7 402 przejścia statków | **Duży atut:** w Antwerpii NOₓ nie sprawdzono na pomiarach |

Uwaga na układy odniesienia: Hamburg leży w strefie UTM 32N, a wysokości są w NHN. Trzeba je sprowadzić do jednego
poziomu z mapami nawigacyjnymi.

## 5. Strategia S5: uczenie ze wzmocnieniem

### 5.1 Idea

Co 15 minut sieć dostaje obraz portu i dla każdego statku podaje radę: kiedy ruszyć i jak szybko płynąć. Uczy się przez
próby w symulacji. Przepisy dalej pilnuje silnik, więc sieć nie może wydać niedozwolonego polecenia.

### 5.2 Co widzi sieć

Port jest grafem z dwoma rodzajami węzłów:

- **statki:** klasa, długość, szerokość, zanurzenie, stan, czas czekania, spóźnienie, zużycie paliwa, odległość do celu,
- **zasoby:** strefa pilotów, nabrzeże, odcinek z limitem mijania, śluza.

Krawędź łączy statek z zasobem, którego będzie potrzebował, i niesie przewidywany czas dotarcia. Do tego dochodzą dane
wspólne: faza pływu, wiatr, widzialność, pora dnia.

**Warunek przenoszenia:** żadna cecha nie może zdradzać portu. Zamiast nazw i współrzędnych używamy wielkości
względnych: minut do zasobu, udziału wolnych pilotów, sumy szerokości podzielonej przez limit odcinka, zapasu wody
podzielonego przez zanurzenie. Śluza i mijanka są wtedy dla sieci tym samym: zasobem z kolejką.

### 5.3 Decyzje

| Statek | Możliwe decyzje |
|---|---|
| Czekający na zgodę | Start teraz, za 15 lub za 45 min × prędkość 100, 85 lub 70 % |
| Płynący do wspólnego zasobu | Prędkość 100, 85 lub 70 % |

To dokładnie decyzje S3. Niedozwolone są ukrywane przed wyborem (*action masking*). W Hamburgu przyda się dłuższe
opóźnienie startu, np. 2 h, żeby trafić w miejsce mijania. Trzeba je wtedy dodać także do S3, S4 i S6.

### 5.4 Nagroda

Kara naliczana w każdej rundzie, w kilogramach paliwa, tak jak koszt w S3:

```math
r_t = -\Big(\Delta F_t + \sum_i v_i\,\Delta W_{i,t} + c_L\,\Delta L_t + c_Z\,Z_t\Big)
```

gdzie ΔF to spalone paliwo, ΔW czas czekania statku *i* z jego wartością czasu *v*, ΔL dodatkowe spóźnienie
kontenerowców, a Z liczba użyć zaworów awaryjnych. Wagi ustalamy **przed** treningiem i podajemy wyniki także dla wag
×0,5 i ×2. Bez kary za spóźnienia sieć po prostu zwolni wszystkie statki.

### 5.5 Sieć i trening

- **Sieć:** grafowa z uwagą (GAT), 2–3 warstwy, ok. 128 neuronów; wspólna dla wszystkich statków, więc działa dla
  dowolnej ich liczby.
- **Algorytm:** PPO w wersji wieloagentowej. Przy treningu ocena korzysta z pełnego obrazu portu, a decyzje ze wspólnej
  sieci.

| Etap | Co się dzieje | Gdzie |
|---|---|---|
| 1. Naśladowanie | Sieć uczy się powtarzać decyzje S3 | Zapisy z pełnego modelu |
| 2. Nauka przez próby | PPO ulepsza strategię; losowo zmieniany ruch ×0,8–×1,6, liczba pilotów, czasy usług i limity mijania | Szybki symulator |
| 3. Dostrojenie | Krótka nauka, usuwa różnice między symulatorami | Pełny model |
| 4. Zamrożenie | Sieć już się nie uczy | Test na nowych ziarnach |

Losowe zmienianie warunków w etapie 2 (*domain randomization*) ma kluczowe znaczenie: sieć trenowana w jednym,
niezmiennym porcie nauczy się go na pamięć.

### 5.6 Przeniesienie do Hamburga

| Wersja | Nauka w Hamburgu | Co pokazuje |
|---|---|---|
| S5-0 | Brak | Czy wiedza z Antwerpii jest ogólna |
| S5-F | Krótka, np. 10 % pełnego treningu | Ile trzeba douczyć |
| S5-H | Od zera | Najlepszy możliwy wynik tej metody |

## 6. Strategia S6: sieć przewidująca skutki decyzji

### 6.1 Idea

S4 szuka najlepszego planu, ale ocenia plany ręcznie napisanym, uproszczonym kosztem: liczy tylko opóźnienia, które
pary statków sprawiają sobie przy najbliższej śluzie i przy pilotach. Nie widzi skutków kilka godzin później.

S6 zostawia przeszukiwanie z S4, a **koszt zastępuje siecią, która nauczyła się z symulacji, co naprawdę dzieje się po
każdej decyzji**. Sieć nie decyduje, tylko przewiduje. Przewidywania można sprawdzić i wyjaśnić, co ułatwia publikację i
rozmowę z praktykami.

### 6.2 Co przewiduje

Dla każdego statku i każdej z jego decyzji:

| Wyjście sieci | Horyzont |
|---|---|
| Czas dotarcia do następnego zasobu i do nabrzeża | Do końca rejsu |
| Czas czekania na pilota, miejsce mijania i nabrzeże | Do końca rejsu |
| Zużycie paliwa | Do końca rejsu |
| **Dodatkowe czekanie innych statków** | 6 h |

Wejściem jest ten sam graf co w S5, więc kod jest wspólny. Sieć uczy się **poprawki do obecnego kosztu S4**, a nie całego
kosztu. Dzięki temu na początku nie jest gorsza od S4 i potrzebuje mniej danych.

### 6.3 Dane treningowe

Zwykłe zapisy S0–S4 nie wystarczą. Strategie zwalniają głównie statki, które i tak czekałyby w kolejce, więc sieć
uznałaby, że zwalnianie powoduje kolejki. Potrzebne są dwa rodzaje danych:

1. **Przebiegi z losowymi radami:** ok. 10–20 % decyzji wybieranych losowo spośród dozwolonych.
2. **Rozgałęzienia:** ten sam moment odtworzony kilka razy z inną decyzją jednego statku (wymaga M4). To najlepsze
   dane, bo różnica wynika tylko z tej decyzji.

### 6.4 Niepewność

Uczymy 5 sieci i patrzymy, czy się zgadzają (*deep ensemble*). Plan oceniamy średnim kosztem powiększonym o karę za
rozbieżność. Jeśli sieci bardzo się różnią, S6 wraca do zwykłego kosztu S4. To zabezpieczenie jest szczególnie ważne w
Hamburgu, którego sieć nie widziała.

### 6.5 Dlaczego warto mieć obie strategie

- **S6 jest zabezpieczeniem artykułu.** Uczenie z nadzorem jest stabilniejsze niż RL. Jeśli S5 zawiedzie, zostaje
  działająca strategia oparta na sieci.
- **Porównanie jest ciekawe samo w sobie:** lepiej uczyć się decyzji czy ich skutków?
- **Sieć z S6 pomaga wyjaśnić S5,** bo pokazuje, jakich skutków unika strategia RL.

## 7. Eksperymenty

### 7.1 Hipotezy

| Nr | Hipoteza | Kiedy ją odrzucamy |
|---|---|---|
| H1 | Model z zachowaniem statków z Antwerpii odtwarza większość wskaźników Hamburga po kalibracji kilku parametrów | Poniżej 70 % wskaźników wynikowych zgodnych z AIS |
| H2 | S5 i S6 mają niższy koszt łączny niż S3 i S4 | Przedział 95 % różnicy zawiera zero |
| H3 | S5 przeniesiona bez nauki (S5-0) jest lepsza niż S1 w Hamburgu | Przedział 95 % różnicy zawiera zero lub S1 jest lepsza |
| H4 | Po 10 % treningu S5-F osiąga co najmniej 90 % zysku S5-H | Poniżej 90 % |

Odrzucenie H2 też nadaje się do publikacji. Oznacza, że proste i zrozumiałe metody wystarczają.

### 7.2 Plan

| Nr | Eksperyment | Port |
|---|---|---|
| E1 | Test regresji po oddzieleniu portu od kodu | Antwerpia |
| E2 | Przeniesienie modelu: (a) tylko geografia i napływ statków, (b) kalibracja kilku parametrów, (c) pełna kalibracja | Hamburg |
| E3 | Porównanie S0–S6 przy ruchu ×1,0 i ×1,5; w Hamburgu także S0-H | Oba |
| E4 | S5-0, S5-F, S5-H; to samo dla S6 | Hamburg |
| E5 | Usuwanie elementów: bez naśladowania, bez losowych warunków, bez grafu, bez kary za niepewność | Antwerpia |
| E6 | Odporność: 50 i 80 % statków słucha rad, zakłócenia, wykładnik prędkości 2,5 i 3,5, paliwo bez rejsu kontenerowców | Oba |

### 7.3 Zasady porównania

- **Nowe ziarna testowe** dla wszystkich strategii, co najmniej 10. Ziaren 2–7 użyto już przy pracy nad S1–S4.
- **Co najmniej 5 niezależnych treningów** S5 i S6. Podajemy wszystkie, a nie najlepszy.
- **Te same informacje** dla każdej strategii, także zapowiedzi przypłynięć.
- **Główna miara ustalona z góry:** koszt z nagrody S5. Obok osobno: paliwo, CO₂, NOₓ, czekanie, spóźnienia powyżej 2 h,
  zużycie czasu pilotów.
- **Czas decyzji:** poniżej 10 sekund na rundę.

**Koszt obliczeń.** 7 strategii × 2 poziomy ruchu × 2 porty × 10 ziaren to 280 przebiegów po 60 dni. Przy dotychczasowych
czasach (4 przebiegi naraz w ok. 70 min przy ×1,0 i 120 min przy ×1,5) daje to ok. 110 godzin, czyli ok. 5 dób. Dochodzą
niezależne treningi, S0-H i eksperymenty E4–E6, więc razem trzeba liczyć 2–4 tygodnie pracy komputera.

## 8. Plan artykułu

### 8.1 Rozdziały

| Rozdział | Treść | Rysunki i tabele |
|---|---|---|
| 1. Introduction | Pośpiech do kolejki, porty pływowe, dlaczego jeden port nie wystarcza; pytania i wkład | Mapa obu portów w tej samej skali |
| 2. Related work | Symulacje portów, RL w ruchu morskim, przenoszenie strategii w ruchu drogowym | Tabela: praca, walidacja, RL, przenoszenie |
| 3. Simulation model | Krótko, z odwołaniem do artykułu z SGEM; opis portu jako dane wejściowe | Schemat: wspólny rdzeń i dwa opisy portów |
| 4. Transfer to Hamburg | Dane, nowe mechanizmy, trzy poziomy kalibracji | Zgodność z AIS dla poziomów a, b i c |
| 5. Management strategies | S0–S4 krótko, S5 i S6 dokładnie | Graf portu widziany przez sieć; schemat treningu |
| 6. Results | E3–E6 | Wyniki z przedziałami 95 %; krzywe uczenia w Hamburgu |
| 7. What the networks learned | Które statki są zwalniane i kiedy; przykład mijania pod Wedel | Wykres trasy dwóch statków w czasie |
| 8. Discussion | Ograniczenia, wdrożenie, kto zyskuje | |
| 9. Conclusions | Odpowiedzi na pytania z rozdziału 1 | |

**Najważniejszy rysunek** to krzywe uczenia w Hamburgu: strategia przeniesiona z Antwerpii i uczona od zera, a w tle
poziome linie S0-H, S1 i S3. Odpowiada na pytanie główne jednym obrazkiem.

### 8.2 Szkic abstraktu

Wartości w nawiasach trzeba uzupełnić wynikami.

> Vessel traffic management strategies are usually developed and tested for a single port, so it is unclear whether
> their benefits hold elsewhere. This paper transfers an agent-based traffic simulation from the Port of Antwerp to the
> Port of Hamburg and tests whether learned management strategies can be transferred with it. Port-specific geography,
> rules and demand are separated from a common simulation core, and the Hamburg model is validated against Automatic
> Identification System (AIS) data at three levels of recalibration. Two neural strategies are proposed. The first is a
> graph-based policy trained by reinforcement learning, which advises ships when to start and how fast to sail. The
> second predicts the consequences of candidate decisions and guides an evolutionary search. Both represent ships and
> shared resources as a graph without port-specific features. They are compared with rule-based, game-theoretic and
> evolutionary strategies under identical traffic and weather. In Hamburg, the policy trained in Antwerp achieves [X]%
> of the improvement of a policy trained locally without any further training, and [Y]% after fine-tuning with one tenth
> of the training data. [Main result on fuel, emissions and waiting time.] The results show [whether and when] learned
> traffic management can be reused between ports.

**Słowa kluczowe:** vessel traffic management, reinforcement learning, graph neural networks, transfer learning,
agent-based simulation, port of Hamburg

### 8.3 Gdzie wysłać

| Czasopismo | Dlaczego pasuje |
|---|---|
| *Transportation Research Part C* | Sterowanie ruchem i AI; najwyższe wymagania |
| *Engineering Applications of Artificial Intelligence* | Nacisk na metodę AI w zastosowaniu |
| *Ocean Engineering* | Żegluga i symulacja; cytujemy stamtąd metody paliwowe |
| *Journal of Marine Science and Engineering* | Publikuje podobne prace o RL; otwarty dostęp, płatny |

Przed wyborem sprawdźcie aktualną punktację, opłaty i zakres.

## 9. Zastosowania

- **Centra koordynacji, takie jak HVCC:** podpowiedź, w jakiej kolejności i z jaką prędkością wpuszczać duże statki.
- **Armatorzy:** niższe zużycie paliwa i mniejsze koszty uprawnień do emisji.
- **Planowanie inwestycji:** sprawdzenie skutków szerszej mijanki, nowej obrotnicy lub większej liczby pilotów przed budową.
- **Szkolenie operatorów VTS:** odtwarzanie trudnych sytuacji i porównanie decyzji.
- **Mniejsze porty:** gotowa metoda, jeśli wystarczy krótkie douczenie zamiast budowy wszystkiego od zera.
- **Badania:** środowisko testowe RL oparte na modelu sprawdzonym na prawdziwych danych.

To ma być **doradztwo, a nie automatyczne sterowanie**. Decyzję podejmuje człowiek, a prawdziwe wdrożenie wymagałoby
testów bezpieczeństwa, których ten projekt nie obejmuje.

## 10. Zalety i wady projektu

| Zalety | Wady i ryzyka |
|---|---|
| Nowe pytanie: przenoszenie strategii między prawdziwymi portami | Dużo nowych elementów naraz: port, RL i druga sieć |
| Gotowy, sprawdzony model i interfejs strategii | Opis Antwerpii jest głęboko wpisany w kod; oddzielenie zajmie tygodnie |
| Cztery mocne punkty odniesienia, a nie tylko kolejka | S1 już dziś skraca czekanie prawie tak jak S3 i S4, więc dla AI może zostać mało miejsca |
| Mijanie na Łabie to problem, w którym przewidywanie naprawdę się liczy | Przepisy mijania trzeba odtworzyć dokładnie, inaczej wyniki nic nie znaczą |
| Pomiary emisji pod Wedel pozwalają sprawdzić NOₓ | Pomiary pochodzą z innego okresu niż nasz ruch |
| Część danych o Łabie jest otwarta | **Źródło AIS znika 31 grudnia 2026** |
| S6 chroni artykuł, jeśli RL zawiedzie | Sieci trudniej wyjaśnić niż proste reguły |
| Obliczenia mieszczą się na jednym komputerze, jeśli powstanie szybki symulator | Bez niego pełny trening RL jest niepraktyczny |
| Wynik negatywny też jest wartościowy | Recenzenci mogą oczekiwać wyraźnej przewagi AI |

**Trzy największe zagrożenia i odpowiedź na nie:**

1. **Brak danych AIS.** Zbierać od razu i równolegle prosić o wycenę danych historycznych. Bez co najmniej 4 pełnych
   tygodni nie obiecujemy zwalidowanego modelu Hamburga.
2. **AI wykorzystuje błędy modelu.** Najpierw naprawy N1–N4, potem trening. Przy każdym dobrym wyniku sprawdzamy, skąd
   pochodzi oszczędność.
3. **Za duży zakres.** Jeśli prace się przeciągną, dzielimy materiał na dwa artykuły: model i S0–S4 w Hamburgu, a osobno
   S5 i S6.

## 11. Literatura

Oznaczenia: **✔** opis sprawdzony na stronie publikacji lub w jej tekście; **○** znamy tylko opis z wyszukiwarki albo
z naszej prezentacji, trzeba przeczytać przed cytowaniem. Także przy ✔ w większości przypadków sprawdzono tylko abstrakt.

### 11.1 AI w zarządzaniu ruchem statków i portem

| Praca | Co nam daje | |
|---|---|---|
| Singh, Kumar, Lau (2020), [*Hierarchical Multiagent RL for Maritime Traffic Management*](https://aamas.csc.liv.ac.uk/Proceedings/aamas2020/pdfs/p1278.pdf), AAMAS | **Najbliższa praca:** statki jako agenci, VTS jako nadzorca, rada o czasie przejścia strefy; cieśnina Singapurska, 6 miesięcy danych. Bez pilotów i pływu | ✔ |
| Singh, Kumar, Lau (2019), [*Multiagent Decision Making for Maritime Traffic Management*](https://ojs.aaai.org/index.php/AAAI/article/view/4575), AAAI | Wcześniejsza wersja metody; autorów sprawdzić | ○ |
| Zhen, Sun, Fang (2025), [*Optimization of Inbound and Outbound Vessel Scheduling in One-Way Channel Based on RL*](https://www.mdpi.com/2077-1312/13/2/237), JMSE 13(2), 237 | Kolejność statków na wąskim torze, blisko problemu Łaby; ponad 40 % mniej opóźnień niż kolejka | ✔ |
| Liu i in. (2025), [*Joint berth allocation and vessel sequencing with speed optimization*](https://ideas.repec.org/a/eee/transe/v197y2025ics1366554525001309.html), Transp. Res. Part E 197 | Nabrzeże, kolejność i prędkość razem; algorytm genetyczny z RL, blisko S4 i S6 | ✔ |
| March Moya, Schulte, Tierney, Yorke-Smith, [*A RL Approach for the Dynamic Berth Allocation Problem*](https://starlab.ewi.tudelft.nl/yorke-smith/papers/c51.pdf) | Sieć grafowa niezależna od liczby statków; link nie zawsze działa | ○ |
| Alqithami (2025), [*CH-MARL*](https://arxiv.org/abs/2502.02060), arXiv; nowsza wersja [*EcoFair-CH-MARL*](https://arxiv.org/abs/2603.14625) | RL z limitem emisji i sprawiedliwym podziałem kosztów | ✔ |
| Park i in. (2026), [*RL-Based Ship Voyage Planning with Berth Dwell-Time Prediction*](https://www.mdpi.com/2077-1312/14/1/43), JMSE 14(1), 43 | Just-In-Time: przewidywanie postoju i RL do wyboru prędkości | ✔ |
| Grgičević, Coates (2026), *PULSE: guidance games for maritime traffic management*, J. Mar. Sci. Technol. 31 | Podstawa S3 i punkt odniesienia dla S5 | ○ |
| Grgičević (2024), *Multi-Agent Maritime Traffic Simulator*, Model. Identif. Control 45(4) | Symulator i VTS oparty na teorii gier | ○ |

### 11.2 Przenoszenie strategii między sieciami

| Praca | Co nam daje | |
|---|---|---|
| Schmidt i in. (2024), [*TransferLight*](https://arxiv.org/abs/2412.09719) | **Wzór dla S5:** graf, wspólne wagi i losowe warunki; działa w nowych sieciach drogowych bez douczania | ✔ |
| Devailly, Larocque, Charlin (2021), [*IG-RL*](https://arxiv.org/abs/2003.05738), IEEE T-ITS | Strategia o stałej wielkości dla dowolnej sieci dróg | ✔ |
| Devailly, Larocque, Charlin (2022), [*Model-based graph RL*](https://arxiv.org/abs/2208.00659) | Przewidywanie skutków i przenoszenie razem; blisko S6 | ✔ |
| Ye i in. (2025), [*FitLight*](https://arxiv.org/abs/2502.11937) | Naśladowanie jako szybki start RL | ✔ |
| Natterer i in. (2025), [*Machine Learning Surrogates for Optimizing Transportation Policies with Agent-Based Models*](https://arxiv.org/abs/2501.11057) | Sieć zastępuje wolną symulację; ważne dla M3 i S6 | ○ |

### 11.3 Metody AI

| Praca | Do czego | |
|---|---|---|
| Schulman i in. (2017), [*Proximal Policy Optimization*](https://arxiv.org/abs/1707.06347) | Algorytm S5 | ✔ |
| Yu i in. (2022), [*The Surprising Effectiveness of PPO in Cooperative, Multi-Agent Games*](https://arxiv.org/abs/2103.01955), NeurIPS | PPO dla wielu agentów | ✔ |
| Veličković i in. (2018), [*Graph Attention Networks*](https://arxiv.org/abs/1710.10903), ICLR | Budowa sieci | ✔ |
| Huang, Ontañón (2022), [*Invalid Action Masking*](https://arxiv.org/abs/2006.14171), FLAIRS | Ukrywanie niedozwolonych decyzji | ✔ |
| Ross, Gordon, Bagnell (2011), [*A Reduction of Imitation Learning…*](https://arxiv.org/abs/1011.0686), AISTATS | Naśladowanie S3 (metoda DAgger) | ✔ |
| Tobin i in. (2017), [*Domain Randomization*](https://arxiv.org/abs/1703.06907) | Losowe warunki w treningu | ✔ |
| Lakshminarayanan i in. (2017), [*Deep Ensembles*](https://arxiv.org/abs/1612.01474), NIPS | Niepewność w S6 | ✔ |
| Chua i in. (2018), [*Deep RL in a Handful of Trials*](https://arxiv.org/abs/1805.12114), NIPS | Planowanie z siecią, która przewiduje skutki | ✔ |
| Henderson i in. (2018), [*Deep RL that Matters*](https://arxiv.org/abs/1709.06560), AAAI | Dlaczego potrzeba wielu treningów | ✔ |
| Agarwal i in. (2021), [*Deep RL at the Edge of the Statistical Precipice*](https://arxiv.org/abs/2108.13264), NeurIPS | Jak podawać wyniki przy małej liczbie treningów | ✔ |

### 11.4 Symulacja portów, AIS i przewidywanie przypłynięć

| Praca | Co nam daje | |
|---|---|---|
| Bakker i in. (2024), [*Port Accessibility Depends on Cascading Interactions…*](https://mdpi.com/2077-1312/12/6/1006), JMSE 12(6), 1006 | **Ważne porównanie modelu:** symulacja terminalu w Rotterdamie z pływem, sprawdzona na AIS | ✔ |
| [*OpenTNSim*](https://github.com/TUDelft-CITG/OpenTNSim), TU Delft | Otwarty symulator sieci wodnych; możliwy wzór szybkiego symulatora | ○ |
| Xiao i in. (2013), [*Nautical traffic simulation with multi-agent system*](https://repository.tudelft.nl/file/File_46b64586-cf12-4010-8bb4-5e9a37d98156) | **Ten sam model w dwóch miejscach** (Rotterdam i Chiny), sprawdzany na AIS, ale na prostych odcinkach poniżej 10 km i bez zarządzania ruchem | ✔ |
| Onyango i in. (2022), [*A Quasi-Intelligent Maritime Route Extraction from AIS Data*](https://pmc.ncbi.nlm.nih.gov/articles/PMC9693430/), Sensors 22(22), 8639 | Tory wodne odczytane z AIS bez nadzoru; pomoże zbudować siatkę Łaby | ✔ |
| Zhang i in. (2023), [*Prediction of Vessel Arrival Time to Pilotage Area*](https://arxiv.org/abs/2403.09969), IEEE ITSC | Błąd ok. 4,6–4,9 min w Singapurze; wzór dla zapowiedzi przypłynięć (N5) | ✔ |
| Abdi, Amrit (2024), [*Enhancing vessel arrival time prediction*](https://dare.uva.nl/id/d896613b-02c1-4555-b7ac-f252300b17c6), Expert Syst. Appl. 252 | Łączenie AIS, danych statku i pogody | ✔ |

### 11.5 Łaba, Hamburg i emisje

| Praca | Co nam daje | |
|---|---|---|
| Krause i in. (2021), [*Estimation of ship emission rates at a major shipping lane by long-path DOAS*](https://amt.copernicus.org/articles/14/5791/2021/), AMT 14 | **Pomiary NOₓ i SO₂ pod Wedel**, rok, 7 402 przejścia | ✔ |
| Diesch i in. (2013), [*Gaseous and particulate emissions from marine vessels… Elbe*](https://acp.copernicus.org/articles/13/3603/2013), ACP 13 | Czynniki emisji ze 139 statków na dolnej Łabie | ✔ |
| Aulinger (2016), [model emisji statków w porcie Hamburg](https://cmascenter.org/conference/2016/abstracts/aulinger_combined_line-point-source_2016.pdf), CMAS | Porównanie metody liczenia emisji w porcie | ○ |
| [*Investigation of a port queuing system on CO₂ emissions from container shipping*](https://pubmed.ncbi.nlm.nih.gov/40393329/) (2025) | Wpływ zasad kolejki na emisje, argument do wstępu | ○ |

Źródła metody paliwowej (IMO, EMEP/EEA, MAN, Bolt, EMS) zostają takie jak w [MODEL.md §17.1](docs/MODEL.md).

## 12. Harmonogram i punkty decyzji

Szacunek dla czteroosobowego zespołu pracującego obok studiów.

| Okres | Prace | Wynik |
|---|---|---|
| **Do 31 grudnia 2026** | Kolektor AIS dla Hamburga, zapytania o dane, przepisy | Dane i odpowiedź, czy projekt jest możliwy |
| Styczeń–luty 2027 | Naprawy N1–N7, test regresji, oddzielenie portu od kodu | Antwerpia działa z opisu portu |
| Marzec–kwiecień | Siatka Łaby, pływ, prąd, mijanie; równolegle M1–M4 | Pierwszy przebieg Hamburga |
| Maj–czerwiec | Walidacja Hamburga; S5 i S6 w Antwerpii | Punkt decyzji 3 |
| Lipiec | SGEM w Albenie, opinie o modelu | Poprawki |
| Sierpień–wrzesień | S5 i S6 w Hamburgu, eksperymenty E3–E6 | Wyniki |
| Październik–grudzień | Pisanie i wysłanie | Artykuł |

**Podział pracy:** model Łaby i przepisy; dane AIS i walidacja; S5; S6 z szybkim symulatorem.

**Punkty decyzji:**

| Nr | Kiedy | Pytanie | Jeśli nie |
|---|---|---|---|
| 1 | Pierwsza doba zbierania | Czy AIS pokrywa całą Łabę? | Tylko dane kupione lub od partnera |
| 2 | Koniec stycznia 2027 | Czy mamy lub dostaniemy co najmniej 4 pełne tygodnie AIS? | Artykuł o S5 i S6 w Antwerpii, z przenoszeniem na sztucznych portach |
| 3 | Koniec czerwca 2027 | Czy S5 lub S6 jest w Antwerpii co najmniej tak dobra jak S3? | Artykuł o przeniesieniu modelu i S0–S4; AI jako wynik negatywny |
| 4 | Wrzesień 2027 | Czy Hamburg spełnia H1? | Więcej kalibracji albo węższe wnioski |

**Pierwsze kroki:**

- [ ] Uruchomić kolektor AIS dla Łaby i sprawdzić zasięg po dobie.
- [ ] Wznowić kolektor dla Antwerpii do 31 grudnia.
- [ ] Wysłać zapytania o historyczne dane AIS i licencję na publikację.
- [ ] Napisać do HPA, HVCC i uczelni w Hamburgu.
- [ ] Zdobyć aktualne przepisy mijania i zanurzeń na Łabie.
- [ ] Podjąć decyzję w sprawie prędkości kontenerowców (N1).
- [ ] Przeczytać w całości pracę Singha i in. (2020) oraz TransferLight (2024).
