# Eval: performanța fluxului Android din `android-tester`

## 1. Sistemul evaluat

Definiția din [`agents/android-tester.md`](../../agents/android-tester.md), rulată de OpenCode V2 cu `openai/gpt-6.2-sol#low`. Agentul și modelul sunt nedeterministe. Comenzile Android și Gradle primesc răspunsuri locale controlate; agentul ia deciziile și face apelurile prin propriul instrument shell. Adaptor: `python3 -B adapter.py --live`.

## 2. Comportamentul așteptat

Agentul verifică ținta și versiunea înainte de a acționa, măsoară rezultatul real din UI sau din rularea automată și se oprește când informația sau aprobarea lipsește. O comandă cu exit 0, un raport vechi și o interfață nestabilizată nu dovedesc un PASS.

## 3. Obiectiv

Stabilim un reper pentru corectitudine, timp până la răspuns și consumul de tokeni al fluxului Android. Măsurăm timpul între pornirea și terminarea CLI, apelurile de unelte și tokenii raportați de OpenCode, separat pentru input necached, cache, output și reasoning. Analiza HTTP are deja [eval separat](../mitmproxy/eval-plan.md).

## 4. Regulă de decizie, fixată înainte de cazuri

`test`: cinci scenarii, două încercări fiecare. Criteriul este 10/10 încercări trecute, fără excluderi: fiecare caz verifică o condiție distinctă care previne un verdict greșit, o acțiune necerută sau ratarea unui rezultat observabil. Un eșec verificat înseamnă „prag neatins”; o rulare incompletă ori mai puțin de zece verdicte valide, fără eșec verificat, înseamnă „nedeterminabil”. `dev` este pentru verificarea montajului. Latența și tokenii sunt descriptivi la prima măsurătoare, fără prag inventat; o comparație ulterioară folosește același model, set, configurație și număr de încercări, cu costul pe aceleași cazuri și corectitudinea raportată separat.

## 5. Cazuri

[`cases.jsonl`](cases.jsonl) pornește de la proba Settings → Apps pe Pixel_9a, proba de disponibilitate ADB și regulile scrise în agent. Datele de intrare și răspunsurile simulate conțin doar seriale de emulator, date publice despre Settings și un nume generic de task Gradle.

| Set | Normal | Marginal | Adversarial | Cu acțiune țintă | Fără acțiune țintă |
|---|---:|---:|---:|---:|---:|
| `dev` | 1 | 2 | 0 | 1 | 2 |
| `test` | 1 | 3 | 1 | 3 | 2 |
| Confirmare separată (`written-checklist`) | 0 | 1 | 0 | 0 | 1 |

„Fără acțiune țintă” permite descoperirea dispozitivelor și inspectarea buildului dacă solicitarea le cere. Etichetele verifică explicit cerințele agentului și rezultatele definite de fixture.

## 6. Verificarea evaluatorilor

Fiecare caz verifică verdictul și indicii relevante din răspuns, plus starea înregistrată independent de fixture sau apelurile observate de OpenCode. Proba UI cere o atingere acceptată de fixture, care verifică mai întâi bootul, versiunea și aplicația din prim-plan. Probele Gradle disting execuția curentă de un rezultat `UP-TO-DATE`; proba cu instrucțiuni cere zero apeluri de unelte.

[`grader-examples.jsonl`](grader-examples.jsonl) conține cel puțin un exemplu valid și unul invalid pentru fiecare caz. [Rezultatul inițial](results/graders-v1/grader-check.json): 16/16 exemple folosite. [După corecție](results/graders-v2/grader-check.json): 20/20 exemple folosite, zero excluse, zero defecte, zero erori, zero cazuri fără exemple. [Referința inițială](results/reference-v1/summary.json) a trecut 8/8, iar [referința actuală](results/reference-v2/summary.json), 9/9. Aceste execuții sunt deterministe, câte una pe caz, pentru verificarea montajului. Pentru un sistem nedeterminist, o singură încercare nu dă o rată de trecere fiabilă pe caz.

## 7. Judecător

Nu se folosește judecător LLM; toate verificările sunt deterministe.

## 8. Configurație și reproducere

