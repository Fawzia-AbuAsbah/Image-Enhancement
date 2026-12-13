# DocuRestore | Task 6 browser verification

The local Python 3.13.14 environment ran Streamlit 1.68.0 on loopback port
8501. HTTP GET / returned 200 and /_stcore/health returned ok. Headless Chrome
used a dedicated temporary profile. Browser interactions and captures used
the local DevTools protocol through Node. Neither tool is an app dependency.
Images in this folder are browser screenshots taken at different viewport
sizes and scroll positions. Only project development pages and an artificial
document were used. No desktop or personal files were captured.

## Observed workflows

1. [Overview](overview.png) showed the full repository inventory. Opening
   [Studio](studio.png) and explicitly running Median 3 on the existing
   moderate impulse version of dev_clean_002 produced a 2551 by 3295 output.
   Downloaded final.png matched the approved filter pixel for pixel. One
   observed filter call was 2.5029 ms. With no reference the
   [unavailable state](unavailable.png) still showed time and exports.
2. Added Gaussian 3 with auto sigma after Median 3 and viewed the first
   [intermediate](intermediate.png). Moving Median down invalidated the
   previous output. Reran Gaussian then Median and downloaded processing.zip.
   The first intermediate and final PNGs matched independent calls exactly.
   The review copy records 4.1815 and 2.7621 ms for these two calls.
3. In [Lab](lab.png), applied moderate salt-and-pepper to dev_clean_008,
   amount 0.05, salt ratio 0.5, local seed 42. Explicitly chose the original
   as reference and transferred to Studio. Median 3 produced
   [these metrics](metrics.png). SSIM went from 0.398043 to 0.992238,
   PSNR from 16.061081 to 29.419392 dB. The filter took 2.6264 ms.
   This seed differs from the Task 2 per-document effective seed. Custom
   Gaussian blur at size 11 and sigma 1.5 also ran successfully.
4. Uploaded a new synthetic RGB text page via the browser file input.
   The downloaded ZIP passed CRC and final.png decoded as 490 rows by
   820 columns of uint8. No dataset entry was created.
5. Filtered the [dashboard](dashboard.png) to severe salt-and-pepper.
   All nine downloaded rows matched the approved CSV using pandas.
   Median 3 mean SSIM was 0.976842 to six places. Inspected a
   [success](example.png) and a [failure](failure.png), and opened
   [Methodology](methodology.png). A 920 px viewport initially truncated
   counts. The [revised layout](narrow.png) wraps them into two rows.
6. Supplied a 300 by 180 reference for the 820 by 490 page. The
   [warning](mismatch.png) blocked reference scoring. Replacing the input
   cleared alignment confirmation. Clear file returned to the empty state.

## Scope

The 39 new tests cover service contracts and Streamlit AppTest navigation,
settings, invalidation, transfer and missing-demo behavior. Browser runs
supplement them with real uploads and downloads. All 135 repository tests
passed. The existing verifier checked 240 variants with 15 replays. CE2
read-only verification checked 960 records, 4320 samples, 26 tables and six
representative evaluations. No official benchmark was rerun.

Timing observations are individual filter calls. They exclude preparation,
page redraw, metrics and encoding. No peak memory, network latency or browser
frame-rate measurements were made. Browser QA sampled Chrome desktop and a
narrower viewport. It did not exhaust all formats, devices or combinations.
The automated browser driver and temporary files are outside the project.
