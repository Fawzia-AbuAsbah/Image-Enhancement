# Document Image Enhancement and Restoration System

**Digital Image Processing — Semester Project**

**Student: Fawzia Abu Asbah**

## Task 1: Image Analysis

### 1. Objective

The objective of this task is to analyze the basic characteristics of document images before applying enhancement and restoration techniques.

### 2. Sample Image Preparation

Five temporary grayscale images were generated using Python, NumPy, and OpenCV:

- Clean document.
- Dark document.
- Low-contrast document.
- Document with Gaussian noise.
- Document with uneven illumination.

All images have a resolution of 700 × 900 pixels, an 8-bit depth, and a total of 630,000 pixels.

These images are temporary development samples derived from one synthetic reference document. They are not counted as five distinct source images in the final dataset.

### 3. Image Analysis Implementation

The image analysis module implements the following operations:

- Grayscale image loading.
- Image dimensions and pixel count.
- Minimum and maximum intensity.
- Intensity range.
- Mean intensity.
- Standard deviation.
- Histogram calculation using NumPy.
- 4-neighborhood and 8-neighborhood.
- 4-adjacency and 8-adjacency.
- Image boundary handling.
- Automatic saving of analysis results.

### 4. Experimental Results

| Image | Minimum | Maximum | Range | Mean | Standard Deviation |
|---|---:|---:|---:|---:|---:|
| Clean | 0 | 255 | 255 | 246.23 | 42.37 |
| Dark | 0 | 102 | 102 | 98.48 | 16.99 |
| Low Contrast | 85 | 174 | 89 | 170.93 | 14.83 |
| Noisy | 0 | 255 | 255 | 236.68 | 42.13 |
| Uneven Illumination | 0 | 255 | 255 | 154.55 | 61.18 |

### 5. Results Interpretation

The clean document has a high mean intensity because most of its background is white.

The dark document has a reduced maximum intensity of 102, indicating poor illumination.

The low-contrast document has an intensity range of only 89, indicating reduced separation between text and background.

The noisy document maintains the full intensity range despite the presence of noise.

The unevenly illuminated document has the highest standard deviation because its brightness varies across different regions.

These results demonstrate that a wide intensity range or a high standard deviation does not necessarily indicate good image quality.

### 6. Pixel Neighborhood and Adjacency

Both 4-neighborhood and 8-neighborhood were implemented with explicit image boundary handling.

For adjacency analysis, the intensity set V was defined as values from 0 to 127 to represent dark document pixels.

The implementation was evaluated using a manually defined 3 × 3 matrix. An additional function was implemented to extract and analyze a 3 × 3 neighborhood from a document image.

### 7. Unit Testing

The image analysis module was tested using Pytest.

- Total tests: 16
- Passed tests: 16
- Failed tests: 0
- Execution time: 2.26 seconds

The tests verify image statistics, histogram accuracy, neighborhood extraction, adjacency conditions, boundary handling, invalid inputs, image loading, and output file generation.

### 8. Output Files

Analysis results are stored in `outputs/fawzia/analysis/`.

The module generates PNG visualizations, CSV histogram data, and JSON statistics.

### 9. AI Assistance Disclosure

ChatGPT was used to assist with implementation, code explanations, debugging, and documentation. The code was executed and tested locally, and the reported numerical results were obtained from actual program execution.

---

## Task 2: Intensity Transformations

### 1. Objective

The objective of this task is to improve document brightness and contrast using classical intensity transformation techniques and investigate their effectiveness under different degradation conditions.

### 2. Implemented Techniques

#### Gamma Correction

Gamma correction was implemented using NumPy according to the power-law transformation:

s = 255 × (r / 255)^γ

Five gamma values were evaluated: 0.5, 0.8, 1.0, 1.5, and 2.0.

Gamma values below 1 increase image brightness, while values above 1 decrease brightness. A gamma value of 1 preserves the original image.

#### Contrast Stretching

Contrast stretching was implemented using the minimum and maximum intensity values:

s = 255 × (r − r_min) / (r_max − r_min)

The implementation expands the existing intensity range to 0–255 for nonconstant images.

Constant images are handled separately to prevent division by zero.