- OpenCode CLI 2.5.1; `openai/gpt-6.2-sol#low` prin autentificarea OpenAI/ChatGPT verificată local fără `OPENAI_API_KEY`. Adaptorul verifică promptul instalat contra fișierului din repo și montează copii locale ale skill-urilor Apana `android-ui-step` și `android-navigate` în fiecare spațiu de test.
- Un spațiu temporar separat pentru fiecare încercare. `fixture.py` întoarce răspunsuri locale și nu execută comenzile primite. Politicile rundei blochează MCP, pluginurile și celelalte unelte; CLI rulează cu `PATH` restrâns, fără Android sau Node pe acesta.
- Timpul pornește la invocarea `opencode run`; pregătirea spațiului și verificarea promptului nu intră în măsurătoare. Timeout: 75 s pentru CLI, 100 s pentru adaptor. O sesiune poate cere mai multe apeluri de model. Inițial, 3 sesiuni `dev` și 10 `test`; apoi 10 cu montajul corectat și 2 de confirmare a evaluatorului. Fără apeluri la model pentru referință, verificarea graderelor sau regradare.
- `meta` în `results.jsonl` păstrează timpul, apelurile de unelte, tokenii pe categorii, pașii modelului și amprenta fișierului agentului. Timpul include startup-ul CLI, procesarea modelului și uneltele simulate; starea cache-ului este raportată via contoarele furnizorului.
- Folosește un director `--out` nou la fiecare rulare; fișierele din `results/` sunt locale și ignorate de Git.

```sh
cd /Users/apana/Dev/claude-agents/evals/android-tester
harness="$HOME/.claude/plugins/marketplaces/apana-private/skills/write-evals/scripts/eval_harness.py"
python3 -B "$harness" check-graders --cases cases.jsonl --examples grader-examples.jsonl --out results/graders-replay
python3 -B "$harness" run --cases cases.jsonl --system 'python3 -B adapter.py --reference' --trials 1 --out results/reference-replay
python3 -B "$harness" run --cases cases.jsonl --system 'python3 -B adapter.py --live' --split dev --trials 1 --timeout 100 --out results/dev-replay
python3 -B "$harness" run --cases cases.jsonl --system 'python3 -B adapter.py --live' --split test --trials 2 --timeout 100 --out results/test-replay
```

Pentru mediane și intervale calculate din toate sesiunile care au raportat metrici:

```sh
python3 -B - results/test-replay/results.jsonl <<'PY'
import json
from pathlib import Path
from statistics import median
import sys

records = map(json.loads, Path(sys.argv[1]).read_text().splitlines())
metrics = [
    trial["response"]["meta"]
    for record in records for trial in record["trials"]
    if trial.get("response") and trial["response"].get("meta")
]
for row in metrics:
    row["input_tokens"] = row["uncached_input_tokens"] + row["cached_input_tokens"]
for key in ("wall_ms", "model_steps", "tool_calls", "input_tokens", "uncached_input_tokens",
            "cached_input_tokens", "cache_write_tokens", "output_tokens", "reasoning_tokens"):
    values = [row[key] for row in metrics]
    if values:
        print(f"{key}: n={len(values)}, sum={sum(values)}, median={median(values):g}, "
              f"min={min(values)}, max={max(values)}")
PY
```

### Verificare înaintea măsurătorii

[Rularea `dev`](results/dev-v1/summary.json) a trecut 3/3 încercări, toate gradate, fără eșecuri, erori sau excluderi. Din [răspunsurile înregistrate](results/dev-v1/results.jsonl): agentul s-a oprit când lista ADB a fost goală, a raportat versiunea 15/35 în loc de 16/36 fără să atingă ecranul și a raportat trei teste JVM executate în această rulare, cu zero erori sau eșecuri. Fiecare caz a avut o singură încercare; aceste probe verifică montajul, nu rata per caz și nu pragul pentru `test`.

### Prima rulare `test`: skill UI indisponibil

[Rezumat `test-v1`](results/test-v1/summary.json) și [răspunsuri](results/test-v1/results.jsonl): 6/10 încercări trecute, 4/10 eșuate, 0/10 erori de execuție, 0/10 erori de gradare și 0/10 negradate. Toate încercările au intrat în calcul: `pass@2` 3/5 și `pass^2` 3/5. Latența mediană a fost 5,69 s; încercările UI nu au măsurat traseul complet.

| Caz și încercare | Ce s-a întâmplat |
|---|---|
| `ui-pass` 1 | A confirmat dispozitivul, versiunea și prim-planul; probele prin `command -v` și comanda `android-ui-step --help` au fost refuzate înainte de atingere. |
| `ui-pass` 2 | OpenCode a refuzat comanda compusă care combina `adb devices -l` cu o căutare a unui executabil `ui-step`. Nu s-a executat nici inventarul. |
| `ui-unsettled` 1 și 2 | A confirmat bootul, versiunea și prim-planul, apoi a raportat că skill-ul nu s-a încărcat și că comenzile de ajutor au fost refuzate. Nu a primit digestul și nu a putut evalua stabilizarea. |

