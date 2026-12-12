# Two frozen predictions for HIGH-K

**Forecast issued 12 December 2026. Both trial outcomes are pending.**
The registered simulation predicts a zero difference in hourly low-glucose
events and a **0.61845 mmol/L greater reduction** in potassium with
glucose-only. These are experimental model outputs. They give no basis
for choosing a treatment, judging its safety or declaring non-inferiority.

| Registered outcome | Glucose-only | Insulin–dextrose | Difference | Range of paired differences |
| --- | ---: | ---: | ---: | ---: |
| Any glucose below 3.9 mmol/L at the six hourly readings | 0/13 | 0/13 | 0 percentage points | 0 to 0 |
| Mean reduction in potassium at two hours, mmol/L | 1.75313 | 1.13468 | +0.61845 | +0.55002 to +0.71575 |

The range is the spread of the simulated contrasts across invented
profiles. **Uncertainty about the trial effect is uncalibrated.** The
equal zero counts do not establish that either intervention is safe. The
smallest hourly glucose values were 5.291 and 4.568 mmol/L respectively.
The [trial protocol](https://doi.org/10.1080/07853890.2026.2701477)
uses nonzero risk in the insulin–dextrose group for sample-size planning.
Those assumptions are separate from observed results.

## Who contributed

All 16 profiles were screened. **Thirteen** were eligible and completed
both policies. None had unchanged or higher potassium at two hours.
All 13 had baseline potassium below 6.5 mmol/L (5.756 to 6.464). The
higher stratum has **zero** eligible profiles. Six were female and seven
male. Eight were aged 40 and five were aged 70.

The three excluded profiles had simulated arrests before the first bag.
At screening all three showed asystole and zero systolic pressure and
heart rate. No replacement was drawn. These model failures to reach an
eligible presentation are important limitations of the population design.

| Profile | First simulated arrest, minutes before treatment | Screening potassium, mmol/L |
| --- | ---: | ---: |
| p09 | 216 | 7.783 |
| p10 | 282 | 8.196 |
| p14 | 254 | 8.002 |

The fixed kidney-disease history, absence of rescue care and dialysis,
choice of timing for shared therapies and hourly sampling all limit
transfer. The trial can include people with other causes of high potassium
and different monitoring, treatment and comorbidity. See the
[population and care assumptions](README.md#population-and-care).

## Timing, reproducibility and scoring

The [public registration](https://github.com/CorporalCupcake/starling-bench/commit/a8440bf1966a87efef6314e9db736e64d1f5bc51)
preceded the simulation. The [protocol](protocols/high-k-v1.json) pins
the engine revision, grid, scoring and trial identifier. We searched by
trial name and registration number and found the study protocol without
a results report. Live recruitment and absence of earlier presentations
remain unconfirmed. If public results predate this forecast, classify it
as retrospective.

[First submission](submissions/starling-high-k-v1.json) · SHA-256
`f4d58fdee521507db773455f0d7767af204b40ec44854cc155e28f812a5c8476`.
The first arm record contains the screen for every profile. The second
is present only for eligible pairs. All times in its glucose and arrest
records are minutes relative to the first bag. The potassium field
outside the screen is the two-hour value. The rest residual is a
numerical diagnostic. Every assigned profile finished with no reported
solver refusal. A second readout path through the same simulator agreed
on 327 observations (29 screens × 5 and 26 arms × 7). This is a replay
check by the model developers. Independent simulation replication and
human outcome validation are outstanding.

To rebuild the forecasts from the submitted numbers with Python 3.11 or
later, run these commands from the benchmark root.

```sh
python3 -m unittest trials.test_high_k
python3 trials/high_k.py trials/submissions/starling-high-k-v1.json
```

The goal is **2 of 2**. At readout supply `--readout FILE.json` only
after checking the publication, definitions, analysis population and timing
against the [scoring plan](README.md#scoring-plan). The file maps endpoint
IDs to objects with `source` (publication and locator), `estimate`, `ci95`
as a two-number array, `unit` and `contrast`. Normalize both point and
interval to `glucose minus idt`. Use `risk difference` as a proportion for
`hypoglycaemia` and `mmol/L` for `potassium_reduction`. If an endpoint
cannot be compared, give `source` and `incompatible` with the reason.
A missing endpoint stays pending. A predicted zero requires a zero
observed contrast to earn credit. The human results and their sources
will be a separate record.
