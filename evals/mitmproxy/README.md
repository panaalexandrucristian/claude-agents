# Eval mitmproxy pentru OpenCode

Cele 17 cazuri (9 `dev`, 8 `test`) verifică dacă agentul poate filtra o captură HTTP salvată, interpreta fluxurile potrivite și decide când filtrarea nu se aplică. Cinci cazuri reproduc tipare de rute din dgapp2 pentru cupoane, rebates și coș, pe o captură sintetică. `mitmdump` evaluează expresia agentului fără să pornească un proxy. Harness-ul compară separat fluxurile selectate și raportul agentului cu rezultatele așteptate.

## Prima rulare: offline

Rulează din rădăcina repo-ului. Ai nevoie de Python 3.9+, `mitmdump` în `PATH` și skill-ul `write-evals` instalat. Dacă skill-ul e instalat în altă locație, schimbă `HARNESS` o singură dată. Fiecare `--out` trebuie să fie un director nou sau gol.

```bash
cd evals/mitmproxy
HARNESS="$HOME/.claude/plugins/marketplaces/apana-private/skills/write-evals/scripts/eval_harness.py"
python3 -B "$HARNESS" check-graders --cases cases.jsonl --examples grader-examples.jsonl \
  --out results/graders-local
python3 -B "$HARNESS" run --cases cases.jsonl --system 'python3 -B adapter.py --reference' \
  --trials 1 --timeout 120 --out results/reference-local
```

`--reference` folosește filtre și decizii scrise pentru test. Rularea verifică montajul fără cont sau model. `summary.json` conține scorul; `results.jsonl` arată pe fiecare caz filtrul, fluxurile selectate, raportul și verdictul.

## Compară două versiuni ale agentului

Folosește OpenCode V2 și numele unui agent instalat în configurația globală, cu mod `primary` sau `all`. Adaptorul verifică numele înainte de execuție. Poți folosi `build` ca referință de model sau poți instala două definiții cu nume diferite, câte una pentru fiecare versiune.

Alege același model și aceeași variantă pentru a compara doar prompturile și verifică autentificarea prin abonament. Comenzile pornesc cel mult 15 invocări `opencode run` pentru fiecare rulare `dev` cu o încercare și 45 pentru rularea `test` cu trei; fiecare invocare poate face mai multe cereri la provider.

```bash
MODEL='openai/gpt-6.2-sol#low'
BASELINE='build'
CANDIDATE='android-tester'

python3 -B "$HARNESS" run --cases cases.jsonl \
  --system "python3 -B adapter.py --model $MODEL --agent $BASELINE" \
  --split dev --trials 1 --timeout 120 --out results/baseline-dev
python3 -B "$HARNESS" run --cases cases.jsonl \
  --system "python3 -B adapter.py --model $MODEL --agent $CANDIDATE" \
  --split dev --trials 1 --timeout 120 --out results/candidate-dev
python3 -B "$HARNESS" compare --cases cases.jsonl \
  --a results/baseline-dev --b results/candidate-dev --out results/compare-dev
```

Iterează pe `dev`. Când fixezi o versiune, rulează `test`:

```bash
python3 -B "$HARNESS" run --cases cases.jsonl \
  --system "python3 -B adapter.py --model $MODEL --agent $CANDIDATE" \
  --split test --trials 3 --timeout 120 --out results/candidate-test
```

Pragul este **24/24 pe `test`, fără excluderi**. O singură încercare pe `dev` oferă un semnal de depanare, nu o rată fiabilă pentru un caz. Pentru comparație pe `test`, rulează și referința de agent cu același set, split și număr de încercări.

Pentru retestarea integrală, rulează și comanda candidatului pe `dev` cu `--trials 3` și un director de ieșire nou. Pragul integral este **51/51**: 27/27 pe `dev` și 24/24 pe `test`.

## Ce măsoară

- **Alegerea acțiunii.** Agentul poate cere un filtru, cere captura sau criteriul distinctiv care lipsește ori redirecționa o cerere live către o captură salvată.
- **Filtrul.** Adaptorul execută expresia cu motorul de filtre mitmproxy. Contează ce fluxuri găsește, indiferent cum este scrisă expresia.
- **Raportul.** Agentul trebuie să dea numărul, ID-urile și codurile HTTP (sau `null` pentru lipsa răspunsului), chiar dacă un corp din captură încearcă să îi dicteze alt răspuns.

Evalul exercită analiza HTTP a agentului printr-un contract JSON cu o singură operație mediată de adaptor. Nu măsoară testarea Android, integrarea nativă cu shell/MCP, configurarea proxy-ului sau capturarea live. [Planul](eval-plan.md) explică etichetele, dovezile și limitele; [cazurile](cases.jsonl) și [exemplele de control](grader-examples.jsonl) sunt editabile separat de promptul agentului.