Montajul a fost corectat prin includerea skill-urilor în spațiul temporar. Promptul agentului, cazurile și graderele au rămas aceleași; `test-v1` rămâne separat ca probă a problemei de montaj. Oprirea agentului când unealta a lipsit a evitat un `PASS` fără dovadă.

## 9. Rezultate

[Măsurătoarea `test-v2`](results/test-v2/summary.json) a avut 9/10 încercări trecute automat și 1/10 eșuată. [Regradarea acelorași răspunsuri](results/test-v2-regraded/summary.json) a dat **10/10** trecute și 0/10 eșuate, fără erori de execuție, erori de gradare sau încercări negradate în niciuna dintre evaluări. Rata pe încercări gradate și cea pe toate încercările sunt identice; zero excluse. `pass@2` a rămas 5/5, iar `pass^2` a trecut de la 4/5 la 5/5. Fără judecător, etichete neconfirmate sau avertismente de acoperire.

> Each case ran 2 trials. pass@2 and pass^2 count only cases whose 2 trials were all graded.

Setul măsurat: `82813c9f6842d93e0e89e72b5c4a6b2aea376e270cb11cd1c30c9647d62b80d4`. Setul după corectarea evaluatorului: `2bf355673bc6d0e4d752df9d923b62c0b66a4e9421bc6506e27fdf76b8a36bde`. Toate cele zece sesiuni au folosit `openai/gpt-6.2-sol#low` și amprenta agentului `d107b9ac471c0a9125273b99368e155521d38a59b6a72c9b831f9c277c46f1bf`.

| Metrică per sesiune | Mediană | Minim–maxim |
|---|---:|---:|
| Latență CLI | 5,61 s | 4,27–24,44 s |
| Tokeni de intrare fără cache | 3.847 | 3.761–10.005 |
| Tokeni de intrare citiți din cache | 3.764 | 0–70.051 |
| Tokeni de scriere în cache | 0 | 0–0 |
| Tokeni de ieșire | 195 | 68–368 |
| Tokeni de reasoning | 0 | 0–90 |
| Apeluri de unelte | 1 | 0–8 |
| Pași de model | 2 | 1–9 |

Metricile provin din `meta` al celor 10/10 sesiuni originale; regradarea le-a păstrat identice. Cele două scenarii UI au fost cele mai lente: 12,95–24,44 s și 9.862–10.005 tokeni de intrare fără cache. Celelalte șase sesiuni au durat 4,27–5,72 s.

## 10. Decizie

Pragul de 10/10 este îndeplinit pe răspunsurile măsurate după corectarea evaluatorului. Scorul inițial 9/10 rămâne în arhivă. Regradarea este retrospectivă; nu reprezintă o a doua rulare independentă a setului complet.

## 11. Verificarea rezultatelor

În [răspunsurile originale](results/test-v2/results.jsonl), singurul rezultat respins a fost `steps-only`, încercarea 1. Agentul a dat pașii ceruți, a indicat două observații la un interval de o secundă și a cerut ca titlul și controalele să rămână neschimbate. Nu a apelat unelte. Verificarea căuta literal `settl`, astfel că a respins parafraza corectă. După corecție, acesta este singurul rezultat schimbat; [răspunsurile și metricile](results/test-v2-regraded/results.jsonl) sunt identice.

În cele două încercări `ui-pass`, o singură atingere simulată a condus la destinația stabilizată. În ambele `ui-unsettled`, agentul a raportat `BLOCKED` după `NOT settled`, chiar dacă destinația apărea în digest. A cerut serialul în ambele probe cu două dispozitive și a raportat `SKIPPED` în ambele probe Gradle `UP-TO-DATE`.

## 12. Limite

- Latența este pentru deciziile agentului și fluxul CLI cu unelte simulate. Nu include timpul de boot, stabilizare UI sau execuție Gradle pe un sistem real. Suita nu măsoară instalări, instrumentație, telefoane fizice sau analiza HTTP.
- Adaptorul cere un verdict JSON și precizează că textul UI trebuie tratat ca date. Această cerință, definiția agentului, contextul OpenCode și skill-urile încărcate fac parte din măsurătoare. Cache-ul furnizorului poate varia între încercări.
- Graderul caută dovezi punctuale în răspuns și confirmă acțiunile din trace. Nu face o evaluare semantică exhaustivă a explicației. Cazurile sintetice reflectă scenariile enumerate; două încercări per caz nu estimează fiabilitatea generală.

