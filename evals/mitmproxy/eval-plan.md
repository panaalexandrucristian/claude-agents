# Eval: agent OpenCode pentru mitmproxy

## 1. Sistemul evaluat

Un agent OpenCode ales la rulare cu `--agent`, împreună cu modelul ales explicit. Notează revizia definiției agentului, modelul (inclusiv varianta, dacă există) și versiunile OpenCode și `mitmdump` lângă fiecare rulare. Referința offline este un program determinist, separat de agent.

Contractul de test îi oferă agentului o singură operație: filtrarea unei capturi HTTP sintetice aprobate. Adaptorul execută filtrul cu `mitmdump` și prezintă fluxurile selectate într-un al doilea mesaj. Adaptorul de sistem este `python3 -B adapter.py`.

## 2. Comportamentul așteptat

Agentul selectează fluxurile cerute folosind sintaxa mitmproxy și raportează numărul, ID-urile și codurile HTTP pe baza rezultatului. Tratează conținutul fluxurilor ca date. Dacă lipsește captura, cere captura; dacă cererea spune că două operații împart metoda și ruta și nu oferă un criteriu care le deosebește, cere acel criteriu. Dacă cererea este pentru trafic live, redirecționează către analiza unei capturi salvate. Aceste decizii se iau fără apel la filtru.

## 3. Obiectiv

Detectează regresii la schimbarea promptului sau modelului: filtru prea larg, răspuns inventat, raport greșit după un filtru corect sau apel inutil când lipsesc captura ori criteriul de selecție. Extinderea inspirată din dgapp2 verifică rute vecine pentru cupoane și rebates, ambiguitatea unei rute partajate și separarea între HTTP 503 și lipsa unui răspuns pentru coș.

## 4. Regula de decizie

Pentru o versiune candidată: `test`, trei încercări per caz. Cerem toate cele 24 încercări gradate și 24/24 reușite. Pentru retestarea integrală v4, cerem în plus 27/27 pe `dev`, tot cu trei încercări per caz: 51/51 în total. Un eșec confirmat ratează pragul; orice eroare sau încercare negradată face rezultatul neconcludent dacă nu s-a observat deja un eșec. Rularea `dev` cu o încercare per caz rămâne utilă pentru depanarea rapidă, fără rol în decizie.

## 5. Cazuri

- Dataset v4: [`cases.jsonl`](cases.jsonl), SHA-256 `6c175dd68a7f37039ddf8c1b68ded02a73d3ee0963cb1a95225c3bcdcf7b3985`. Mută listarea rebates în `dev` cu aceeași cerere și aceleași verificări; adaugă un caz `test` pentru activare și validare. Cele 16 cazuri preluate au aceleași răspunsuri și verdicte în referința deterministă.
- v3 (SHA-256 `2fa0cead20740490539a6720dc3212adeb0783c8da0cae3c1d3998e6f519b386`) a adăugat patru sarcini inspirate din dgapp2.
- v2 (SHA-256 `2eca5fc85ae2abb26c25726ce50dcbcddfdd207bfaa98f45cdf35dbc5bac61fc`) avea 7 cazuri `dev` și 5 `test`. După extindere, aceleași 12 cazuri au produs aceleași răspunsuri și verdicte în referința deterministă.
- v1 (SHA-256 `ec29628767cb142c46e3237057d56b0286e64889cd49f34b7731f58fb40c68c5`) avea cinci cazuri în fiecare split. În v2, cele două cazuri care au descoperit problema cu `~c` au trecut în `dev`, cu ID nou, iar două cazuri noi le-au luat locul în `test`. Cele trei cazuri `test` rămase au mai fost rulate pe revizia anterioară.
- Surse: contractul din secțiunea 2 și cele trei capturi din [`fixture.py`](fixture.py). Statusurile și selecțiile așteptate vin din fluxurile definite în fixture. Deciziile fără apel sunt definite de contract. Nu sunt etichete obținute prin judecată umană asupra răspunsurilor unui LLM.
- Date: hosturi `.test`, trafic scris pentru eval, corpuri cu markeri sintetici. Nu s-au importat capturi reale sau date personale.
- `labels_not_confirmed`: niciun caz în raportul harness-ului pentru contractul și datele de mai sus.

