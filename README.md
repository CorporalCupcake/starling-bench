# Starling Bench

**Can a simulator reproduce a change measured in people?** Each challenge
specifies the population, inputs, measurement times, outcome definitions
and scoring rule. A model can fail, refuse a case or remain untested.
The primary denominator stays visible in all three cases.

For research and education. These comparisons cannot establish clinical
safety, select treatment or predict an individual patient.

## Challenges

| Question | Population | Endpoints | Status |
| --- | --- | ---: | --- |
| [How does circulation change after saline?](physiology/README.md) | Two groups of 24 and 12 healthy adults | 12 paired changes | [Results](physiology/RESULTS.md) · No change 4/12, Starling 3/12, BioGears 2/12, Pulse 1/12. |
| [How do two treatments for elevated potassium compare?](trials/README.md) | 16 invented adults screened against HIGH-K criteria | 2 arm differences | [First forecast](trials/HIGH-K.md) issued before known readout. Both outcomes pending. |

## Check the observations

The [saline protocol](physiology/protocols/saline-v1.json) pins the study,
source file, data, model versions and rules. To verify all 72 numbers,
save the [open article XML](https://www.ebi.ac.uk/europepmc/webservices/rest/PMC468893/fullTextXML)
as `PMC468893.xml` and run

```sh
python3 physiology/verify_source.py PMC468893.xml
```

This check uses the Python standard library. A different source file
or mismatched table fails the check. A change to the article's XML can
alter its digest even when the figures are unchanged.

## Evidence and disclosure

- The historical article was available during design. The original
  registration preceded model runs in a private repository. Its public
  release followed the start of execution, including the first completed
  Pulse submission. The public commit cannot prove the earlier timing.
- Starling develops one of the models being compared. Use the same scoring
  rules for every submission. Competing models' developers have not
  reviewed or endorsed this evaluation.
- Each result concerns the named version and specific experiment.
  A short series of related outcomes cannot rank the models for medicine.
  Public results use aggregate observations and invented profiles.
  No participant records or proprietary engine source are included.
