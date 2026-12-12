# HIGH-K · Two outcomes to predict

[Read the first forecast and exclusions](HIGH-K.md) · Both trial outcomes pending.

Will the glucose-only arm have fewer participants with low glucose? How
much will potassium fall compared with the insulin–dextrose arm? We are
registering [the experiment](protocols/high-k-v1.json) before generating
either estimate. It is a small, conditional test of one research model.
These are experimental inputs from a trial, never treatment instructions.

The [HIGH-K protocol](https://doi.org/10.1080/07853890.2026.2701477)
(ACTRN12625000617460) reports 24 of 95 planned enrolments. It anticipates
recruiting through September 2027. We found no arm results at registration.
We have no live enrolment information or affiliation with the trial.

## Population and care

The [published methods](https://pmc.ncbi.nlm.nih.gov/articles/PMC13417643/)
define eligibility in Table 1, treatment in Intervention, measurements in
Table 2 and analysis in Statistical considerations. We use the start of bag 1 as
time zero even though bag 2 is still running at two hours.

* The 16 profiles cross two ages, two sexes, two height–weight pairs and
  two initial potassium loads. All have advanced kidney disease and no
  diabetes. The loads are design values. The higher one was selected on
  earlier [adult studies](https://doi.org/10.1371/journal.pone.0154963).
  This grid has no claim to represent the trial population.
* Screen after six hours of simulated illness. Apply the table's potassium,
  glucose, heart rate and systolic pressure limits. Restrict to sinus rhythms
  as a conservative proxy for stability. Assume enrollment criteria such as
  clinician agreement, consent and absence of prior treatment. Publish
  counts by potassium stratum, sex and age. Other diseases, repeat visits
  and unmeasured eligibility criteria remain outside this experiment.
* Run each eligible profile under both assignments. No food or oral fluid.
  Use parallel administration for the components of the mixed first bag.
  Both groups get the protocol's calcium and salbutamol. Start both with
  bag 1 and use the same ten-minute duration, a modelling choice since
  their timing is flexible. Model the calcium amount without its carrier.
* Hold other care fixed. In the trial, staff may intervene on deterioration
  or lack of potassium response and can start dialysis. We cannot reproduce
  that discretion. Report how often potassium has failed to fall at two
  hours. Report arrests and all run failures. No resampling, rescue rule
  fitted to outcomes or removal of difficult cases.

## Scoring plan

| Endpoint | Prediction for each arm | Difference |
| --- | --- | --- |
| Hypoglycaemia | Share with glucose below 3.9 mmol/L at least once at hours 1 through 6, sampled hourly | Glucose-only minus insulin–dextrose, as a proportion |
| Potassium reduction | Mean of baseline minus two-hour potassium | Same order, in mmol/L |

Use simulated concentrations as proxies for the bedside glucose and serum
potassium assays. Hourly readings can miss events between measurements.
Give the arm means and paired contrasts with the range across profiles.
Ranges describe variation across inputs. They have no calibrated coverage.
A positive potassium contrast favours glucose-only. We do not infer
non-inferiority from the simulated contrast. The actual trial uses the
lower limit of its confidence interval for that decision.

The goal is **2 of 2**. For each endpoint compare the frozen point
prediction to the first eligible public primary modified intention-to-treat
analysis. Use its published between-arm 95% confidence interval and point
estimate. Reverse signs and interval limits together when needed. Convert
percentages to proportions. Count one hit only if the sign agrees (zero
is a separate category) and the prediction is inside the closed interval.
Report absolute error even on a hit. No interval reconstruction from
separate arm summaries. Missing predictions, incompatible definitions and
absent intervals earn no credit. Keep pending outcomes separate from
measured misses. Report whether both predictions preceded public readout.

Dates come from the public registration, prediction and results records.
Keep the first submission visible with its model revision, protocol hash,
failures and evidence of timing. Any revision is a new experiment.
