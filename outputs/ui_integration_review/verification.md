# Phase 4 browser checks

Headless Chrome with an isolated profile, a real Streamlit server and Node
DevTools automation on Windows. The loopback server on 8524 returned HTTP
200 and health "ok". The refreshed build on 8525 also returned 200 for
both endpoints. Only development documents and a generated paper-like
fixture were supplied. Desktop viewport 1440 × 1040, narrow 390 × 844.
These are browser captures at several positions, with the Streamlit sidebar
hidden automatically at narrow width. Captures were visually inspected for
overlap and clipping. Main scroll width minus client width was zero at all
captured positions. Long content still needs vertical scrolling.

| Check | Executed workflow | Captures (PNG stems) |
|---|---|---|
| A | Run median twice on the moderate impulse demo 002 at native size | spatial, unavailable |
| B | Upload synthetic.png, add gamma 0.75 and NumPy equalization after median 3, compare stage 2, prepare and download ZIP | mixed, gamma, intermediate |
| C | Replace equalization with Gaussian low-pass, enter 18 FFT bins and run | cutoff |
| D | Analyze Studio input, choose row and column zero and 8-connectivity | analysis, distribution, neighborhood |
| E | Compare NumPy with OpenCV on the selected image, inspect the mapping | equalization, mapping |
| F | Gaussian high-pass on the Studio input at 12 bins, inspect signed detail and download a separate ZIP | spectrum, highpass |
| G | Apply moderate salt-and-pepper to the synthetic upload, transfer without a reference then repeat with explicit clean consent and run median | degradation, metrics |
| H | Upload a new 640 × 800 grayscale fixture without a reference, run, compare distributions | studio_histograms, gamma |
| I | Reject a malformed PNG and separately confirm a mismatched reference (dev_real_004) | invalid, mismatch |
| J | Open development dashboard and teaching notes including convolution | overview, dashboard, methodology, convolution |
| K | Change gamma after export and verify output and download disappear. Change cutoff between runs, verify diagnostic output and ZIP disappear. Reject zero cutoff | gamma, cutoff, highpass |
| L | View editor and comparison at 390 px | narrow, narrow_result |

The automated driver retrieved actual Streamlit download payloads by intercepting
the browser's temporary download link and fetching its URL. Standalone replay
matched all three intermediates and final pixels, each stored digest, timing
order and missing scores. All four diagnostic previews, signed sample window
and extrema matched. The review ZIP includes these two files under evidence.

Application memory was sampled via Get-Process on the 8524 Streamlit PID
using WorkingSet64 and PeakWorkingSet64, in bytes. The first build was
measured before adding the small signed sample table and final control text.
The final mixed and frequency workflows, exports, histogram and mismatch
checks were repeated on 8525. Each application peak is cumulative over the
process lifetime, excluding Chrome. Samples labeled release follow an edit
that clears the output. Elapsed milliseconds include browser waiting and are
approximate. The first median sample also includes a process query. One
repeat median timestamp started too late and is omitted. The app was cleared
afterwards. No cross-user load or prolonged soak was tested.

For the separate Windows service measurements each size had a fresh Python
process with two sequential Gaussian high-pass calls (12 and 24 bins), ZIP
creation and release. GetProcessMemoryInfo reported current and lifetime
peak bytes. The initial sample follows decoding. elapsed_s ends before ZIP
creation. Peak values include earlier allocations. See measurements.json
for raw values. Memory returned to the allocator need not immediately leave
the process working set.