### 3. Implementation Properties

Both techniques were implemented using NumPy without relying on predefined OpenCV enhancement functions.

The implementation ensures:

- Grayscale image validation.
- uint8 input and output.
- Preservation of image dimensions.
- Intensity values within the range of 0–255.
- No modification of the original input image.
- Rejection of invalid gamma values.
- Consistent visualization scales for before-and-after comparisons.

### 4. Experimental Results

The following results were obtained from the temporary development images.

| Method | Dark Document Mean | Low Contrast Mean | Uneven Illumination Mean |
|---|---:|---:|---:|
| Original | 98.48 | 170.93 | 154.55 |
| Gamma 0.5 | 156.34 | 208.85 | 192.84 |
| Gamma 0.8 | 118.97 | 185.20 | 168.19 |
| Gamma 1.0 | 98.48 | 170.93 | 154.55 |
| Gamma 1.5 | 62.53 | 140.62 | 127.76 |
| Gamma 2.0 | 39.35 | 115.68 | 108.32 |
| Contrast Stretching | 246.19 | 246.20 | 154.55 |

### 5. Results Interpretation

**Dark Document**

Gamma correction with γ = 0.5 increased the mean intensity from 98.48 to 156.34. The maximum intensity increased from 102 to 161, improving the visibility of the document.

Contrast stretching expanded the intensity range from 0–102 to 0–255.

**Low-Contrast Document**

Contrast stretching expanded the original intensity range of 85–174 to 0–255. This improved the separation between the text and the background.

The strong visual improvement is consistent with the linear transformation used to generate this particular degraded image.

**Uneven Illumination**

Contrast stretching did not change the image because its original intensity range already covered 0–255.

This demonstrates a limitation of global intensity transformations when dealing with spatially varying illumination.

### 6. Failure Cases and Limitations

- Gamma values greater than 1 further darkened the already dark document.
- Contrast stretching could not correct the uneven illumination in the tested image.
- Increasing mean intensity does not necessarily indicate improved image quality.
- Global intensity transformations cannot independently adjust different image regions.
- Visual improvements alone are insufficient to establish the best enhancement technique.

A final quantitative comparison using PSNR and SSIM will be performed during the controlled experiments on the shared development dataset.

### 7. Unit Testing

The intensity transformation module was evaluated using Pytest.

| Test Category | Passed | Total |
|---|---:|---:|
| Gamma Correction | 10 | 10 |
| Contrast Stretching | 4 | 4 |
| Output Properties | 3 | 3 |
| Input Validation | 5 | 5 |
| Histogram and Output Saving | 3 | 3 |
| Total | 25 | 25 |

All 25 tests passed in 2.00 seconds.

A combined regression test was also performed on the Image Analysis and Intensity Transformation modules.

- Total tests: 41
- Passed tests: 41
- Failed tests: 0
- Execution time: 3.74 seconds

### 8. Generated Outputs

A total of 18 processed images and 18 comparison figures were generated.

The comparison figures contain the original image, processed image, original histogram, and processed histogram.

All 36 files are stored in:

`outputs/fawzia/intensity/`

### 9. Current Status

The intensity transformation implementation and preliminary testing are complete.

The final evaluation and parameter selection will be performed using the shared development dataset before the final pipeline is frozen.

### 10. AI Assistance Disclosure

ChatGPT assisted with implementation, algorithm explanations, test design, and documentation. All reported experimental values and test results were obtained from actual local execution.

---

## Task 3: Histogram Equalization From Scratch

### 1. Objective

The objective of this task is to implement histogram equalization from scratch using NumPy, verify its correctness against OpenCV, and investigate its effectiveness under different document degradation conditions.

### 2. Algorithm Implementation

The histogram equalization algorithm was implemented using the following steps:

1. Calculate the image histogram.
2. Calculate the Probability Distribution Function (PDF).
3. Calculate the Cumulative Distribution Function (CDF).
4. Construct the intensity mapping using CDF normalization.
5. Apply the mapping to all image pixels using a lookup table.
6. Return the equalized grayscale image.

The implementation uses the following intensity mapping equation:

s = round(255 × (CDF(r) − CDF_min) / (1 − CDF_min))

