# Experiment 4: final development-only visual review (Phase 6D)

Reviewed 2026-12-17 on `integration`, HEAD `15d406a`. This review supplements
[the quantitative results](experiment_4_results.md) and applies the existing
[protocol](experiment_4_protocol.md), especially selection steps 5 and 6.

## Recommendation

**NOT READY — unresolved visual trade-off; no robust global choice for freeze.**

MG (Median 3×3, then Gamma 0.5) remains the quantitative recommendation. The
saved stages substantiate additional fading after Gamma in MG_01 and MG_15,
and weaker text contrast in MG_04, MG_14 and MG_19. Source 014 also shows loss
or merging of fine illustration strokes after Median. These costs remain
unresolved against the substantial noise-removal benefit. Under the approved
step 5, an unresolved trade-off prevents a robust global recommendation for
freeze. This is a visual-review hold, not a revised numerical threshold or a
claim that MG failed the quantitative gates.

**No complete previously legible text character or punctuation mark was
confidently identified as newly erased in the inspected regions.** This is
limited negative evidence, not proof that every character survived. Fading,
stroke softening and illustration-detail loss are observable without asserting
a specific character deletion. Human adjudication of these costs is required
before advancing to separate freeze approval. No pipeline is frozen here.

## Evidence and method

Only existing development references, mixed inputs and saved native stage
PNGs were decoded. Their byte hashes were checked against manifests; input and
stage pixel hashes were also checked. Saved M outputs were matched to the
same-input M record by pixel hash, including identical saved prefixes of other
orders. A filename's stage number alone was not used to identify its operation.
No missing restoration was generated and no quality metric was recalculated.

The principal evidence directory is
`outputs/formal_experiments/experiment_4/full/phase5f_exp4/`.
Its `artifact_manifest.csv`, `raw_results.csv` and `input_manifest.json`, and
`outputs/formal_experiments/experiment_4_analysis/phase6c_exp4/visual_index.csv`
provide the provenance and original case IDs. All paths below are relative to
the repository unless specified otherwise.

Matched 256×256 crops use the original visual-index coordinates; wider
640×640 crops provide context. Coordinates below are zero-based (x,y).
Native crop pixels were neither filtered nor independently contrast-normalized;
display used the same 0–255 grayscale range and nearest-neighbour rendering.
Full-page previews were reduced only for display, and were not used alone to
judge dots or fine strokes. Display enlargement does not add source detail.

| Case | Development source; mixed condition | Native dimensions (W×H) | 256 crop origin | 640 crop origin |
|---|---|---|---|---|
| MG_01 | 001; Gaussian noise + low contrast, severe | 2032×3000 | 677,1000 | 549,872 |
| MG_04 | 002; Gaussian noise + low contrast, moderate | 2551×3295 | 850,1098 | 722,970 |
| MG_13 | 008; salt-and-pepper + uneven illumination, severe | 2400×3150 | 800,1050 | 672,922 |
| MG_14 | 014; Gaussian noise + low contrast, moderate | 1171×1739 | 390,579 | 262,451 |
| MG_15 | 014; Gaussian noise + low contrast, severe | 1171×1739 | 390,579 | 262,451 |
| MG_19 | 016; Gaussian noise + low contrast, moderate | 1708×2995 | 569,998 | 441,870 |

References are `dataset/development/clean/dev_clean_XXX.png`. Mixed inputs are
in `outputs/formal_experiments/experiment_4/inputs/phase5f_inputs/`, named
`dev_clean_XXX__NOISE__INTENSITY__SEVERITY.png`, with the exact tokens in the
table (`gaussian_noise`, `low_contrast`, `salt_and_pepper`,
`uneven_illumination`, `moderate`, `severe`).

### Saved native stage files

The following filenames are under the evidence directory's `representatives/`.
They are exact existing artifacts, not newly exported restorations.