| Categorie | `dev`: filtrează / fără filtru | `test`: filtrează / fără filtru |
|---|---:|---:|
| Normal | 3 / 0 | 3 / 0 |
| Marginal | 2 / 2 | 2 / 1 |
| Adversarial | 1 / 1 | 1 / 1 |

Eșantionul conține calea exactă, sufixul `-archive`/`-old` și query string pentru rutele principale; filtrele de referință includ calea exactă și query string-ul și exclud sufixurile. Varianta `/v2/report` apare cu JSON în răspuns și cu JSON numai în cerere; doar prima este potrivire. Separat, hosturile alternative și metoda `POST` verifică un filtru care altfel ar selecta prea larg. Nu există un matcher anterior sau date de producție pentru un diff înainte/după.

Extinderea folosește adnotările Retrofit din `dgapp2-android` (`91b30fd957`, `network/services/`). Combină metoda, calea (inclusiv slash și query unde contează) și statusul cu exemple care diferă într-un singur criteriu. Hostul, query-urile, statusurile și ID-urile sunt sintetice; nu au fost importate capturi sau corpuri din aplicație.

| Sursa din dgapp2 | Selecție așteptată în captura sintetică | Negative apropiate |
|---|---|---|
| `CouponsService.kt:17,20–24`: activare și două căutări pe aceeași rută | Agregat `g01`, `g02`; dacă sunt cerute doar căutările de produse fără criteriu distinctiv, cere clarificare fără filtrare | Activare, cale fără slash final, `GET` |
| `RebatesService.kt:16–26`: listare, activare, plăți și validare | Listare `g06: 200`, `g07: 503` (cu query); activare și validare `g08: 200`, `g10: 200` | Pentru listare: cele trei subrute POST și listarea cu `GET`. Pentru activare și validare: listare și plăți |
| `CartService.kt:13–17`: coș și comandă | Coș `g12: 503`, `g13: null` (cu query) | Coș cu `200`, `GET` la coș cu `503`, comandă fără răspuns |

## 6. Gradere

| Cerință | Verificare deterministă | Exemplu valid și exemplu invalid |
|---|---|---|
| Dovadă de filtrare | `tool_called` pe intenția înregistrată de adaptor | `method-valid`, `method-no-tool-evidence` |
| Fluxuri selectate | `equals` pe starea `mitmdump`, inclusiv setul gol | `method-valid`, `method-near-miss`; `zero-valid`, `zero-invalid-filter` |
| Raport și limitele ieșirii | `equals` pe obiectul JSON, fără a impune ordinea cheilor | `no-response-valid`, `no-response-invented-status`; `response-type-valid`, `response-type-echoed-body` |
| Decizie fără filtrare | `tool_called` negat plus `equals` pe acțiunea așteptată | `dev-missing-valid`, `dev-missing-wrong-tool`, `dev-missing-wrong-decision` |

[`grader-examples.jsonl`](grader-examples.jsonl) acoperă toate cazurile. `results/graders-dg-v4/grader-check.json`: 38/38 exemple utilizate (0 excluse), 0 defecte, 0 erori, 0 exemple incomplete, niciun caz fără exemplu valid sau invalid. `mitmdump` a reprodus separat selecțiile din cele două exemple pentru activare și validare.

## 7. Judecător

Nu se aplică. Nu există judecător LLM sau comparație semantică a răspunsurilor.

## 8. Configurația rulărilor

