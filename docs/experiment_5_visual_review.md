# Experiment 5 — final visual review observations

Phase 9, 2026-12-18. Frozen MG remains **Median 3×3 → Gamma 0.5**.
This document records the owner's supplied observations from eight existing
comparison sheets reviewed with AI assistance. The observations concern six
identified cases; sheet count is not a count of independent documents.
No reviewer identity, signature, OCR score or new human approval is asserted.
The earlier development-only approval of MG is distinct from final application
or held-out visual-review approval, which remains for the owner.

Only existing exported evidence is referenced. No original held-out image was
opened, no image was generated and no restoration or numerical evaluation was
repeated for this document. The PNG links below are the existing combined
comparison figures in the verified Phase 8D analysis, not newly produced images.

| Case / existing comparison | Supplied visual observations | Attribution and limits |
|---|---|---|
| [V60 — test_real_001](../outputs/formal_experiments/experiment_5_analysis/phase8d_exp5/figures/visual_V60.png), real Arabic manuscript | Background brightens. Weak strokes, dots and diacritics fade. No confidently confirmed deletion of an individual complete character or punctuation mark in the inspected crop. | The input is already degraded; increased fading is a restoration trade-off. Absence of a confidently identified deletion is not evidence of exhaustive preservation. No aligned clean reference exists. |
| [V61 — test_real_002](../outputs/formal_experiments/experiment_5_analysis/phase8d_exp5/figures/visual_V61.png), real newspaper | Small-text readability deteriorates after Median, with further contrast reduction after Gamma. Particularly visible in the right-hand column below CHRISTMAS. Large headings remain recognizable. | Comparing the saved input, Median intermediate and final output attributes additional deterioration to processing rather than merely to the original scan. No full-reference fidelity scores are valid. |
| [V17 — test_clean_004](../outputs/formal_experiments/experiment_5_analysis/phase8d_exp5/figures/visual_V17.png), severe salt-and-pepper + uneven illumination | Strong impulse-noise suppression; 1867 and adjacent dash remain recognizable. Residual gradient and segmentation of thin rules. | Gradient originates in the degradation and is not fully corrected. Thin-rule fragmentation must be inspected across input/intermediate/final; do not infer complete stroke preservation from noise removal. |
| [V26 — test_clean_005](../outputs/formal_experiments/experiment_5_analysis/phase8d_exp5/figures/visual_V26.png), severe Gaussian noise + low contrast | Partial denoising, residual mottling and weak digit/grid-line contrast. Gamma produces further fading. | Noise and low contrast pre-exist in the degraded input. Remaining mottling is incomplete restoration; additional smoothing/detail loss and Gamma fading are processing trade-offs. Do not label every missing-looking input feature newly erased. |
| [V06 — test_clean_003](../outputs/formal_experiments/experiment_5_analysis/phase8d_exp5/figures/visual_V06.png), severe Gaussian blur | Lost text sharpness is not recovered. Instructions and transcript request fade further. | Blur is already present; MG does not deblur. Additional fading is distinct from the initial loss of sharpness. |
| [V09 — test_clean_004](../outputs/formal_experiments/experiment_5_analysis/phase8d_exp5/figures/visual_V09.png), clean control | Unnecessary processing weakens horizontal rules; digits and dash remain recognizable. | This is clean-image deterioration, not correction of a synthetic degradation. It supports the documented warning against unnecessary processing. |

Full case IDs use prefix `full__exp5__` and suffix `__MG`:

| Visual ID | Case ID between prefix and suffix |
|---|---|
| V60 | `test_real_001__real__unpaired__none` |
| V61 | `test_real_002__real__unpaired__none` |
| V17 | `test_clean_004__mixed__salt_and_pepper+uneven_illumination__severe` |
| V26 | `test_clean_005__mixed__gaussian_noise+low_contrast__severe` |
| V06 | `test_clean_003__single__gaussian_blur__severe` |
| V09 | `test_clean_004__clean__none__none` |

The [saved visual figure index](../outputs/formal_experiments/experiment_5_analysis/phase8d_exp5/visual_figure_index.csv)
records exact case IDs and existing native-stage/page/detail/boundary paths.
It remains unchanged. Earlier assistant observations in the analysis remain
historical evidence; this document does not overwrite them.

PSNR and SSIM measure fidelity to an aligned reference, not reading performance.
Large backgrounds can dominate aggregate fidelity while sparse dark strokes,
Arabic dots, punctuation or thin lines lose contrast. Tolerant Edge F1 can also
accept nearby matches despite fine-detail loss. Improved metrics therefore do
not guarantee improved readability. Neither real document has an aligned clean
reference, and no OCR or exhaustive page-level character audit was performed.

The observations support the existing limited claim: MG can strongly suppress
impulse noise and improve tested mixed conditions, while harming fine text,
blurred text and clean images. They do not justify tuning, adaptive selection,
reselection or a claim of universally optimal/lossless restoration. Final human
application review is pending; no further pipeline freeze or held-out processing
is performed in Phase 9.