The normalized CDF formulation was selected to make the implementation comparable with OpenCV's histogram equalization method.

Constant images are handled separately to prevent division by zero.

### 3. Implementation Properties

- Implemented from scratch using NumPy.
- No predefined histogram equalization function is used in the custom implementation.
- Supports grayscale uint8 images.
- Preserves image dimensions.
- Maintains the intensity range of 0–255.
- Does not modify the original image.
- Handles constant images and invalid inputs.
- Uses vectorized intensity mapping.

### 4. OpenCV Verification

The custom implementation was compared against `cv2.equalizeHist()` using five temporary development images.

| Image | Original Range | Equalized Range | Matching Percentage | Maximum Difference |
|---|---|---|---:|---:|
| Clean Document | 0–255 | 0–255 | 100% | 0 |
| Dark Document | 0–102 | 0–255 | 100% | 0 |
| Low Contrast | 85–174 | 0–255 | 100% | 0 |
| Noisy Document | 0–255 | 0–255 | 100% | 0 |
| Uneven Illumination | 0–255 | 0–255 | 100% | 0 |

A total of 3,150,000 pixels were compared across the five images.

- Different pixels: 0
- Maximum absolute difference: 0
- Mean absolute difference: 0
- Matching percentage: 100%

These results demonstrate complete agreement between the custom NumPy implementation and OpenCV for the tested development samples.

This agreement verifies implementation consistency but does not establish enhancement quality.

### 5. PDF, CDF, and Intensity Mapping

The PDF of the low-contrast document shows a dominant peak at intensity 174, corresponding to the document background.

The CDF increases sharply at this intensity because most image pixels belong to the background.

The resulting intensity mapping transforms the background to 255 while mapping most text and intermediate edge intensities to relatively low values.

Histogram equalization does not necessarily produce a perfectly uniform histogram because digital images have discrete intensity levels and repeated pixel values.

### 6. Visual Results and Interpretation

#### Low-Contrast Document

Histogram equalization expanded the intensity range from 85–174 to 0–255.

The resulting document has a white background and darker text, improving visual separation between the foreground and background.

However, the compression of intermediate intensity levels may reduce fine grayscale transitions around character edges.

#### Uneven Illumination

Histogram equalization redistributed the intensity values but did not eliminate spatial variations in illumination.

The darker region became more pronounced, reducing text readability in the affected area.

This demonstrates the limitation of global histogram equalization when applied to documents with spatially varying illumination.

#### Noisy Document

Histogram equalization significantly increased the visibility of existing Gaussian noise.

The background became highly textured, and text readability decreased.

This demonstrates noise amplification caused by applying global contrast enhancement to noisy images.

The observation motivates investigating whether denoising before enhancement produces better restoration results.

### 7. Failure Cases and Limitations

- Global histogram equalization cannot independently correct different illumination regions.
- Existing noise may become more visible after equalization.
- Fine grayscale transitions around document edges may be compressed.
- A wider or more distributed histogram does not guarantee improved visual quality.
- Matching OpenCV does not guarantee that the enhanced image is closer to the clean reference.

These limitations will be investigated further during the controlled experiments.

### 8. Unit Testing

The histogram equalization module was evaluated using Pytest.

| Test Category | Passed | Total |
|---|---:|---:|
| Histogram | 3 | 3 |
| PDF | 3 | 3 |
| CDF | 3 | 3 |
| Intensity Mapping | 4 | 4 |
| Histogram Equalization | 10 | 10 |
| OpenCV Comparison | 6 | 6 |
| Input Validation | 4 | 4 |
| Output Files | 4 | 4 |
| Total | 37 | 37 |

The combined regression testing results were:

| Module | Passed | Total |
|---|---:|---:|
| Image Analysis | 16 | 16 |
| Intensity Transformations | 25 | 25 |
| Histogram Equalization | 37 | 37 |
| Total | 78 | 78 |

All 78 tests passed in 6.00 seconds, with no failures.

The random-image comparison tests permit a maximum one-level difference to account for potential numerical precision and rounding differences between implementations.

### 9. Generated Outputs

The module generated 36 output files, including:

