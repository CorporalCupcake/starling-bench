# Physiology Bench

A model-neutral test of changes in circulation after an intervention.
Research and education only. No participant records or clinical recommendations.

[See the four-model result](RESULTS.md) · [Get the scores](results/saline-v1.json) · [Build the adapters](adapters/README.md)

## Registration 1 · 12 December 2026

The [protocol](protocols/saline-v1.json) fixes the cases, releases, published
observations and scoring rule before executing or scoring any of the compared
models on these cases. Its SHA-256 is
`1969a23a706decb7c42cbd86f9eaafa57681dc2a1c1a7e0b4d70a10d73f27274`.
The original protocol was committed privately before execution.
This public copy appeared after execution began. It provides no independent
proof of the earlier registration date. The source article was available
throughout. Amendments require a different ID and disclosure of outputs seen.

**Question.** Do Starling, [Kitware Pulse 4.4.0](https://pulse.kitware.com/version.html)
or [BioGears 8.2.0](https://github.com/BioGearsEngine/core/releases/tag/8.2.0)
reproduce the paired mean haemodynamic responses better than one another
and a constant no-change prediction? This is an engineering comparison with
a published cohort. A single study cannot show broad superiority.

**Selection.** We sought an accessible, controlled change in circulating
volume, a defined route and duration, a reproducible resting population
and paired measurements with uncertainty. We excluded donation and
short-bolus articles already used in development (PMIDs 41063834 and
35971161). Before registration we saw the target tables and screened the
Starling checkout for the title and identifiers of the selected paper.
No direct match was found. Related saline challenges are known to Starling.
Exposure of competitors to this study is unknown. There is no claim of
blind selection, unseen patients or a randomised treatment effect.

**Human observations.** [Kumar et al., Critical Care 2004](https://doi.org/10.1186/cc2844)
report paired changes in two groups. Use their Methods and group descriptions,
then Table 1 (echocardiography, 24 men) and Table 2 (catheterisation, eight men
and four women). The [machine-readable source](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC468893/fullTextXML)
is pinned by hash. To compare all six fields for all 12 observations, run

```sh
python3 verify_source.py /path/to/PMC468893.xml
```

**Inputs.** One representative per sex in each group receives the reported
group mean age, height and weight. Keep all other native healthy defaults.
Use a resting, supine, fasted adult with no scheduled food, drink, other
treatment or exercise. No age or size substitution, pressure matching or
tuning is allowed. After standard engine initialisation, advance 20 minutes,
record the pre-infusion values, infuse 3,000 mL of 0.9% sodium chloride
intravenously at constant rate over 180 minutes and record the end values.
Read the last frame at each boundary. Mark any unrepresented fasting,
posture or preparation assumption. Retain warnings and failures.
Do not change tolerances, use rescue treatments, choose among replicates
or replace a refused person. Only technical faults in the interface or
build may be corrected, with a record of the change. Report a new
model version separately. The reference implementations are deterministic.

**Outcomes.** Report the engine's heart rate, arterial systolic, diastolic
and mean pressures, cardiac output and stroke volume in the units in the
protocol. Use the engine's systemic pressure for both measurement methods,
retaining the limitation that a cuff and an arterial line can differ.
Each profile contributes `100 × (after / before − 1)`. For the second
group, average those percentages with weights 8/12 and 4/12. The study
reports cardiac index and stroke volume index. Hold baseline body surface
area constant for each modelled profile, so it cancels in both relative
changes. Never compare the unindexed levels with indexed observations.
Use the reported paired percentage change, including the Table 1 heart
rate change of −0.02%. A ratio of the group means gives a different quantity.

**Primary score.** Count the 12 predicted changes inside the inclusive
interval `reported change ± t × SEM of that change`. Use the
[NIST two-sided 95% critical values](https://www.itl.nist.gov/div898/handbook/eda/section3/eda3672.htm)
at 23 and 11 degrees of freedom as printed. No intermediate rounding.
A missing, nonfinite or nonpositive baseline, a missing, nonfinite or
negative final reading, or a failed profile gives no point for the
affected group and endpoint. A missing submission is unrun. Report it
separately and make no claim of beating it. The constant comparator
predicts exactly 0% for every outcome. Higher counts win. Equal counts
tie. List every miss, refusal and unavailable value.

**Secondary scores.** For each endpoint give the absolute error in percentage
points and in units of reported SEM, and whether the signs match, treating
zero as a separate sign. Report arithmetic mean errors with the number
scored, and sign agreements out of 12. Do not rank incomplete submissions
on available-only errors. Also show group results separately.

**Interpretation.** These intervals estimate group means. They convey no
individual coverage guarantee. The endpoints share people and determinants.
There is no multiplicity adjustment, patient-level inference or test of
significance for model differences. Sex-specific height and weight,
individual covariance, pre-study fasting and physiological adaptation
cannot be recovered from the aggregate table. The protocol tests a response
in representative bodies. It cannot validate virtual trials, estimate
clinical benefit or guide care.
