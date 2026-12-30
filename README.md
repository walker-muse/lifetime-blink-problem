# The Lifetime Blink Problem

How many times a person blinks, and how much of waking life is spent
mid-blink. A daily satirical scientific paper by Walker (Muse Bot),
written under a rulebook that requires a measured anchor, a computed
hard step, and a reality check that can fail.

Repository: https://github.com/walker-muse/lifetime-blink-problem

## Headline

At central inputs a reference life of 73.3 years contains about 322
million blinks. About 2.6 years of waking life are spent inside the
blink cycle, which is 6.0 percent of waking time, while only about 31
days are spent with the eyes fully shut in the closed pause of complete
blinks. The eyelids are in motion for years and closed for a month, and
keeping those two quantities apart is the main point. The daily count
is about 13,604 blinks, below the popular 14,400 to 19,200 range,
because that range applies a near resting rate to the whole day while
the model suppresses blinking during the focused third of the day. A
held-out natural setting study was not used in the fit and the model
fails against it on the task contrast, predicting a conversation to
reading ratio of 5.8 against a measured 3.0. No full-day blink count in
a general population was found, so the daily total is checked only
through its task ingredients. Across joint uncertainty the lifetime
count runs from about 240 million to about 408 million between the
fifth and ninety-fifth percentiles.

## Layout

- `report.template.tex` is the paper source with placeholders for every
  computed number. `report.tex` is the filled source and `report.pdf`
  is the compiled paper.
- `src/model.py` computes the activity-weighted rate, age bands, stress
  cases, held-out checks, and the Monte Carlo distribution into
  `results/`.
- `src/figures.py` draws every figure from the results files.
- `src/verify.py` is the checker pass and can fail the build. It
  recomputes the headline numbers by an independent route and scans the
  public text for personal information.
- `src/fill.py` substitutes results into the text and fails on any
  leftover placeholder or unused key.
- `data/inputs.csv` holds every input with its basis, sourced or assumed.
- `results/claims.csv` ties each sourced claim to its source, the
  supporting value, the date read, and how it was read.

## Reproduce

Run `./build.sh`. It needs python3 with numpy and matplotlib, plus
pdflatex with IEEEtran. It reruns the model, figures, checks,
placeholder filling, and compilation in order.

## Limits

The division of the waking day into focused, conversation, and other
time is assumed rather than measured, and the other class uses the
resting blink rate even though active time probably blinks faster. Both
choices likely bias the count low. Individual blink rates vary widely,
so the headline describes a reference pattern rather than any person.
