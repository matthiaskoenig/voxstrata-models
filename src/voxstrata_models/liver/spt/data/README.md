# Data of the SPT model

## `mouse_cyp2e1_profile.csv`

The measured CYP2E1 zonation profile of the mouse liver, the mean profile of the
three control mice (0 mg/kg APAP) of the acetaminophen study, read from whole
sections of the CYP2E1 immunostaining (604 lobules on three sections) at the
forty positions of the pattern scan of the liver cell model
(`simulations/spt_liver_zonation_patterns.py`, `numpy.linspace(0, 1, 40)`).
The readout is the CYP2E1 zonation profile of 9 November 2026 of the image
analysis of the study (`2026-11-09_cyp2e1_zonation_summary.pdf`), its steps:

1. the scanned slide is split into its two stain colours and the brown (the
   antibody stain) is measured every 1.8 µm against the clear glass of the slide
2. a kernel estimate of the brown, blurred with a 50 µm Gaussian over tissue
   only, forms hills around the central veins and valleys around the portal
   fields
3. the hilltops are the central points, the valley bottoms the portal points,
   and a watershed from the hilltops splits the tissue into lobules, one per
   hilltop
4. the position is `p = dp / (dp + dc)` (Albadry et al. 2024), with `dp` and `dc`
   the distances to the nearest portal and the nearest central point
5. tissue within 200 µm of the section edge and within 12 µm of a vessel opening
   is left out
6. the brown of a point is set against its 500 µm surroundings (palest tenth 0,
   darkest tenth 1), which evens out most of the uneven staining over a slide
7. the curve of a mouse is the mean over all its points with the same position
8. the curve of a mouse runs from 0 at its portal end to 1 at its top, and the
   three curves are averaged

The columns:

- `position`: the position `p` of step 4, with 0 periportal and 1 perivenous,
  i.e. the `position` of the liver model
- `shape`: the mean profile of the three mice in [0, 1], the measured curve and
  the data of pattern 6
- `shape_sd_lobules`: the standard deviation between the single lobules, about
  0.12 (empty at `position` 0 and 1, where a lobule contributes only the one
  point of its valley or of its peak)
- `shape_se_animals`: the standard error between the three mice, about 0.013,
  i.e. how uncertain the mean curve is; the lobules of one mouse are not
  independent, so this is the uncertainty of the profile
- `protein`: the measured curve scaled to the protein content of the constant
  pattern on the lobulus of the readout, which the model does not use since its
  patterns are normalized to a maximum of 1 (see below)
- `n_lobules`: the lobules which contribute to the position
- `tissue_share`: the share of the measured tissue at the position
- `model_lobule_area_share`: the share of the area of the lobulus of the readout
  at the position, a hexagon with a central vein of radius 0.082 R and portal
  vessels of radius 0.054 R at its corners (R: center to corner)

## Pattern 6: the CYP2E1 profile of the liver cell model

Pattern 6 is this profile as one equation, the Hill rise of the sharp perivenous
pattern 2 minus its periportal value, so that the protein is 0 at the periportal
pole (`zonation.cyp2e1`):

```
profile(p) = 1/(1 + K^n) - (1-p)^n / ((1-p)^n + K^n),  K = 0.5847, n = 1.954
```

- `K` and `n` are fitted to the measured mean (`shape`). `K` is in the perivenous
  distance `1-p`: the Hill is half maximal at `p = 1 - K` = 0.415 and the profile
  reaches half of its rise at `p` = 0.555, where the measurement rises most
  steeply. Pattern 2 (`K` = 0.25, `n` = 10) is almost a step at `p` = 0.75.
- The fit of the readout is off the measured mean by 0.013 (root mean square)
  and by at most 0.024 on the 0 to 1 scale of `shape`, i.e. within the
  uncertainty of the mean curve (`shape_se_animals`); it keeps its amplitude
  free and reaches 1.016 at the perivenous pole. The pattern instead is
  normalized to a maximum of 1 (below), which leaves it off the measured curve
  by 0.015 (root mean square) and by at most 0.029.
- The readout also states the equation with the amplitude 1.758714, which gives
  it the protein content of the constant pattern on its hexagon lobulus
  (`pattern_6.txt` of the readout). The model does not use it: its patterns
  carry no content, they are normalized to a maximum of 1.

## The normalization

The protein of every zonation pattern of the liver cell model lies in [0, 1]
(`src/voxstrata_models/liver/spt/models/zonation.py`): the random pattern draws in [0, 1],
the patterns of a profile are normalized to a maximum of 1. The CYP2E1 profile
is divided by its perivenous value `1/(1 + K^n)` = 0.7405, which the subtracted
periportal value of the Hill leaves it with, so that its perivenous end is 1:

```
protein(position) = profile(position) / profile(1)
                  = 1 - (1 + K^n) * (1-p)^n / ((1-p)^n + K^n)
```

`tests/models/test_tpm_spt.py` checks the patterns of the created SBML: the
maximum of every pattern of a profile is 1, and the CYP2E1 pattern is the fitted
Hill and follows the measured profile.
