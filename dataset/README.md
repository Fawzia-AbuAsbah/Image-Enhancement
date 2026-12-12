# Document corpus for Task 1

This frozen selection supports classical document processing. Each image
represents a distinct work. Future synthetic variants inherit the parent
document ID and split and must stay outside this directory.

| Directory | clean/ | real_degraded/ |
| --- | ---: | ---: |
| development/ | 16 | 4 |
| testing/ | 8 | 2 |

Use development for design and tuning. Only necessary curation and structural
verification of testing were performed. Reserve testing for a separately
authorized evaluation. Never use it for parameter choice or method comparisons
during development. The review ZIP intentionally omits the testing rasters.
Run the full checks in the repository.

## Why the selection changed

The first development selection had 14 title pages, 15 mostly sparse pages
and no blank forms. A one-time revision before algorithm work replaced ten
clean development pages and three clean testing pages. The original six real
degraded pages remain unpaired. Stains, weak contrast, banding and edge damage
are observations, not known acquisition histories. Missing paper and lost
characters may be beyond the capabilities of planned filters.

The [refinement log](../outputs/dataset_review/refinement_log.csv) connects
every previous work and source hash to the current record. IDs name dataset
slots. Use document_id and source_sha256 to distinguish versions. All retained
works kept their IDs and splits. The small historical timetable was replaced
because of broken fine strokes. The Arabic Quran folio has slight paper
variation but solid connected strokes. Treat it as a conditional manuscript
reference. Clean means legible with no substantial impairment, not necessarily
pristine. The Coptic prayer book is in Arabic, confirmed by reading its Arabic
sentences, including the line about the third day. The Schedule LEP page
contains both Arabic and Persian.

Development now has seven historical title pages, three academic text pages,
two manuscripts, two forms, two pages of tables, a technical diagram,
an Arabic public information page, an Arabic report page and one newspaper.
Sixteen pages are English and four Arabic. The full collection has 23 English,
five Arabic, one Arabic and Persian, and one Latin page. The activity log
preserves the initial selection and duplicate review as historical entries.

## Provenance and reuse

Consult each row of [metadata](metadata.csv) before reuse. Keep its credits,
rights notice, original links, page and grayscale conversion information with
redistributed excerpts. The contact sheet uses reduced copies for review only.

- Seventeen historical rasters have individual public domain statements on
  Wikimedia Commons. Page-specific permission notices sometimes refer to US
  expiry. Check local terms for the intended reuse. No blanket collection
  license is assumed. Three David Rumsey candidates with conflicting
  noncommercial wording were excluded during the first selection.
- Six PLOS articles have individual copyright notices. Hart et al. use CC0.
  Sandve et al. specify Creative Commons Attribution without an explicit version
  in the reviewed HTML notice. Four others link to CC BY 4.0. See the article
  URLs for the authors and conditions. Figures are part of the cited articles.
- Six IRS pages use official agency instructions, tables and unfilled forms.
  See [IRS reproduction guidance](https://www.irs.gov/irm/part21/irm_21-003-006)
  and [17 USC 105](https://uscode.house.gov/us/usc/t17/s105/).
  No personal entries were present. These are research samples, not filing copies.
- World Bank. 2019. World Development Report 2019: The Changing Nature of Work.
  Washington, DC: World Bank. doi:10.1596/978-1-4648-1328-3. Arabic edition,
  PDF page 31, rights on PDF page 6. [CC BY 3.0 IGO](https://creativecommons.org/licenses/by/3.0/igo/).
  This is an adaptation of an original work by the World Bank. Views and
  opinions expressed in the adaptation are the sole responsibility of its
  author and are not endorsed by the World Bank.

## Selection and fixed allocation

Group by underlying work first. Keep one page per work across versions.
Selection was purposive, with no enhancement trials. Replay the original
slot draw using Python 3.13.14 and one random.Random(42) instance. In order,
draw randrange(3) once for each clean stratum 1 through 8, then randrange(2)
for degraded strata 9 and 10. The selected zero-based position is testing.
Both positions in stratum 11 stay in development. The test positions are
2, 0, 0, 2, 1, 0, 0, 0, 0, 0. Other positions are development.

Strata are historical allocation blocks, no longer topical categories.
Replacement works were deliberately assigned to vacated slots for coverage,
not drawn randomly from search results. No redraw or transfers took place.
Testing gained a bilingual instruction sheet, a distinct blank form and
scientific prose with a table. Do not reshuffle the frozen selection.

## Image preparation

Original downloads were hashed before decoding. Use Python pathlib and
Pillow for Unicode paths. Native rasters retain size and orientation.
Keep L values, composite RGBA over white and convert RGB to Pillow L.
For the Tempest 16-bit PNG, Pillow retained the high byte, verified against
native decoding. Other retained rasters were 8-bit per channel.

The 13 PDFs were rendered locally with Windows.Data.Pdf. Open the file with
PdfDocument.LoadFromFileAsync, select GetPage(pdf_page - 1) and use
PdfPage.RenderToStreamAsync with PdfPageRenderOptions. For each dimension
set the destination to round(page.Size in DIPs * 240 / 96). Composite
the resulting RGBA over white and convert to L. A PDF page has no native
pixel dimensions. The first rendered grid supplies width and height.
Store a lossless single-frame 2D uint8 PNG. No cropping, restoration,
contrast adjustment or subsequent resampling was applied. Font rendering
can vary with OS versions. The checked PNG hashes define this snapshot.

## Metadata and validation

UTF-8 metadata.csv has one record per page.

- image_id, document_id and file_path identify the slot, work and dataset-relative PNG.
- split, image_type, document_type, language, stratum and position describe allocation.
- source_name, source_url, download_url, attribution, access_date, license,
  license_url and rights_statement give provenance. Some links go directly
  to the relevant page of an official PDF. Unknown server filenames are marked.
- original_filename, original_format, source_kind and source_sha256 identify
  downloaded bytes. original_width and original_height are NA for PDFs.
  pdf_page (one-based), render_dpi and renderer are NA for native images.
- width, height, dtype, degradation_notes, preprocessing_notes and sha256
  describe the working file. Original downloads are outside the repository.

From the project root run `.\.venv\Scripts\python.exe -m pytest tests/test_dataset.py -v`.
The manifest covers raw bytes of metadata.csv and all 30 PNGs. The
`dataset/metadata.csv -text` attribute prevents automatic Git line-ending
conversion. Editing the CSV can still change its digest. The refinement
log and development audit live outside the frozen image directory.

Compare original and working SHA-256, document IDs and decoded pixel digests.
For screening only, area-sample to 64 by 64, take the leading 16 by 16 DCT
block, exclude DC and threshold at its median. Investigate Hamming distances
of 36 or fewer among 255 bits. The revised minimum was 76 across 435 pairs.
This heuristic may miss crops or extensive transformations. Offline tests
check recorded original hashes for uniqueness, not live download availability.

The [audit](../outputs/dataset_review/dataset_quality_audit.csv) separates
measured statistics from subjective visual assessments. The [sheet](../outputs/dataset_review/development_contact_sheet.png)
shows development only. Rights, classification and visual suitability require
human review. The sample is small and English-heavy. Digitally rendered pages
are cleaner than typical scans. Do not generalize results to every acquisition
condition. Numerical text in published source pages is original source content,
not project measurements.