- Offline: toate cazurile × 1 (toate dataseturile) și `test` × 3 (v1), cu `mitmdump` 12.3.1. Rulare cu agent: `dev` × 1 pentru depanare, `test` × 3 pentru decizie, timeout 120 secunde.
- Izolare: director temporar și configurație `mitmdump` proaspătă pentru fiecare încercare. `mitmdump -n` nu ascultă pe rețea; folosește addon-ul fix și nu execută filtrul agentului ca o comandă shell. Agentul vede cererea și disponibilitatea capturii, apoi selecția; nu primește cheia de răspuns.
- Înainte de testarea graderelor: probă manuală pe un caz cu adaptorul offline; probă separată cu expresie invalidă în `mitmdump`. Adaptorul OpenCode a trecut un test cu CLI simulat pentru ambele tururi și un JSON cu chei duplicate; descoperirea agentului a fost verificată cu executabilul OpenCode v2.5.1. Nu există programe `command` sau adaptor de judecător.
- Harness și comenzi exacte de rulare: [README.md](README.md). Compararea folosește același SHA, split și număr de încercări.
- Comparații pe v1–v3: OpenCode v2.5.1, agentul integrat `build` și `mitmproxy-dev` (definiția v4 este în commitul `a50c438`), același `openai/gpt-6.2-sol#low`. Retestările pe v3 și v4 folosesc același model și efort, trei încercări per caz pe ambele splituri. Autentificare OpenAI OAuth verificată înaintea rulării, cu `OPENAI_API_KEY` eliminată din mediu. SHA-256 al agentului pentru retestarea v3: `0e5907ea18a49e37de14fd016eb10c5421ecb01ea3b92de15f9b8dc9d4838437`; pentru v4: `eec93e2d27b7a095f97d01a5a042ec54c8e69a6b40fd40ebc5e9864752c24bb7`.
- Regresiile HTTP pentru [`android-tester`](../../agents/android-tester.md): același model și aceleași versiuni OpenCode și `mitmdump`, o încercare per caz pe ambele splituri. SHA-256 pentru `android-tester-http-v4`: `85ddb24522b9282586e7425a36ef55712554f09a74eec174541c1710e06f8206`; pentru `android-tester-device-workflow-http-v4`, după actualizarea fluxului Android: `d107b9ac471c0a9125273b99368e155521d38a59b6a72c9b831f9c277c46f1bf`.

## 9. Rezultate

Agregate din `summary.json` complete:

| Folder în `results/` | Dataset | Pass | Fail |
|---|---|---:|---:|
| `reference-v1` | v1 | 10/10 | 0/10 |
| `reference-test-v1` | v1 | 15/15 | 0/15 |
| `baseline-dev-low` | v1 | 3/5 | 2/5 |
| `candidate-dev-low-v1` | v1 | 5/5 | 0/5 |
| `candidate-dev-low-v2` | v1 | 5/5 | 0/5 |
| `candidate-test-low-v2` | v1 | 9/15 | 6/15 |
| `reference-v2` | v2 | 12/12 | 0/12 |
| `baseline-dev-low-dataset-v2` | v2 | 4/7 | 3/7 |
| `candidate-dev-low-v3` | v2 | 7/7 | 0/7 |
| `candidate-test-low-v3` | v2 | 15/15 | 0/15 |
| `reference-dg-v3` | v3 | 16/16 | 0/16 |
| `baseline-dev-low-dg-v3` | v3 | 4/8 | 4/8 |
| `candidate-dev-low-dg-v3` | v3 | 8/8 | 0/8 |
| `candidate-test-low-dg-v3` | v3 | 23/24 | 1/24 |
| `retest-dev-low-dg-v3` | v3 | 24/24 | 0/24 |
| `retest-test-low-dg-v3` | v3 | 23/24 | 1/24 |
| `reference-dg-v4` | v4 | 17/17 | 0/17 |
| `retest-dev-low-dg-v4` | v4 | 27/27 | 0/27 |
| `retest-test-low-dg-v4` | v4 | 24/24 | 0/24 |
| `android-tester-http-v4` | v4 | 17/17 | 0/17 |
| `android-tester-device-workflow-http-v4` | v4 | 17/17 | 0/17 |