- NumPy equalized images.
- OpenCV equalized images.
- Absolute difference images.
- Histogram, PDF, CDF, and intensity mapping data.
- Before-and-after comparison figures.
- Distribution plots.
- Comparison metrics.
- Overall comparison summary.

All output files are stored in:

`outputs/fawzia/histogram/`

### 10. Current Status

Histogram equalization implementation, preliminary validation, visual analysis, and regression testing are complete.

Final quantitative evaluation and parameter selection will be conducted using the shared development dataset.

### 11. AI Assistance Disclosure

ChatGPT assisted with algorithm implementation, code explanations, test design, and documentation. All reported numerical results, comparison metrics, and test outcomes were obtained from actual local execution.

---

## Task 4: Frequency Domain Filtering

### 1. Objective

The objective of this task is to implement frequency-domain image processing techniques, investigate the effects of different cutoff frequencies, and analyze the trade-off between noise reduction, detail preservation, and ringing artifacts in document images.

### 2. Fourier Transform Implementation

The two-dimensional Fast Fourier Transform (FFT) was implemented using NumPy.

The processing steps are:

1. Convert the grayscale image to floating-point representation.
2. Apply the two-dimensional FFT.
3. Apply FFT Shift to center the zero-frequency component.
4. Calculate the frequency filter mask.
5. Multiply the centered spectrum by the filter mask.
6. Apply Inverse FFT Shift.
7. Apply the Inverse FFT.
8. Reconstruct the spatial-domain image.

The logarithmic magnitude spectrum is calculated as:

S(u,v) = log(1 + |F(u,v)|)

FFT reconstruction was verified on all three development images. The maximum reconstruction error was zero at the reported precision of 12 decimal places.

### 3. Implemented Frequency Filters

Four frequency-domain filters were implemented using NumPy.

**Ideal Low-Pass Filter (ILPF)**

Passes frequencies within the cutoff radius and removes frequencies outside it.

**Ideal High-Pass Filter (IHPF)**

Removes frequencies within the cutoff radius and passes frequencies outside it.

**Gaussian Low-Pass Filter (GLPF)**

Gradually attenuates high-frequency components using a Gaussian function.

**Gaussian High-Pass Filter (GHPF)**

Gradually attenuates low-frequency components and removes the DC component.

The Gaussian high-pass mask is constructed as the complement of the Gaussian low-pass mask.

### 4. Experimental Configuration

Three temporary development images were used:

- Clean Document.
- Noisy Document.
- Uneven Illumination.

Three cutoff frequencies were evaluated:

- D0 = 15
- D0 = 40
- D0 = 80

A total of 36 filtering configurations were executed.

Cutoff frequencies are expressed in DFT grid units. Their effective spatial smoothing strength depends on the image dimensions.

### 5. Cutoff Frequency Analysis

The following raw intensity ranges were obtained for the clean document.

| Filter | Cutoff | Raw Minimum | Raw Maximum |
|---|---:|---:|---:|
| Ideal LPF | 15 | 148.89 | 283.27 |
| Ideal LPF | 40 | 35.43 | 306.62 |
| Ideal LPF | 80 | -57.82 | 402.88 |
| Gaussian LPF | 15 | 135.46 | 255.00 |
| Gaussian LPF | 40 | 56.92 | 255.00 |
| Gaussian LPF | 80 | 4.85 | 255.00 |

Lower cutoff values produced stronger smoothing and removed more high-frequency information.

Increasing the cutoff allowed more high-frequency components to pass through the low-pass filters, preserving more image details.

The ideal low-pass filter produced intensity values outside the valid 8-bit range before clipping, demonstrating overshoot and undershoot artifacts.

### 6. Visual Analysis

#### Ideal Low-Pass Filtering

The ideal low-pass filter reduced visible noise but caused significant blurring and ringing around document characters.

The abrupt frequency-domain transition introduced oscillations around sharp intensity changes.

At D0 = 40, the filtered noisy document showed reduced noise but weaker text readability.

#### Gaussian Low-Pass Filtering

The Gaussian low-pass filter produced smoother transitions and less visible ringing than the ideal low-pass filter.

However, it also blurred document characters, demonstrating the trade-off between noise reduction and detail preservation.