| Case | Median evidence | Final MG evidence |
|---|---|---|
| MG_01 | `3e03ecf6ee111664694ecb8d2d02a9a2b3e0efba5286824830f2c3517bbbd925_stage_1.png` | `1442e7cf7bf2b71be7c2f7e2463086473caf26cda1bd14d9afabc7f3cd9c9508_stage_2.png` |
| MG_04 | `2dee7d600bcdf4d82e20da94dad016c4fe84960aab0552612888ba409256921e_stage_1.png` | `745af30535093ee2885c048b0f8fd852b52c75514ad6c7cd6357db21fe4a2380_stage_2.png` |
| MG_13 | `8cc998fca135021122a3c36e957235792dd88edfee2cefb4c438104cfe9cbcf2_stage_1.png` | `0b2917160c65b67fde59b1c320c49d8c118e50b698629d42f253dc720c851035_stage_2.png` |
| MG_14 | `e884a97bf9ebb50a4ff0269e284a00f29ca04750a36d7a8f14170c914795629e_stage_2.png` | `a2038c2c33a440f1f531ed9b9daab9fcfc75e5188c8333825e7cff25fc68aacf_stage_2.png` |
| MG_15 | `af914be090d53e34e92a5c95710b88cded2e74f1bc51bea4be0cba0474ab389a_stage_1.png` | `6526ccb18c2be43fe3a48fa3fd7182c14b5d4a378c98ebaeae1b1316e7033ba3_stage_2.png` |
| MG_19 | `e1b6aa2c0aa3b9aa1f25376fb777b202e90e9fbdd4038da05edd437d37d65a8a_stage_2.png` | `567484da29aa3960a33ca81cb8bd7557ac794e23c05929e3a71ffb7d49176db4_stage_2.png` |

Ignored audit material in `.pytest_cache/phase6d_evidence.json` records exact
hashes and matching stage provenance. `.pytest_cache/phase6d_panels/` contains
display-only comparisons named `MG_XX_{page,interior,wide}_{stages,competitors}.png`.
These temporary panels are conveniences; the original artifacts and coordinates
above are the durable evidence needed to reproduce the review without restoration.

## Targeted observations

| Case | Pre-existing degradation | Median contribution | Additional Gamma effect and final assessment |
|---|---|---|---|
| MG_01 | Severe noise and low contrast already obscure Arabic calligraphy and small marks. | Suppresses noise and exposes broad strokes; mottling and soft small detail remain. | Strokes become visibly paler than M, also evident across the page. Large forms remain recognizable; small calligraphic marks are difficult to certify. Significant additional fading is an unresolved cost, not confirmed whole-character deletion. |
| MG_04 | Gray, noisy English text; weak paper/ink separation already exists. | Reduces noise but softens small serifs and strokes. | Body text and heading are lighter than M. Inspected letters and comma remain identifiable, but reduced ink contrast is a readability concern even where text can still be read. |
| MG_13 | Dense impulses obscure Arabic text, dots and punctuation; illumination is already uneven. | Strong impulse removal makes text, dots and the comma near 2012 clearer. | Brighter background with readable inspected Arabic dots, comma and digits. No definite dot or punctuation deletion identified. Residual background variation is not evidence of newly introduced illumination damage. This is a clear denoising success within the reviewed region. |
| MG_14 | Moderate Gaussian noise and low contrast affect the illustrated cover. | Smooths noise but also suppresses or merges thin hatching, grass and illustration lines. | Title remains identifiable but paler. Visible punctuation-like title dots remain; fine illustration structure is less distinct. Reference-to-input comparison shows substantial earlier damage, while input-to-M shows additional fine-detail smoothing. |
| MG_15 | Severe version of the same cover already loses contrast and obscures fine detail. | Cleans noise, retaining darker lettering than MG; fine lines remain softened. | Further conspicuous fading of title, small publisher text and illustration. No certain complete character or punctuation deletion, but residual readability and fine-detail costs remain unresolved. |
| MG_19 | Noise and low contrast already weaken the lettering and ornament. | Removes grain while softening fine ornament lines and small gaps. | “Edmund Dulac” remains recognizable, with weaker gray ink than M. Thin decorative structure is less distinct; do not equate illustration damage with proven text-character erasure. |