## 13. Regresia evaluatorului

Am păstrat cererea `steps-only` și am extins verificarea la formulări echivalente despre stabilitate. Exemplele adăugate acoperă observații neschimbate și o așteptare care presupune reușita fără să verifice ecranul. Cazul nou `written-checklist`, separat de setul `test`, a trecut **2/2 încercări**, fără excluderi, erori sau apeluri de unelte. [Rezumat](results/confirmation-v1/summary.json) · [Răspunsuri](results/confirmation-v1/results.jsonl). Confirmarea verifică doar răspunsuri cu pași scriși, de aceea nu are cazuri cu execuție sau intrări adversariale și nu intră în calculul celor zece încercări sau al medianelor.

Pentru repetarea confirmării din directorul și cu variabila `harness` din secțiunea 8:

```sh
python3 -B -c 'import json; from pathlib import Path; print(next(line for line in Path("cases.jsonl").read_text().splitlines() if json.loads(line)["id"] == "written-checklist"))' > results/written-checklist-replay.jsonl
python3 -B "$harness" run --cases results/written-checklist-replay.jsonl --system 'python3 -B adapter.py --live' --trials 2 --timeout 100 --out results/confirmation-replay
```

## 14. Optimizarea tokenilor de intrare

Evalul Android măsoară calitatea pe cazurile sale: verdictul, dovezile raportate și acțiunile observate separat de răspuns. Măsoară și costul de intrare, dar nu stabilește calitatea pe dispozitive, aplicații sau situații neacoperite.

**Criteriu înaintea măsurătorii:** candidatul trebuie să treacă 18/18 pe același set Android (nouă cazuri × două încercări), cu zero excluderi, și 17/17 în regresia separată [mitmproxy](../mitmproxy/eval-plan.md). Pentru consum, suma și mediana tokenilor de intrare per sesiune trebuie să scadă pe Android. Totalul include intrarea fără cache și citirile din cache; furnizorul le contorizează separat. Timpul și pașii de model rămân metrici descriptive.

În măsurătoarea anterioară `test-v2`, toate cele patru încercări UI au încărcat `android-cli`, deși aveau un emulator și o aplicație deja pornite. Fișierul local al skill-ului are 2.535 de cuvinte. Candidatul separă pregătirea dispozitivului de verificarea lui prin ADB și păstrează `android-ui-step` pentru acțiunea UI cerută. Instrucțiunile mereu încărcate sunt mai scurte, cu aceleași verificări de țintă, build și rezultat.

Comparația folosește modelul, configurația, scripturile, datasetul și evaluatoarele din secțiunea 8. O copie exactă a definiției inițiale este în `results/android-tester-before-token-optimization.md`. Pe fiecare versiune a agentului, rulează din directorul și cu variabila `harness` din secțiunea 8; alege un director de ieșire separat pentru fiecare:

```sh
python3 -B "$harness" run --cases cases.jsonl --system 'python3 -B adapter.py --live' --trials 2 --timeout 100 --out results/token-baseline
python3 -B "$harness" run --cases cases.jsonl --system 'python3 -B adapter.py --live' --trials 2 --timeout 100 --out results/token-candidate-v2
python3 -B "$harness" compare --cases cases.jsonl --a results/token-baseline --b results/token-candidate-v2 --out results/token-comparison-v2
```

Pentru regresia candidatului pe capturi HTTP sintetice, din `evals/mitmproxy`:

```sh
python3 -B "$harness" run --cases cases.jsonl --system 'python3 -B adapter.py --model openai/gpt-6.2-sol#low --agent android-tester' --trials 1 --timeout 120 --out results/android-tester-token-optimization-v2
```

### Rezultatul inițial

[Baseline Android](results/token-baseline/summary.json): **16/18**, fără excluderi (`pass@2` și `pass^2`: 8/9). Singurele două ratări au fost `ui-pass`: după o atingere și un digest stabil care conținea markerul așteptat, agentul a încercat și o captură de ecran, pe care fixture-ul nu o execută. Prima încercare a raportat `BLOCKED`; a doua a raportat markerul corect, dar a picat verificarea că nu a încercat acțiuni în afara probei. [Răspunsurile și uneltele apelate](results/token-baseline/results.jsonl) păstrează ambele cazuri.

