# UK higher education: entry supply and demand by discipline

**[Interactive dashboard →](https://khubaibahmed.github.io/uk-he-supply-demand/)**

Applications, offers and entrants across the 2019–2025 UCAS cycles, cut by
discipline and by UK against international domicile, followed through Clearing,
and traced into secondary teacher supply in England.

The question behind it: **after the pandemic, did the disciplines the UK says it
is short of actually take more people in?**

---

## What it shows

Seven UCAS cycles (2019, the last pre-pandemic one, through 2025) for computing,
physical sciences, engineering and medicine, held against health, business,
creative arts, psychology and the rest of the sector.

**Intake grew, but not where the shortage rhetoric points.** Computing entrants
are up 19% on 2019 and engineering 20%. Physical sciences is the only STEM group
still below its pre-pandemic level, at −2%; chemistry is down 7% and physics
finished 2025 on exactly the number of entrants it had in 2019.

**The 2021 cycle was a demand story, not a supply story.** In every single
discipline, applications grew faster between 2019 and 2021 than entrants did.
The gap was widest in nursing and midwifery (13 percentage points) and medicine
(12). Medicine's offer rate fell from 27.5% in 2019 to 15.4% in 2022 before
recovering to 32.7% in 2025.

**The international intake was replaced, not lost.** EU-domiciled entrants fell
67% between 2019 and 2025, from 31,450 to 10,360, with the break at the 2021
cycle — the first in which EU applicants paid international fees. Non-EU
entrants rose 41% over the same period. The totals held; the composition
changed completely. Computing's international share still fell from 17.2% to
13.6%.

**Clearing came back bigger.** The 2021 collapse in Clearing is an artefact of
assessed grades — almost everyone met their conditions, so few places returned
to the market. By 2025 computing, engineering and nursing were all more
Clearing-dependent than in 2019.

**The teacher pipeline is the tightest constraint of the four.** Physics
postgraduate ITT has recruited 30% of its cumulative target since 2019/20, a
shortfall of about 10,000 trainees; computing has managed 54%. Recruitment
recovered sharply in 2025/26, but the physics target it is measured against had
fallen from 2,530 to 1,410 over the same period. Downstream, 27.9% of physics
teaching hours in English secondary schools are delivered by a qualified teacher
whose highest relevant qualification in the subject is below A level, and 18.5%
of computing hours.

Every claim above is reproduced by the code in this repository, and the numbers
behind every chart are available in the table under it.

## Subject definitions

UCAS publishes subject at two levels of the HECoS common aggregation hierarchy:
22 broad CAH1 groups and 167 detailed CAH3 lines. CAH1 is the convenient level
but it is the wrong shape for four of the groups this analysis needs, so those
are built from CAH3 lines. Full list in
[`data/processed/subject_definitions.csv`](data/processed/subject_definitions.csv).

| Group | Built from | Notes |
|---|---|---|
| **Medicine** | `CAH01-01-02`, `CAH01-01-03` | Medicine only. No dentistry, no medical sciences, and nothing from subjects allied to medicine — nursing, midwifery, pharmacy, physiotherapy are separate groups. |
| **Physical sciences** | `CAH07-01-01`, `CAH07-01-02`, `CAH07-02-01`, `CAH07-04-01`, `CAH07-04-04` | Physics, astronomy, chemistry and the non-specific physical and natural science lines. Excludes forensic and archaeological sciences, which the CAH1 group includes. |
| **Engineering** | all ten `CAH10-01-*` lines | Every engineering discipline from mechanical to chemical and process. Excludes the `CAH10-03` technology lines, which are not engineering degrees. |
| **Computing** | `CAH11` (whole group) | Computer science, software engineering, artificial intelligence, information systems and technology, computer games, business computing. |
| **Nursing and midwifery** | all nine `CAH02-04-*` lines | Held apart from both medicine and the wider allied health group. |

Comparators — health and care, business and management, psychology, creative
arts and design, social sciences, law, humanities, mathematical sciences,
biological sciences, education — are taken at CAH1, using UCAS' own published
subtotal rows rather than a sum of components.

## Sources

All four are official publications, downloaded by `scripts/fetch_data.py`.

| Dataset | Publisher | Used for |
|---|---|---|
| [End of cycle data resources 2025, sector level](https://www.ucas.com/data-and-analysis/undergraduate-statistics-and-reports/ucas-undergraduate-end-of-cycle-data-resources-2025) | UCAS | Applications, offers, entrants and entry route by subject, domicile, age and sex, cycles 2019–2025 |
| [End of cycle data resources, 2021–2024 releases](https://www.ucas.com/data-and-analysis/undergraduate-statistics-and-reports) | UCAS | Earlier vintages of the same series, for cross-release checks |
| [Initial teacher training census 2025/26](https://explore-education-statistics.service.gov.uk/find-statistics/initial-teacher-training-census) | DfE | Postgraduate ITT entrants and recruitment targets by subject, England, 2015/16–2025/26 |
| [School workforce in England 2025](https://explore-education-statistics.service.gov.uk/find-statistics/school-workforce-in-england) | DfE | Secondary teacher vacancies by subject; hours taught by highest subject qualification |

Each UCAS release restates the full time series, so the analysis runs off the
2025 release for methodological consistency. The four earlier releases are
fetched so a given cycle can be checked across vintages.

## Reproducing it

```bash
git clone https://github.com/khubaibahmed/uk-he-supply-demand.git
cd uk-he-supply-demand
python -m venv .venv && .venv/Scripts/activate   # source .venv/bin/activate on macOS/Linux
pip install -r requirements.txt

python scripts/fetch_data.py        # ~1 GB of published archives into data/raw
python scripts/build_datasets.py    # tidy panels into data/processed
python scripts/build_dashboard.py   # docs/index.html
```

`data/raw` is gitignored and reproducible from `fetch_data.py`. `data/processed`
is versioned, so the second and third steps run without the first if you only
want to change the analysis or the charts.

`python scripts/fetch_data.py --list` prints the source registry with the
landing page for each file, which is what to check first if a UCAS media link
rots.

## Layout

```
src/ukhe/
  config.py     paths, base year, reference cycle
  sources.py    the download registry — every URL, with the page it came from
  fetch.py      the only module that touches the network
  taxonomy.py   CAH1/CAH3 → analysis groups, and the definitions table
  ucas.py       UCAS CSVs → tidy panels
  dfe.py        ITT census and school workforce → tidy panels
  metrics.py    offer rate, competition ratio, indexing, domicile shares
  theme.py      palette and Plotly layout defaults
  charts.py     the 18 figures, each with the rows behind it
  dashboard.py  page assembly
scripts/        the three entry points
data/processed/ versioned tidy datasets
docs/           the published page
```

## Caveats

- UCAS counts are rounded to the nearest 5 and small cells suppressed, so a
  total assembled from several cells can differ from UCAS' own by a few
  entrants.
- UCAS covers the great majority of full-time undergraduate entry in England,
  Wales and Northern Ireland. In Scotland roughly a third of young full-time
  undergraduate provision recruits outside UCAS and is not counted here.
- "Applications" are course choices, not people — an applicant makes up to five.
  Ratios built on them are pressure indices, not admission probabilities.
- The teacher panels are England-only and cover state-funded schools; the UCAS
  panels are UK-wide. The two are shown side by side and never divided into one
  another.
- From 2025/26 the ITT census counts self-funded trainees inside both entrant
  numbers and targets, having excluded them from both before. The size of that
  group is carried as `self_funded_entrants` in `itt_recruitment.csv`.
- Entrants are a pipeline measure, not a stock of qualified people. A medical
  entrant in 2021 is not a doctor until the 2030s, and nothing here says how
  many finish or where they work afterwards.

## Licence

Code is MIT, see [LICENSE](LICENSE).

The source data contains public sector information licensed under the
[Open Government Licence v3.0](https://www.nationalarchives.gov.uk/doc/open-government-licence/version/3/).
UCAS end of cycle data resources are published by UCAS.