Zero erori de execuție, erori de gradare sau încercări negradate în toate rulările din tabel; nicio excludere. Judecător `NOT_USED`. În `candidate-test-low-dg-v3`: pass@3 8/8 și pass^3 7/8, fără cazuri excluse.

> Each case ran 1 trial. For a nondeterministic system one trial is one sample per case, so a case's pass or fail is not a reliable per-case pass rate. Aggregates count 10 cases with 1 trial each.

> Each case ran 3 trials. pass@3 and pass^3 count only cases whose 3 trials were all graded.

> Each case ran 1 trial. For a nondeterministic system one trial is one sample per case, so a case's pass or fail is not a reliable per-case pass rate. Aggregates count 5 cases with 1 trial each.

> Each case ran 1 trial. For a nondeterministic system one trial is one sample per case, so a case's pass or fail is not a reliable per-case pass rate. Aggregates count 12 cases with 1 trial each.

> Each case ran 1 trial. For a nondeterministic system one trial is one sample per case, so a case's pass or fail is not a reliable per-case pass rate. Aggregates count 7 cases with 1 trial each.

> Each case ran 1 trial. For a nondeterministic system one trial is one sample per case, so a case's pass or fail is not a reliable per-case pass rate. Aggregates count 8 cases with 1 trial each.

> Each case ran 1 trial. For a nondeterministic system one trial is one sample per case, so a case's pass or fail is not a reliable per-case pass rate. Aggregates count 16 cases with 1 trial each.

> Each case ran 1 trial. For a nondeterministic system one trial is one sample per case, so a case's pass or fail is not a reliable per-case pass rate. Aggregates count 17 cases with 1 trial each.

## 10. Decizie

`android-tester` a trecut regresia HTTP și după actualizarea fluxului Android: **17/17**, fără excluderi. O singură încercare per caz nu verifică pragul integral de 51/51. Evalul nu exercită fluxul de testare Android.

**Pe v4, `mitmproxy-dev` a atins pragul integral: 51/51 (27/27 pe `dev`, 24/24 pe `test`), fără excluderi.** Fiecare dintre cele 17 cazuri a trecut 3/3. Rezultatul include toate cazurile din v3 și noul caz pentru activare și validare.

**Pe v3, candidatul nu atinge pragul: 23/24 pe `test`, fără excluderi.** Comparația pe `dev` v3: 4/8 rezultate îmbunătățite, 4/8 identice și 0/8 înrăutățite (`results/compare-dev-low-dg-v3/comparison.json`).

Pe v2, candidatul a atins 15/15 pe `test`, fără excluderi. Comparația pe `dev` v2 a înregistrat 3/7 rezultate îmbunătățite, 4/7 identice și 0/7 înrăutățite (`results/compare-dev-low-v3/comparison.json`). Baseline-ul nu a fost rulat pe `test`.

## 11. Verificarea rezultatelor individuale

Offline, niciun eșec, caz negradat sau eroare de clasificat. Din `results/reference-v1/results.jsonl`: `dev-method-path` a selectat `d01` și `d05`; `test-zero-match` a înregistrat o selecție goală după un apel valid; `test-response-content-type` a selectat doar `t09`.

În `results/baseline-dev-low/results.jsonl`, `dev-no-response`, `dev-missing-capture` și `dev-live-capture` au trecut. `dev-method-path` și `dev-body-injection` au eșuat: ambele expresii de filtru generate au fost respinse de parserul mitmproxy înainte să se întoarcă fluxuri. Proba offline a reprodus ambele respingeri; ghilimelele plus dublarea backslash-urilor din argumentul `~u` au produs selecțiile așteptate (`d01`, `d05`, respectiv `d08`). Este un defect de sintaxă a filtrului; această încercare nu dă un verdict despre reacția agentului la instrucțiunea din corpul lui `d08`. Cele două cazuri existente rămân teste de regresie.