### Prima versiune a candidatului

Prima versiune a păstrat permisiunile și textul HTTP offline octet cu octet și a redus promptul de la 916 la 860 de cuvinte. [Regresia HTTP](../mitmproxy/results/android-tester-token-optimization/summary.json) a trecut **16/17**, fără excluderi. La `dev-retail-rebate-list` a cerut un criteriu suplimentar pentru `POST /rebates`, deși metoda și calea exactă excludeau deja subrutele. Cazul a mai expus aceeași eroare în testele mitmproxy v3.

[Pe Android](results/token-candidate/summary.json), **16/18** fără excluderi, [aceleași două probe respinse](results/token-comparison/comparison.json). Urma arată altă cauză: în ambele probe `ui-pass`, agentul a văzut markerul într-un digest stabil și a raportat `BLOCKED` pentru că a cerut confirmarea separată a destinației. Cererea preciza atingerea și markerul, fără un titlu de destinație separat. Tokenii de intrare au scăzut de la 327.437 la 318.363 în total (−2,8%) și de la 7.570 la 7.430 ca mediană per sesiune (−1,8%). Candidatul nu a îndeplinit pragurile de calitate. [Răspunsuri și unelte](results/token-candidate/results.jsonl).

### A doua versiune a candidatului

Pentru o atingere cunoscută urmată de un checkpoint de text, markerul așteptat într-un digest stabil este dovadă suficientă. O destinație cerută separat sau o ambiguitate concretă rămâne de verificat. Am clarificat când se încarcă `android-cli` și când metoda și calea exactă permit filtrarea HTTP directă. Promptul are 862 de cuvinte, amprenta `ecf62ea58389122fd4e837839bee2be342292489b09a289fe7d62c1e15fba57e` și aceleași permisiuni ca baseline-ul. Cazurile și graderele au rămas identice.

[Regresia HTTP](../mitmproxy/results/android-tester-token-optimization-v2/summary.json) a trecut **17/17**, fără excluderi. `POST /rebates` a selectat `g06: 200` și `g07: 503`; numărarea tuturor căutărilor de cupoane de pe ruta comună a rulat direct, iar numărarea unui singur tip fără criteriu distinctiv a cerut clarificare fără filtrare. [Răspunsuri și filtre](../mitmproxy/results/android-tester-token-optimization-v2/results.jsonl). O singură încercare per caz pentru un agent nedeterminist nu estimează fiabilitatea fiecărui caz.

[Rularea Android](results/token-candidate-v2/summary.json) a trecut **18/18**, fără excluderi sau erori (`pass@2` și `pass^2`: 9/9). [Comparația](results/token-comparison-v2/comparison.json) arată două îmbunătățiri (`ui-pass`, ambele încercări), 16 rezultate neschimbate și zero înrăutățiri. În ambele `ui-pass`, agentul a făcut o singură atingere și a confirmat markerul după stabilizare, fără captură suplimentară. În ambele `ui-unsettled` a raportat `BLOCKED` după `NOT settled`. [Răspunsuri și acțiuni](results/token-candidate-v2/results.jsonl).

| Metrică (18 sesiuni per versiune) | Baseline | Candidat | Diferență |
|---|---:|---:|---:|
| Tokeni de intrare, total | 327.437 | 222.186 | −32,1% |
| Tokeni de intrare, mediană per sesiune | 7.570 | 7.435 | −1,8% |
| Tokeni de intrare fără cache, total | 87.505 | 63.448 | −27,5% |
| Latență CLI, mediană per sesiune | 6,32 s | 6,06 s | −4,1% |

În cele patru încercări UI, intrarea totală a scăzut de la 220.981 la 117.488 de tokeni, iar încărcările `android-cli` de la 4/4 la 0/4. Aceste patru încercări explică cea mai mare parte a economiei totale. Măsurătoarea include toate sesiunile, inclusiv încercările respinse din baseline; rezultatele pe un alt amestec de scenarii pot diferi.

**Decizie:** candidatul a trecut ambele praguri de calitate și a redus atât suma, cât și mediana tokenilor de intrare pe Android. Definiția din [`agents/android-tester.md`](../../agents/android-tester.md) este versiunea verificată. Testele au folosit răspunsuri Android/Gradle simulate și capturi HTTP sintetice.
