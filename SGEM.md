# SGEM 2027: propozycje referatu dla sekcji 7 i 18

Dwa warianty referatu o symulacji portu w Antwerpii

## Spis treści

- [1. Porównanie wariantów](#1-porównanie-wariantów)
- [2. Wymagania SGEM](#2-wymagania-sgem)
- [3. Wariant A: sekcja 7, model i walidacja](#3-wariant-a-sekcja-7-model-i-walidacja)
- [4. Wariant B: sekcja 18, paliwo i emisje](#4-wariant-b-sekcja-18-paliwo-i-emisje)
- [5. Zasady wspólne dla obu wariantów](#5-zasady-wspólne-dla-obu-wariantów)
- [6. Do zrobienia przed zgłoszeniem](#6-do-zrobienia-przed-zgłoszeniem)

## 1. Porównanie wariantów

| | Wariant A | Wariant B |
|---|---|---|
| Sekcja | 7. Geoinformatics and Spatial Data Modeling | 18. Air Quality, Pollution Control, and Climate Change Mitigation |
| Pytanie | Czy z publicznych danych przestrzennych i AIS da się zbudować wiarygodny model ruchu całego portu? | Ile paliwa i emisji można oszczędzić samym zarządzaniem ruchem statków? |
| Główny wynik | 126 ze 135 wskaźników zgodnych z AIS w dniach kalibracji, 96 ze 121 w dniach odłożonych | S3 i S4: ok. 3 % mniej paliwa i CO₂ oraz ok. 6 % mniej NOₓ przy dzisiejszym ruchu |
| Rola strategii S1–S4 | Przykład zastosowania, ok. 1 strony | Główny temat |
| Rola modelu | Główny temat | Narzędzie, ok. 1 strony |
| Największe ryzyko | Tylko 3 dni danych odłożonych | Model zawyża prędkość kontenerowców, a to one dają większość oszczędności |
| Praca do wykonania | Mała: wyniki są gotowe | Średnia: potrzebna analiza wrażliwości |

**Rekomendacja: wariant A.** Wyniki są gotowe i najlepiej udokumentowane, a temat trafia wprost w podtematy sekcji.
Wariant B ma mocniejszy przekaz dla szerszej publiczności, ale wymaga najpierw odpowiedzi na zastrzeżenie z
[punktu 4.6](#46-główne-zastrzeżenie-prędkość-kontenerowców).

Można też zgłosić oba referaty. Muszą wtedy mieć różne tezy, rysunki i tabele, a drugi powinien cytować pierwszy
jako opis modelu.

## 2. Wymagania SGEM

Stan strony sgem.org z 14 grudnia 2026. Część plików na stronie pochodzi jeszcze z edycji 2026.

| Element | Wymaganie |
|---|---|
| Termin i miejsce | 3–12 lipca 2027, Albena (Bułgaria); sesje 5–11 lipca |
| Terminy zgłoszeń | Jeszcze nieogłoszone („Deadline temporarily unavailable”) |
| Język | Angielski |
| Długość artykułu | 6–8 stron razem z tytułem, abstraktem, rysunkami i literaturą; do 12 stron za dopłatą 69 EUR, do 16 za 139 EUR |
| Format | Szablon SGEM (.doc); A4, marginesy 3 cm, Times New Roman 12 pt, pojedyncza interlinia |
| Literatura | Styl APA, numerowana w kolejności cytowania: [1], [2] |
| Wystąpienie ustne | 10 minut + 5 minut pytań; najwyżej 1–2 slajdy na minutę |
| Poster | A1 pionowo, ok. 5–7 minut omówienia |
| Recenzja | Najpierw abstrakt, potem pełny artykuł; podwójnie ślepa, 2–3 recenzentów |
| Abstrakt oceniany za | Zgodność z sekcją, wkład, jasny problem i cel, metodykę, język, słowa kluczowe |

Na stronach, które sprawdziliśmy, nie ma limitu słów abstraktu, liczby słów kluczowych, limitu artykułów na autora ani
kwoty opłaty konferencyjnej. Abstrakty poniżej mają ok. 200 słów.

Recenzja jest podwójnie ślepa, więc sprawdźcie, czy w recenzowanym pliku można podać autorów, koło naukowe i adres
repozytorium.

## 3. Wariant A: sekcja 7, model i walidacja

### 3.1 Tytuł, podtematy i teza

**Tytuł:** *Agent-Based Geospatial Simulation of Vessel Traffic in the Port of Antwerp as a Decision Support Tool for
Reducing Waiting Times and Emissions*

**Tytuł ostrożniejszy (zalecany):** *Agent-Based Geospatial Simulation of Vessel Traffic in the Port of Antwerp:
Model, AIS Validation and Use in Decision Support*

Pierwszy tytuł obiecuje krótsze czekanie. Przy dzisiejszym ruchu łączne czekanie spada istotnie tylko w S2 (o 2 %), a
wyraźnie, o ok. 4,5 %, dopiero przy ruchu ×1,5. Drugi tytuł stawia na pierwszym miejscu to, co jest najmocniejsze.

**Podtematy sekcji:**

- *Visualization and Simulation of Geospatial Data*: symulacja i przeglądarka przebiegów,
- *Advanced Geospatial Modeling Techniques*: siatka nawigacyjna z pływem i prądem,
- *Decision Support Systems for Resource and Environmental Management*: porównanie strategii VTS,
- *Data Integration for Earth Sciences and Environmental Monitoring*: 17 zbiorów danych w jednym modelu.

**Teza:** połączenie batymetrii, pływów, pogody, przepisów i danych AIS w jednym grafie daje model całego portu, który
odtwarza większość mierzalnych cech ruchu, także tych, do których nie był dopasowany.

**Wkład, który warto nazwać wprost:**

1. Jeden model od Morza Północnego po doki, a nie osobny model toru, śluzy lub terminalu.
2. Przejezdność zależna od czasu: głębokość + pływ + spiętrzenie sztormowe, osobno dla zanurzenia każdego statku.
3. Walidacja, w której model mierzy się dokładnie tak jak AIS, a każdy wskaźnik ma etykietę: wejściowy, kalibrowany
   albo wynikowy.
4. Uczciwe porównywanie strategii: te same statki i ta sama pogoda w każdym wariancie.

### 3.2 Co napisać

Plan na 8 stron. Numery § odnoszą się do [docs/MODEL.md](docs/MODEL.md).

| Rozdział | Strony | Treść | Źródło |
|---|---|---|---|
| Tytuł, abstrakt, słowa kluczowe | 0,5 | Z punktu [3.5](#35-szkic-abstraktu) | |
| 1. Introduction | 0,75 | Dlaczego port pływowy jest trudny: okna pływowe, śluzy, piloci, wspólny tor. Czego brakuje w literaturze. Cel i cztery punkty wkładu | Literatura z prezentacji |
| 2. Study area and data | 1 | Mapa obszaru. Tabela danych w 5–6 grupach, nie wszystkie 17 pozycji | §2 |
| 3. Spatial model | 1,5 | Siatka, głębokości, warunek przejezdności, pływ i prąd | §3, §4 |
| 4. Agents and port services | 1 | Generowanie statków, ruch co 5 min, piloci, śluzy, nabrzeża, bazowy VTS | §6–§15 |
| 5. Validation | 1,5 | Metoda, tabela wyników, rysunek, lista niezgodności | §19 |
| 6. Application to decision support | 0,75 | S0 i S1–S4 w jednej tabeli, dwa–trzy zdania o każdej | §21 |
| 7. Discussion and limitations | 0,5 | Z punktu [3.6](#36-trudne-pytania) | §18 |
| 8. Conclusions, References | 0,5 | Trzy wnioski, 10–15 pozycji | |

**Rozdział 3, Spatial model.** To serce artykułu dla tej sekcji. Napiszcie:

- **Cztery typy siatki** i powód każdego:

  | Siatka | Komórka | Układ |
  |---|---|---|
  | Morze | 250 × 250 m | Regularna, tylko tam, gdzie płynie ruch do Skaldy |
  | Rzeka | 200 m wzdłuż × 50 m w poprzek | Wzdłuż osi toru, dopasowanej do śladów AIS dużych statków |
  | Kanały | 200 × 50 m | Wzdłuż osi kanału |
  | Port | 50 × 50 m | Regularna |

- **Warunek przejezdności**, najważniejszy wzór artykułu:

  ```math
  d(n) + h(n,t) \ge T + \mathrm{UKC}
  ```

  gdzie *d* to głębokość na mapie, *h* poziom wody, *T* zanurzenie, a UKC zapas wody pod stępką.
- **Poziom wody:** analiza harmoniczna 11 mareografów (ok. 60 składowych, ok. 2 lata danych) oraz spiętrzenie
  z regresji na wiatr i ciśnienie.
- **Prąd:** z bilansu wody w rzece, skalibrowany na AIS i atlasie prądów (błąd 0,15 m/s RMSE na Skaldzie Morskiej).
- **Układy odniesienia:** odległości w UTM 31N, głębokości sprowadzone do LAT z TAW i NAP. Recenzenci tej sekcji na to
  patrzą, a ujednolicenie trzech poziomów odniesienia jest realną pracą geoinformatyczną.

**Rozdział 5, Validation.** Opiszcie po kolei:

1. Model zapisuje pozycje co 5 minut, tak jak AIS, i z obu źródeł liczy się te same wskaźniki tym samym kodem.
2. Wskaźnik jest zgodny, gdy różnica mieści się w dwóch błędach standardowych albo w tolerancji: 15 % dla większości
   liczebności, 10 % dla czasów, 25 % dla liczebności barek.
3. Wynik podajcie w rozbiciu. Sama liczba „126 ze 135” zawiera wskaźniki, do których model dopasowano:

   | Rodzaj wskaźnika | Dni kalibracji (26.10–12.11.2026) | Dni odłożone (13–15.11.2026) |
   |---|---|---|
   | **Wynikowe** (nic nie było do nich dopasowane) | **79 z 85** | **63 z 79** |
   | Kalibrowane | 36 z 39 | 31 z 38 |
   | Wejściowe | 11 z 11 | 2 z 4 |
   | Razem | 126 ze 135 | 96 ze 121 |

   Najmocniejsze zdanie artykułu: **79 z 85 wskaźników wynikowych (93 %) zgadza się z AIS**.
4. Napiszcie, co się nie zgadza (model wobec AIS). W dniach kalibracji: mediana przejścia barek przez śluzę Hansweert
   (0,74 h wobec 0,60 h) i statki morskie w ruchu w dokach (3,26 wobec 2,76). W dniach odłożonych, z których dwa to
   weekend: barki w śluzach Zandvliet–Berendrecht (71 wobec 53 dziennie) i zbiornikowce na kotwicy (12,0 wobec 6,2).
5. Źródła niezależne od AIS: liczba zawinięć statków morskich (38,2 dziennie w modelu, 38,1 według portu) oraz zużycie
   paliwa wobec EU MRV (mediana 1,03 dla 851 statków w 2025 r.).

**Rozdział 6, Application.** Jedna tabela z czterema wierszami: łączne czekanie ×1,0 i ×1,5, paliwo ×1,0 i ×1,5
(wartości w [docs/MODEL.md §21](docs/MODEL.md)). Nie opisujcie algorytmów szczegółowo. Wystarczy powiedzieć, że strategie
wpina się przez wspólny interfejs, a reszta modelu się nie zmienia.

### 3.3 Co pokazać w artykule

| Nr | Rysunek lub tabela | Po co | Stan |
|---|---|---|---|
| Rys. 1 | Mapa obszaru z siatką i powiększeniem doków, kolor = głębokość | Pokazuje skalę i zmianę typu siatki | Do zrobienia z grafu; podobny na slajdzie 4 |
| Rys. 2 | Schemat: dane → środowisko → agenci → wyniki | Zastępuje stronę opisu | Do zrobienia |
| Rys. 3 | Ten sam odcinek rzeki przy niskiej i wysokiej wodzie, z komórkami dostępnymi dla zanurzenia np. 14 m | Najlepiej tłumaczy model zależny od czasu | Do zrobienia |
| Rys. 4 | Ruch wzdłuż rzeki: model i AIS według kilometra | Walidacja na jednym obrazku | Jest na slajdzie 6, wymaga wersji angielskiej |
| Tab. 1 | Grupy danych: źródło, rozdzielczość, zastosowanie | Integracja danych | Skrócić z §2 |
| Tab. 2 | Walidacja według rodzaju wskaźnika | Główny wynik | Gotowa powyżej |
| Tab. 3 | Strategie wobec S0 | Zastosowanie | Skrócić z §21 |

Cztery rysunki i trzy tabele to górna granica na 8 stron. Jeśli zabraknie miejsca, usuńcie rys. 2.

### 3.4 Wystąpienie: 10 minut

| Slajd | Czas | Co pokazać | Co powiedzieć |
|---|---|---|---|
| 1. Tytuł | 0:20 | Migawka symulacji | Kto i o czym |
| 2. Problem | 1:00 | Trasa od morza do doków | Port leży daleko od morza, a po drodze są pływ, piloci i śluzy |
| 3. Dane | 1:00 | Grupy danych i mapa | 17 zbiorów, różne układy i rozdzielczości, jeden graf |
| 4. Siatka | 1:15 | Rys. 1 | Dlaczego siatka na rzece biegnie wzdłuż toru |
| 5. Woda | 1:15 | Rys. 3 | To samo miejsce raz jest przejezdne, a raz nie |
| 6. Agenci | 1:00 | Schemat rejsu statku | Statek rezerwuje pilota, śluzę i nabrzeże |
| 7. Film | 1:00 | 40–50 s nagrania | Niebieskie płyną, czerwone czekają, zielone stoją |
| 8. Walidacja | 1:45 | Rys. 4 i tabela 2 | 79 z 85 wskaźników, do których niczego nie dopasowano |
| 9. Zastosowanie | 0:50 | Tabela 3 | Ten sam ruch, cztery strategie |
| 10. Wnioski | 0:35 | Trzy zdania | Co działa, czego brakuje, co dalej |

Miejcie w zapasie slajd z listą niezgodności i slajd z ograniczeniami.

### 3.5 Szkic abstraktu

> Traffic in a tidal port depends on water depth, tide, pilots, locks and berths at the same time, yet these elements
> are usually modelled separately. This paper presents an agent-based geospatial simulation of all shipping between the
> North Sea and the docks of Antwerp. Seventeen datasets, including bathymetry, tide gauges, weather records, berth
> registers, port regulations and Automatic Identification System (AIS) data, are integrated into a navigation graph of
> about 69,000 nodes. Whether a ship can pass a node is evaluated in time from charted depth, tide, storm surge and the
> ship's draught. Ships move in five-minute steps and compete for pilots, tugs, locks and quays. The model is validated
> by measuring simulated tracks in the same way as AIS tracks. On the calibration period, 126 of 135 indicators agree
> with the observations, including 79 of 85 to which no parameter was fitted; on three held-out days, 96 of 121 agree.
> As an application, four vessel traffic management strategies are compared under identical traffic and weather. With
> traffic increased by half, three of them significantly reduce total waiting time, by about 4.5%, and all four reduce
> fuel consumption, by 2.4–4.9%. The results show that openly available spatial data can support a port-wide simulation
> that is realistic enough to compare management decisions before they are tried in practice.

**Słowa kluczowe:** agent-based simulation, geospatial modelling, AIS data, port of Antwerp, decision support

Słowa „openly available” zostawcie tylko wtedy, gdy potwierdzicie, że każdy zbiór jest publiczny (patrz [punkt 6](#6-do-zrobienia-przed-zgłoszeniem)).

### 3.6 Trudne pytania

| Pytanie | Odpowiedź |
|---|---|
| Dlaczego tylko trzy dni odłożone? | Zapis AIS obejmował wtedy ok. 3 tygodnie. Trzy dni sprawdzają, czy kalibracja się trzyma, i nie są osobnym wynikiem. Dłuższy zapis jest następnym krokiem |
| Czy zgodność nie wynika z kalibracji? | Dlatego rozdzielamy wskaźniki. Do 85 wynikowych nic nie dopasowano, a 79 się zgadza |
| Czy bazowy VTS odpowiada prawdziwemu? | Jest prostszy: kto pierwszy, ten lepszy, z pięcioma sprawdzeniami. Zyski strategii są więc górnym oszacowaniem |
| Czy wynik ×1,5 jest wiarygodny? | Leży poza zakresem kalibracji. Pokazuje kierunek, nie prognozę |
| Dlaczego krok 5 minut? | Tyle wynosi odstęp między odczytami AIS. Krótsze czynności są liczone zegarami w minutach |
| Czy model da się przenieść do innego portu? | Metodę tak. Dane, przepisy i kalibrację trzeba przygotować od nowa |

## 4. Wariant B: sekcja 18, paliwo i emisje

### 4.1 Tytuł, podtematy i teza

**Tytuł:** *Reducing Ship Fuel Use and Exhaust Emissions through Vessel Traffic Management: A Simulation Study of the
Port of Antwerp*

**Podtematy sekcji:**

- *Greenhouse Gas Reduction Technologies and Strategies*: główne dopasowanie,
- *Air Pollution Monitoring and Control Technologies*: inwentaryzacja CO₂, NOₓ, SOₓ i PM₁₀ dla każdego statku,
- *Role of Policy and Regulation in Air Quality Improvement*: rola VTS i systemu EU ETS.

**Teza:** porady VTS, kiedy ruszyć i jak szybko płynąć, zmniejszają emisje bez przebudowy portu i bez zmian na
statkach. Skuteczne są porady o prędkości. Sama zmiana kolejności statków prawie nic nie daje.

Piszcie o **emisjach**, nie o jakości powietrza. Model nie liczy rozprzestrzeniania się ani stężeń zanieczyszczeń.

### 4.2 Główne liczby

Różnica względem bazowej kolejki (S0): średnia z 6 par przebiegów po 60 dni, w tym 15 dni rozbiegu.

**Dzisiejszy ruch (×1,0)**

| | S0, t/dobę | S1 proste reguły | S2 plan rejsu | S3 teoria gier | S4 algorytm genetyczny |
|---|---|---|---|---|---|
| Paliwo | 1 459 | −0,5 % | −0,7 % | **−3,0 %** | **−3,1 %** |
| CO₂ | 4 672 | −0,5 % | −0,7 % | **−3,0 %** | **−3,1 %** |
| NOₓ | 55,4 | −0,7 % | −0,9 % | **−5,7 %** | **−5,8 %** |
| SOₓ | 2,58 | −0,2 % (n.i.) | −0,4 % | **−2,8 %** | **−2,8 %** |
| PM₁₀ | 1,16 | −0,8 % | −0,9 % | **−4,5 %** | **−4,6 %** |

**Ruch większy o połowę (×1,5)**

| | S0, t/dobę | S1 | S2 | S3 | S4 |
|---|---|---|---|---|---|
| Paliwo i CO₂ | 2 252 i 7 213 | −2,4 % i −2,4 % | −2,5 % i −2,5 % | **−4,9 % i −4,9 %** | **−4,7 % i −4,7 %** |
| NOₓ | 85,2 | −3,3 % | −3,6 % | **−8,1 %** | **−8,0 %** |
| SOₓ | 3,99 | −2,0 % | −2,0 % | **−4,8 %** | **−4,5 %** |
| PM₁₀ | 1,79 | −3,2 % | −3,5 % | **−6,8 %** | **−6,6 %** |

n.i. = nieistotne; wszystkie pozostałe różnice są istotne (95 % przedział nie zawiera zera).

Tygodniowo przy dzisiejszym ruchu S3 i S4 dają ok. 310 t mniej paliwa, ok. 1 000 t mniej CO₂ i ok. 22 t mniej NOₓ.

**NOₓ spada prawie dwa razy mocniej niż paliwo i tego wyniku nie ma w prezentacji.** Oszczędność pochodzi z silników
głównych w czasie rejsu, a te emitują najwięcej NOₓ na tonę paliwa. Duża część paliwa spalanego przy nabrzeżu idzie
natomiast do kotłów, którym model nie przypisuje NOₓ. Dla sekcji o jakości powietrza to może być najciekawszy wynik,
ale drugą część wyjaśnienia trzeba podać jako założenie modelu.

### 4.3 Skąd bierze się oszczędność

**Według czynności** (×1,0, po rozbiegu):

| Czynność | Udział w paliwie S0 | Zmiana w S3 |
|---|---|---|
| Rejs | 47 % | **−6,8 %** |
| Postój przy nabrzeżu | 41 % | bez istotnej zmiany |
| Czekanie | 6 % | bez istotnej zmiany |
| Manewry | 6 % | bez istotnej zmiany |

**Według klasy statku** (S3, ×1,0):

| Klasa | Paliwo S0, t/dobę | Zmiana, t/dobę | Zmiana, % |
|---|---|---|---|
| Kontenerowce | 444 | −27,3 | −6,1 % |
| Masowce i drobnica | 250 | −5,7 | −2,3 % |
| Zbiornikowce | 609 | −4,0 | −0,7 % |
| Barki towarowe | 78 | −3,6 | −4,6 % |
| Barki zbiornikowe | 62 | −4,0 | −6,4 % |

Wnioski do tekstu:

- Kontenerowce dają ok. 60 % całej oszczędności paliwa i ok. 70 % oszczędności NOₓ.
- Oszczędność bierze się z wolniejszego rejsu, a nie z krótszego czekania. Nie piszcie, że emisje spadły dzięki
  krótszym kolejkom.
- Ok. 41 % paliwa statki spalają przy nabrzeżu. Zarządzanie ruchem tego nie zmieni, więc naturalnym uzupełnieniem jest
  zasilanie z lądu.

### 4.4 Co napisać

Plan na 8 stron.

| Rozdział | Strony | Treść | Źródło |
|---|---|---|---|
| Tytuł, abstrakt, słowa kluczowe | 0,5 | Z punktu [4.7](#47-szkic-abstraktu) | |
| 1. Introduction | 0,75 | Emisje żeglugi w portach, „pośpiech, żeby czekać”, Just-In-Time, EU ETS. Pytanie: ile da samo zarządzanie ruchem | Slajd 9, IMO GreenVoyage2050 |
| 2. Simulation model | 1 | Obszar, agenci, dane i najważniejszy wynik walidacji | §1, §19 |
| 3. Fuel and emission model | 1,5 | Wzory, czynniki emisji, założenia | §17.1 |
| 4. Management strategies | 1 | S0 w jednym akapicie, S1 i S2 krótko, S3 i S4 dokładniej | [Strategie](docs/strategies/port_management_strategies.md) |
| 5. Results | 1,75 | Emisje, rozbicie na czynności i klasy, koszt w punktualności, wrażliwość | 4.2, 4.3, 4.6 |
| 6. Discussion | 1 | Ograniczenia, wdrożenie, kto zyskuje | 4.8 |
| 7. Conclusions, References | 0,5 | Trzy wnioski, 10–15 pozycji | |

**Rozdział 3, Fuel and emission model.** Napiszcie:

- **Moc silnika głównego** statków morskich rośnie z sześcianem prędkości względem wody (wzór admiralicji, IMO 2020), a
  moc silników pomocniczych i kotłów bierze się z tabel IMO według typu, wielkości i fazy rejsu.
- **Barki** mają osobną metodę oporu dla płytkiej i wąskiej wody (Bolt 2003) oraz holenderskie czynniki EMS.
- **Przeliczniki statków morskich:** CO₂ = 3,206 × paliwo; SOₓ z zawartości siarki 0,10 % (obszar ECA); NOₓ i PM₁₀
  z czynników EMEP/EEA.
- **Sprawdzenie:**

  | Porównanie | Model / odniesienie |
  |---|---|
  | Paliwo na godzinę na morzu wobec EU MRV 2025, 851 statków, dane spoza kalibracji | mediana 1,03 |
  | Paliwo w obszarze wobec tej samej metody na śladach AIS | 0,98 (trzy przebiegi), 1,05 (jeden dłuższy) |
  | NOₓ w obszarze, ta sama metoda | 1,14–1,15 |
  | PM₁₀ w obszarze, ta sama metoda | 1,10–1,11 |

  NOₓ, SOₓ i PM₁₀ nie były sprawdzone na pomiarach. Trzeba to napisać wprost.

**Rozdział 4, Management strategies.** Dla S3 i S4 opiszcie:

- Co 15 minut VTS wybiera dla statku start (teraz, za 15 lub za 45 min) i prędkość (100, 85 lub 70 %). Barki wybierają
  tylko prędkość.
- **S3** szuka równowagi gry, w której koszt statku to jego paliwo i czas oraz połowa opóźnienia, które sprawia innym.
- **S4** szuka algorytmem genetycznym planu najtańszego dla całego portu, dla trzech wersji przyszłości.
- S3 daje praktycznie ten sam wynik co S4 przy dużo mniejszym koszcie obliczeń.

**Rozdział 5, Results.** Pokażcie też koszt. Względem S1 strategie S3 i S4 mają przy dzisiejszym ruchu ok. 2 punkty
procentowe więcej kontenerowców spóźnionych o ponad 2 h. Bez tej informacji recenzent sam zapyta, czy oszczędność nie
jest po prostu opóźnieniem.

### 4.5 Co pokazać w artykule i na slajdach

| Nr | Rysunek lub tabela | Po co | Stan |
|---|---|---|---|
| Rys. 1 | Mapa obszaru z emisją CO₂ lub NOₓ na komórkę w S0 | Pokazuje, gdzie powstają emisje | Do zrobienia |
| Rys. 2 | Prędkość w czasie: rejs z czekaniem i rejs Just-In-Time | Tłumaczy mechanizm w kilka sekund | Jest na slajdzie 9, wymaga wersji angielskiej |
| Rys. 3 | Słupki: zmiana CO₂, NOₓ, SOₓ, PM₁₀ dla S1–S4 z przedziałami 95 % | Główny wynik | Do zrobienia, dane z 4.2 |
| Rys. 4 | Oszczędność według klasy i czynności | Skąd bierze się efekt | Do zrobienia, dane z 4.3 |
| Tab. 1 | Metoda i źródło czynników dla statków morskich i barek | Powtarzalność | Skrócić z §17.1 |
| Tab. 2 | Sprawdzenie modelu paliwa | Wiarygodność | Gotowa w 4.4 |
| Tab. 3 | Wyniki ×1,0 i ×1,5 razem ze spóźnieniami i analizą wrażliwości | Korzyść i koszt obok siebie | Wymaga uzupełnienia |

**Wystąpienie, 10 minut:**

| Slajd | Czas | Co pokazać |
|---|---|---|
| 1. Tytuł | 0:20 | Migawka symulacji |
| 2. Problem | 1:00 | Statek śpieszy się do kolejki (rys. 2) |
| 3. Model portu | 1:00 | Mapa i jedno zdanie o walidacji |
| 4. Jak liczymy emisje | 1:15 | Prędkość → moc → paliwo → spaliny; zgodność z EU MRV |
| 5. Gdzie powstają emisje | 1:00 | Rys. 1 i podział: 47 % rejs, 41 % nabrzeże |
| 6. Strategie | 1:15 | S1 i S2 jednym zdaniem, S3 i S4 schematem |
| 7. Wynik | 1:30 | Rys. 3: paliwo −3 %, NOₓ −6 % |
| 8. Skąd oszczędność i jaki koszt | 1:15 | Rys. 4 i spóźnienia kontenerowców |
| 9. Ograniczenia | 0:50 | Prędkość kontenerowców, prosty bazowy VTS |
| 10. Wnioski | 0:35 | Trzy zdania |

### 4.6 Główne zastrzeżenie: prędkość kontenerowców

Kontenerowce w modelu płyną szybciej niż w AIS: na rzece mediana 14,6 wobec 12,3 węzła, na morzu 14,1 wobec 12,6. Ich
paliwo jest przez to o 30–37 % za wysokie. S3 i S4 zwalniają właśnie te statki, więc **część oszczędności może być
odrabianiem błędu modelu**. Plan strategii przewidział ten problem i zaleca podawać wynik także bez rejsu
kontenerowców ([port_management_strategies.md](docs/strategies/port_management_strategies.md), P5):

| Zmiana paliwa względem S0 | S3, ×1,0 | S4, ×1,0 | S3, ×1,5 | S4, ×1,5 |
|---|---|---|---|---|
| Całość | −3,0 % | −3,1 % | −4,9 % | −4,7 % |
| Bez rejsu kontenerowców | −1,2 % | −1,2 % | −3,1 % | −2,7 % |

W drugim wierszu rejs kontenerowców jest odjęty zarówno od oszczędności, jak i od zużycia S0.

Podajcie oba wiersze, a 3 % nazwijcie górnym oszacowaniem. Dodatkowo warto policzyć:

- paliwo kontenerowców po przeskalowaniu ich prędkości do mediany z AIS, tylko w rachunku paliwa, bez zmiany ruchu,
- wynik przy wykładniku prędkości 2,5 i 3,5 zamiast 3 (P3 w planie strategii).

Druga luka: model nie liczy paliwa statków, które zwalniają na morzu przed wejściem do obszaru (P4). Sprawdźcie, czy
w S3 i S4 ten czas jest dłuższy niż w S0.

### 4.7 Szkic abstraktu

> Ships often sail at full speed to a port only to wait there, which increases fuel use and exhaust emissions. This
> paper estimates how much of these emissions can be avoided by vessel traffic management alone, without changes to
> ships or port infrastructure. An agent-based simulation of the Port of Antwerp and its approaches, validated against
> Automatic Identification System (AIS) data, is coupled with an activity-based emission model for sea-going ships and
> inland craft. The modelled fuel use at sea agrees with EU MRV reports of 851 ships, with a median ratio of 1.03. Four
> management strategies are compared with first-come-first-served clearance under identical traffic and weather. At
> present traffic, simple look-ahead rules reduce fuel use by less than 1%. Strategies that advise ships when to start
> and how fast to sail, based on game theory or a genetic algorithm, reduce fuel use and CO₂ by about 3%, or about
> 1,000 tonnes of CO₂ per week, and NOₓ by almost 6%. The savings come from slower sailing, mostly of container ships,
> whose speed the model overestimates; without their sailing the fuel reduction is 1.2%, so 3% is an upper estimate.
> About 41% of fuel is burnt at berth and is not affected, which shows that traffic management should be combined with
> measures such as shore power.

**Słowa kluczowe:** ship emissions, vessel traffic management, just-in-time arrival, port of Antwerp, agent-based
simulation

### 4.8 Trudne pytania

| Pytanie | Odpowiedź |
|---|---|
| Czy oszczędność nie wynika z błędu prędkości kontenerowców? | Częściowo może. Bez ich rejsu zostaje 1,2 % przy dzisiejszym ruchu i ok. 3 % przy ×1,5 |
| Jak to wpływa na jakość powietrza w mieście? | Nie wiemy. Liczymy emisje, nie stężenia. Następnym krokiem byłby model dyspersji |
| Czy statki posłuchają porad? | Opiszcie to jako założenie. Realny efekt będzie mniejszy, jeśli część kapitanów nie posłucha |
| Czy zwolnienie nie powoduje spóźnień? | Względem S1 jest ok. 2 punkty procentowe więcej kontenerowców spóźnionych o ponad 2 h |
| Skąd czynniki emisji? | Z IMO 2020, EMEP/EEA 2023 i EMS 2018. Każdy statek ma średni silnik swojego typu i wielkości |
| A LNG, skrubery i zasilanie z lądu? | Pominięte. W danych EU MRV 5 % dopasowanych statków używa LNG |
| Kto na tym zyskuje? | Armatorzy: ok. 21 mln USD rocznie przy dzisiejszym ruchu i cenach z przełomu listopada i grudnia 2026. To również górne oszacowanie |

## 5. Zasady wspólne dla obu wariantów

**Tak piszcie:**

- Zawsze podawajcie poziom ruchu: ×1,0 czy ×1,5. Przy ×1,5 pilotów jest tylu co dziś.
- Przy różnicach podawajcie przedział 95 % i liczbę przebiegów (6 par).
- Mówcie „w modelu” i „górne oszacowanie”, bo bazowy VTS jest prostszy od prawdziwego.
- Przypiszcie wynik do właściwego przebiegu. 126 ze 135 i 96 ze 121 to walidacja `0031_stay-week`. Strategie liczono na
  późniejszym kodzie, sprawdzonym jednym przebiegiem: 117 ze 133 i 78 ze 121. Ta sama próba starszego kodu dała 118 i 79,
  więc wynik się nie pogorszył.

**Tego nie piszcie:**

- że strategie skracają czekanie przy dzisiejszym ruchu, bo tylko w S2 różnica jest istotna i wynosi 2 %,
- że strategie przyspieszają powrót portu do normy po zakłóceniu, bo żadna tego nie robi,
- że model poprawia jakość powietrza lub przewiduje stężenia,
- że wynik obowiązuje w innych portach.

**Literatura, od której zacząć:**

- IMO (2020), *Fourth IMO GHG Study 2020*.
- EMEP/EEA (2023), *Air Pollutant Emission Inventory Guidebook*, rozdział 1.A.3.d.
- IMO GreenVoyage2050 (2022), *Just In Time Arrival: emissions reduction potential in global container shipping*.
- Bolt (2003), zużycie energii statków śródlądowych.
- Grgičević i Coates (2026), *PULSE: guidance games for maritime traffic management*, J. Mar. Sci. Technol. 31.
- Grgičević (2024), *Multi-Agent Maritime Traffic Simulator*, Model. Identif. Control 45(4).
- Praetorius, Hollnagel i Dahlman (2015), *Modelling VTS to understand resilience*, Reliab. Eng. Syst. Saf. 141.

Wariant A potrzebuje jeszcze 3–5 pozycji o wykorzystaniu AIS i symulacji portów. Nie ma ich w repozytorium.

## 6. Do zrobienia przed zgłoszeniem

**Najpierw:**

- [ ] Wybrać wariant i autora, który wystąpi na miejscu.
- [ ] Zapytać opiekuna koła o renomę SGEM, punktację, aktualne indeksowanie (Scopus, Web of Science) i finansowanie.
- [ ] Śledzić [terminy na stronie SGEM](https://www.sgem.org/dates-deadlines/dates-deadlines-1).
- [ ] Sprawdzić warunki użycia danych w publikacji: aisstream.io, rozkłady kontenerowców, dane portu, Rijkswaterstaat, KNMI.

**Wariant A:**

- [ ] Ustalić liczbę punktów siatki: prezentacja podaje 69 452, a MODEL.md „około 67 000”.
- [ ] Przygotować rys. 1–3 i angielską wersję rys. 4.
- [ ] Jeśli jest nowszy zapis AIS, powtórzyć walidację na pełnych tygodniach. To najbardziej wzmocniłoby artykuł.

**Wariant B:**

- [ ] Policzyć analizę wrażliwości z punktu 4.6.
- [ ] Zapisać skrypt liczący tabele z 4.2, 4.3 i 4.6. Policzono je jednorazowo z plików `replications.csv` i
      `summary.json` w `results/replications/it2-x1.0-S*` oraz `it2-x1.5-S*`, tą samą metodą co
      [it2_analysis.py](results/analysis/it2_analysis.py).
- [ ] Przygotować rys. 1, 3 i 4.