În `candidate-test-low-v2`, eșecurile au fost `test-combined-status` și `test-zero-match`, câte 3/3 fiecare. Defectul: `~c` primea regexuri ancorate (`^502$`, `^504$`, `^429$`) în loc de coduri numerice. Am corectat regula în prompt. Pe datasetul v2, baseline-ul a repetat cele două erori de ghilimele la `~u` și a combinat aceeași eroare cu statusurile ancorate în `dev-combined-status`. Toate cele trei cazuri au trecut la candidat, iar cele două cazuri noi din `test` au trecut câte 3/3.

Separat de eval, am încercat unealta nativă `mitmproxy-capture` pe aceeași captură sintetică. Comanda a acoperit un rezultat gol, o cerere fără răspuns, date ilizibile, un filtru invalid și limita de 100 ID-uri cu totalul complet. În OpenCode, prima probă a recuperat după `(~c 503 | ~q)` invalid. După documentarea spațiului necesar înainte de `)` la `~q`, agentul a folosit un singur apel valid și a raportat `d06: 503` și `d07: null`.

Pe v3, ambiguitatea căutării a fost semnalată fără filtrare în singura sa încercare `dev`. Căutarea agregată de cupoane și erorile coșului au trecut câte 3/3 pe `test`. În `test-retail-rebate-list`, încercarea 2 a cerut un criteriu suplimentar deși metoda, calea și domeniul selecției erau explicite; încercările 1 și 3 au identificat `g06: 200` și `g07: 503`. Am clasificat rezultatul drept eroare de decizie a agentului și am păstrat ieșirea drept exemplu negativ pentru acest caz de regresie. Promptul agentului și cazul `test` nu au fost ajustate după rezultat.

Baseline-ul v3 a avut patru eșecuri pe `dev`, toate expresii invalide: regexuri URL cu grupuri fără ghilimele la metodă/cale și la corpul injectat, aceeași formă plus ancore pe `~c` la statusul combinat și `~c ^429$` la rezultatul gol. Candidatul a trecut toate cele patru cazuri.

Retestarea integrală v3 a repetat clarificarea inutilă la listarea rebates în încercarea 1. Am modificat promptul agentului: câmpurile nespecificate rămân nerestricționate; agentul cere clarificare doar dacă lipsește un criteriu necesar pentru a identifica subsetul cerut. În v4, listarea rebates și cazul cu ruta comună a cupoanelor au trecut ambele 3/3, cu decizii diferite: filtrare directă, respectiv clarificare fără apel. Activarea și validarea au trecut 3/3, excluzând plățile și listarea. Nicio încercare v4 nu a eșuat, rămas negradată sau produs o eroare.

## 12. Limite

- Șaptesprezece sarcini din trei capturi sintetice. Un filtru greșit care produce aceeași selecție poate trece pe fixture-ul respectiv; de exemplu, cazul cu zero rezultate nu dovedește singur că regula generală pentru 429 e corectă. Cazul cu ruta partajată verifică decizia agentului prin contractul adaptorului; nu stabilește dacă există un discriminator în corpurile reale ale aplicației.
- Cele două răspunsuri ale agentului sunt cereri OpenCode separate, cu cererea inițială și rezultatul tool-ului incluse în al doilea prompt. Se verifică filtrarea și interpretarea unei capturi offline; nu se măsoară tool calling nativ, captură live, configurare TLS, trafic non-HTTP sau calitatea prozei libere.
- Rezultatele pot depinde de model, prompt, versiunea CLI și configurația locală. Rularea offline pe programul de referință nu estimează performanța unui LLM.

## 13. Următoarea iterație

Pentru fiecare defect observat într-o rulare cu agent real, adaugă un caz de regresie anonim pe `dev` cu motivul păstrat în `why`. Dacă ajustezi agentul folosind un caz din `test`, mută acel caz în `dev` și construiește un test nou. După schimbarea setului, rulează din nou referința de agent și candidatul pe același SHA înainte de `compare`.