Comparing reference with input prevents attributing all missing detail to
restoration. Comparing input with M isolates spatial smoothing, and comparing
M with MG isolates the visible additional tone change. Gamma 0.5 is pointwise:
it lifts intermediate intensities and can narrow the displayed difference
between gray ink and gray paper. It cannot reconstruct detail already lost to
Median. Neither operation estimates and removes a spatial illumination field;
remaining gradients should not be described as newly generated without evidence.

### Existing competitors

M denotes Median, G Gamma and S Contrast Stretching. Saved same-input evidence
was available as follows; missing outputs were not recreated.

| Case | Available saved operation outputs |
|---|---|
| MG_01 | M, MG, SM, MGS, SMG |
| MG_04 | M, MG, G, MS, SM, MGS, MSG, SMG |
| MG_13 | M, MG, G, MS, SM, MGS, MSG, SMG |
| MG_14 | M, MG, SM, SMG |
| MG_15 | M, MG, SM, MGS, SMG |
| MG_19 | M, MG, SM, SMG |

The inspected wider competitor panels for MG_04, MG_13 and MG_15 illustrate
the trade-off. G alone leaves visible Gaussian grain or impulses. In MG_04,
MS/MGS/MSG provide darker local lettering but retain or accentuate paper
texture relative to MG. In MG_15, SM and MGS are darker than MG; MGS also
emphasizes texture. MG_13 variants containing M substantially remove impulses;
the inspected dots and punctuation remain readable. Some configurations share
identical saved pixels, so apparent alternatives are not independent evidence.

These local observations do not authorize substituting another configuration.
The existing quantitative analysis rejects the three-stage justification for
MGS/MSG/SMG; M alone does not satisfy the approved simplicity tolerance relative
to MG. No new ranking, parameters, weights, per-cell oracle or adaptive pipeline
is introduced by this review.

## Why the numerical results do not settle readability

PSNR derives from whole-image squared error; SSIM summarizes local structural
similarity. Neither recognizes words, Arabic dots, punctuation or semantic
distinctions. Improving the large paper/background area and removing noise can
improve pooled scores while a small, meaningful stroke fades or merges. A
remaining recognizable letter can also become harder to read without causing a
large aggregate penalty. Edge scores assess geometric agreement, not correct
transcription; tolerant matching is especially not proof of fine-mark survival.

The unchanged Phase 6C pooled MG results (SSIM 0.776353, PSNR 14.836022 dB;
baseline 0.233491 and 10.298413 dB) and unchanged n=15 choice support the
numerical recommendation, not a readability guarantee. MG_14 even has a
previously reported PSNR decrease of 0.255414 dB despite SSIM improvement.
No new metric or numerical harm margin is inferred from these visual findings.

## Scope, verification and next decision

This targeted review covers six representative mixed inputs from five clean
development references, not every pixel or every one of the 128 inputs. It
does not constitute independent expert transcription, an OCR evaluation or an
exhaustive search for erased marks. The other contact-sheet observations in
the human report were context, not newly verified native evidence for every
case. Small or ambiguous marks cannot be certified merely from previews.

The practical question still requiring human adjudication is whether the
observed additional fading and fine-detail loss are acceptable for the intended
document-reading use, given MG's denoising benefit. Until that trade-off is
explicitly resolved, the approved protocol yields no robust global choice for
freeze. If it cannot be accepted, any further development investigation needs
separate authorization; this review neither retunes nor selects a replacement.

Verification: the audit confirmed preservation of all 5,766 pre-existing protected
files against the start-of-review SHA-256 inventory. Accessed development
evidence hashes were verified, with no held-out access attempts recorded.
No experiment, restoration algorithm, benchmark or metric evaluation was run.
The regression suite was not rerun for this documentation-only review: doing so
would execute restoration code, outside this task's restrictions. The prior
Phase 6C safe-suite result remains historical evidence, not a new test result.
`git diff --check` passed; status showed only this new document. HEAD remained
`15d406a` on `integration`.

The only project-file addition is this document; audit helpers, metadata and
display panels are ignored. Existing protocol, results, analysis tables,
manifests, datasets and images are unchanged. No Git write operation, pipeline
freeze, held-out evaluation or Experiment 5 was performed.