#### High-Pass Filtering

The high-pass filters extracted high-frequency information associated with document edges and fine details.

The raw high-pass response contains both positive and negative intensity values.

A signed visualization was implemented where:

- Zero response is represented by intensity 128.
- Negative responses appear darker.
- Positive responses appear brighter.

High-pass visualizations are intended for frequency and edge analysis and are not treated as fully restored document images.

### 7. Ringing Effect Demonstration

A synthetic 256 × 256 image containing a sharp-edged square was generated.

The background intensity was 64, and the square intensity was 192.

Both ideal and Gaussian low-pass filters were evaluated using D0 = 12.

| Method | Raw Minimum | Raw Maximum |
|---|---:|---:|
| Original | 64.0000 | 192.0000 |
| Ideal LPF | 50.3276 | 215.1866 |
| Gaussian LPF | 64.0000 | 192.0000 |

The ideal low-pass filter produced the following deviations:

- Overshoot: 23.1866 intensity levels.
- Undershoot: 13.6724 intensity levels.

The Gaussian low-pass filter showed no significant overshoot or undershoot at the reported precision in this experiment.

The center-row intensity profiles clearly demonstrate the oscillations produced by the ideal filter and the smoother transitions produced by the Gaussian filter.

### 8. Runtime Measurements

The following processing times were recorded for the noisy document.

| Cutoff | Ideal LPF (ms) | Gaussian LPF (ms) |
|---|---:|---:|
| 15 | 148.03 | 164.58 |
| 40 | 155.52 | 191.36 |
| 80 | 150.57 | 323.31 |

These preliminary measurements represent individual executions.

Repeated runtime measurements will be used in the controlled experiments to obtain more reliable performance comparisons.

### 9. Failure Cases and Limitations

- Strong low-pass filtering removes useful document details along with noise.
- Ideal filtering introduces ringing around sharp edges.
- Clipping may hide the magnitude of raw filtering artifacts.
- High-pass filtering alone does not reconstruct a complete readable document.
- High-pass filtering may retain or emphasize high-frequency noise.
- Global frequency filtering does not necessarily correct uneven illumination.
- FFT-based filtering without explicit padding assumes periodic image boundaries and may introduce boundary artifacts.
- Visual noise reduction does not necessarily indicate better restoration quality.

Quantitative comparisons using PSNR and SSIM will be performed during the controlled experiments.

### 10. Unit Testing

The frequency-domain module was evaluated using Pytest.

| Test Category | Passed | Total |
|---|---:|---:|
| FFT and Reconstruction | 6 | 6 |
| Magnitude Spectrum | 3 | 3 |
| Distance Matrix | 3 | 3 |
| Frequency Masks | 21 | 21 |
| Frequency Filtering | 13 | 13 |
| Output Conversion | 3 | 3 |
| Input Validation | 3 | 3 |
| Ringing Effect | 2 | 2 |
| Output Files | 4 | 4 |
| Total | 58 | 58 |

Combined regression testing results:

| Module | Passed | Total |
|---|---:|---:|
| Image Analysis | 16 | 16 |
| Intensity Transformations | 25 | 25 |
| Histogram Equalization | 37 | 37 |
| Frequency Domain Filtering | 58 | 58 |
| Total | 136 | 136 |

All 136 tests passed in 6.53 seconds, with no failures.

The tests verified Fourier reconstruction, DC preservation and removal, complementary filter masks, cutoff behavior, output properties, ringing effects, and output file generation.

### 11. Generated Outputs

A total of 80 output files were generated:

- 36 processed images.
- 36 filtering comparison figures.
- 3 original spectrum figures.
- 4 ringing demonstration files.
- 1 frequency filtering summary CSV.

All files are stored in:

`outputs/fawzia/frequency/`

### 12. Current Status

Frequency-domain filtering implementation, preliminary experiments, visual analysis, and regression testing are complete.

Final performance comparisons and parameter selection remain part of the controlled experiments on the shared development dataset.

### 13. AI Assistance Disclosure

ChatGPT assisted with implementation, mathematical explanations, test design, visual result interpretation, and documentation. All reported numerical measurements and test results were obtained from actual local program execution.