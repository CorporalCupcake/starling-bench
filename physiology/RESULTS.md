# The no-change forecast won the saline challenge

**Four of twelve.** Predicting zero change put more estimates inside
the human intervals than any of the three simulators. Starling had the
smallest mean absolute error, the secondary measure. The primary result
stands. All 48 predictions were scored.

| Model | Inside human interval | Correct sign | Mean error in percentage points | Mean error in SEM |
| --- | ---: | ---: | ---: | ---: |
| No change | **4/12** | 0/12 | 9.69 | 3.42 |
| [Starling](submissions/starling.json) | 3/12 | 8/12 | **8.93** | **3.05** |
| [BioGears 8.2.0](submissions/biogears.json) | 2/12 | 8/12 | 18.60 | 8.92 |
| [Pulse 4.4.0](submissions/pulse.json) | 1/12 | 8/12 | 48.29 | 22.64 |

## What changed after three litres of saline?

[Kumar et al.](https://doi.org/10.1186/cc2844) measured the response in
two healthy groups. We used Tables 1 and 2 and the [registered scoring
plan](README.md). The tables below show **percentage changes**. Bold
predictions fall inside the calculated 95% interval for the reported
mean paired change. Scores use unrounded predictions. The standard
error of the mean (SEM) is the paper's reported SEM of the change.

### Echocardiography · 24 adults

| Measure | Human mean | 95% interval | No change | Starling | BioGears | Pulse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Heart rate | −0.02 | −3.95 to +3.91 | **0** | −4.27 | −16.01 | −51.04 |
| Systolic pressure | −0.10 | −4.03 to +3.83 | **0** | +4.05 | +20.21 | +30.77 |
| Diastolic pressure | −3.50 | −6.60 to −0.40 | 0 | **−1.20** | +0.86 | −33.87 |
| Mean pressure | −1.20 | −3.89 to +1.49 | **0** | **+0.66** | +12.39 | +2.40 |
| Cardiac index | +14.70 | +9.73 to +19.67 | 0 | +2.50 | +39.61 | +38.75 |
| Stroke volume index | +14.60 | +11.70 to +17.50 | 0 | +7.08 | +66.22 | +183.41 |

| Model | Inside | Correct sign | Mean error in points | Mean error in SEM |
| --- | ---: | ---: | ---: | ---: |
| No change | 3/6 | 0/6 | 5.69 | 3.31 |
| Starling | 2/6 | 4/6 | 5.38 | 2.97 |
| BioGears | 0/6 | 3/6 | 21.80 | 13.29 |
| Pulse | 0/6 | 4/6 | 51.45 | 32.79 |

### Catheterisation · 12 adults

| Measure | Human mean | 95% interval | No change | Starling | BioGears | Pulse |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Heart rate | +5.70 | −2.00 to +13.40 | **0** | −4.79 | −15.45 | −48.51 |
| Systolic pressure | +5.90 | +1.94 to +9.86 | 0 | **+3.93** | +19.09 | +27.61 |
| Diastolic pressure | +9.60 | +3.00 to +16.20 | 0 | −1.09 | +0.59 | −31.89 |
| Mean pressure | +7.80 | +2.96 to +12.64 | 0 | +0.71 | **+11.59** | +2.26 |
| Cardiac index | +30.00 | +15.69 to +44.31 | 0 | +1.70 | **+36.70** | **+36.21** |
| Stroke volume index | +23.10 | +12.76 to +33.44 | 0 | +6.82 | +61.68 | +164.71 |

| Model | Inside | Correct sign | Mean error in points | Mean error in SEM |
| --- | ---: | ---: | ---: | ---: |
| No change | 1/6 | 0/6 | 13.68 | 3.53 |
| Starling | 1/6 | 4/6 | 12.47 | 3.12 |
| BioGears | 2/6 | 5/6 | 15.41 | 4.56 |
| Pulse | 1/6 | 4/6 | 45.13 | 12.50 |
## Where the models missed

The largest Starling error was the catheter group's cardiac index.
The model increase was 1.70% against a human mean of 30.00%. BioGears
and Pulse both landed inside that interval. In the same group all
three predicted falling heart rate when the observed mean rose. All
three missed both groups' stroke volume index intervals. Pulse predicted
an increase of 183.41% in the first group and flagged bradycardia.

The no-change rule gained three of its four points in the first group,
where several mean pressure and rate changes were close to zero. It
missed every cardiac index and stroke volume index change. These six
related measurements per group cannot establish a general ranking.
No participant-level data, counterfactual control group or individual
uncertainty calibration are available in this comparison.

## What the runs tell us

- All three models used each group's reported mean age, height and weight.
  These three profiles cannot recover the individual baseline distribution
  or covariance. Systemic pressures represent both measurement methods.
  Within a profile, body surface area cancels in the percentage change.
- All profiles completed. Starling reported settled resting states. Pulse
  and BioGears warned about body mass index for every profile. Pulse
  reported bradycardia in all three and antidiuresis in the female profile.
  BioGears flagged competing clearance definitions during setup,
  shivering and metabolic alkalosis in all three, and respiratory
  alkalosis in the female profile. The submissions retain warnings
  including convergence messages and the reported depletion of stomach
  sodium. These are simulator messages, not observations in the study.
- The inputs scheduled no food, oral drink, activity or other treatment.
  Starling explicitly prevented spontaneous eating and oral intake.
  BioGears logged nutrient replenishment during initialisation. All
  engines retained their own initial states. We could not verify equivalent
  fasting histories, posture and pre-study preparation. Both external
  saline definitions used 3.54 g/L sodium and 5.46 g/L chloride after
  unit conversion. Their dissolved oxygen and carbon dioxide inputs differ.
- This comparison was performed by Starling's developers. They saw the
  human paper before selecting the test. The initial private registration
  preceded execution. The [first public record](https://github.com/CorporalCupcake/starling-bench/commit/e1356b95b4fdd59ca3ecca78b5c027ad67277b1b)
  followed the first completed Pulse run. Competitor developers have
  not endorsed the setup. This is a retrospective research comparison.
  It cannot support treatment decisions.

## Reproduce the comparison

From this directory use Python 3.11 or later.

```sh
python3 -m unittest test_score
python3 score.py submissions/*.json > scores.json
cmp scores.json results/saline-v1.json
```

The [full result](results/saline-v1.json) includes per-endpoint errors,
signs, group summaries, every diagnostic and submission hashes. Verify
the [72 source fields](README.md#registration-1--12-december-2026) or
[rebuild the external submissions](adapters/README.md). The original
Starling engine is private. The public submissions and scorer allow
independent rescoring without engine access.

To enter a new model, follow the [protocol](protocols/saline-v1.json),
use the same units, retain the profile IDs and give a distinct name and
immutable release. Follow a submission's JSON shape. Use
`{"status":"failed","reason":"..."}` for a refusal, preserving warnings
and events if supplied. Then run `python3 score.py --external submissions/*.json your-model.json`.
The new entry is exploratory. Seeing these targets precludes a blinded test.
