# Document Image Enhancement System

**Developed by: Fawzia Abu Asbah**

## 1. Overview

This implementation focuses on improving the quality of degraded document images using classical digital image processing techniques. Different enhancement and filtering methods were implemented and evaluated to investigate their effectiveness in improving brightness, contrast, noise reduction, and document readability while preserving important image details.

The implementation covers image analysis, pixel relationships, intensity transformations, histogram equalization, frequency-domain filtering, and controlled quantitative experiments.

Python was used as the main programming language, with NumPy, OpenCV, Matplotlib, Pandas, Scikit-image, and Pytest.

## 2. Development Images

A synthetic grayscale document was generated as a clean reference. Several degraded versions were created from the same reference to provide controlled conditions for evaluating the implemented algorithms.

| Image | Description |
|---|---|
| Clean Document | Original reference image |
| Dark Document | Reduced image brightness |
| Low-Contrast Document | Compressed intensity range |
| Noisy Document | Document affected by Gaussian noise |
| Uneven Illumination | Spatially varying illumination |

All images have a resolution of 700 × 900 pixels and an 8-bit grayscale representation.

Using a known clean reference allows quantitative evaluation of restoration accuracy. However, these images represent preliminary development samples rather than the complete final evaluation dataset.

## 3. Image Analysis and Pixel Relationships

The image analysis module extracts fundamental image properties, including dimensions, pixel count, bit depth, minimum and maximum intensity, intensity range, mean intensity, standard deviation, and the number of unique intensity values.

The histogram was implemented using NumPy by counting the occurrence of each intensity level from 0 to 255.

Pixel relationships were also investigated through 4-neighborhood, 8-neighborhood, 4-adjacency, and 8-adjacency. An actual 3×3 region from the reference document was extracted to visualize adjacency between dark pixels near document characters.

The following intensity statistics were obtained:

| Image | Minimum | Maximum | Mean | Standard Deviation |
|---|---:|---:|---:|---:|
| Clean | 0 | 255 | 246.23 | 42.37 |
| Dark | 0 | 102 | 98.48 | 16.99 |
| Low Contrast | 85 | 174 | 170.93 | 14.83 |
| Noisy | 0 | 255 | 236.68 | 42.13 |
| Uneven Illumination | 0 | 255 | 154.55 | 61.18 |

These measurements provided an initial understanding of the degradation characteristics and supported the selection of suitable enhancement methods.

## 4. Image Enhancement Techniques

### Gamma Correction

Gamma correction was implemented using NumPy based on the power-law transformation:

s = 255 × (r / 255)^γ

Five gamma values were evaluated: 0.5, 0.8, 1.0, 1.5, and 2.0.

Values below 1 increase image brightness, while values above 1 decrease brightness. A gamma value of 1 preserves the original image.

For the dark document, gamma correction with γ = 0.5 increased the mean intensity from 98.48 to 156.34. Higher gamma values further darkened the image and reduced its restoration quality.

### Contrast Stretching

Contrast stretching was implemented using the minimum and maximum image intensities:

s = 255 × (r − r_min) / (r_max − r_min)

The transformation expands the intensity range of nonconstant images to 0–255. Constant images are handled separately to avoid division by zero.

The method was particularly effective for the dark and low-contrast documents because their degradation was generated using linear intensity transformations.

For the unevenly illuminated and noisy documents, contrast stretching produced no change because both images already covered the full intensity range.

### Histogram Equalization

Histogram equalization was implemented from scratch using NumPy without using predefined enhancement functions.

The implementation calculates the histogram, Probability Distribution Function (PDF), Cumulative Distribution Function (CDF), and the normalized intensity mapping.

The mapping equation is:

s = round(255 × (CDF(r) − CDF_min) / (1 − CDF_min))

A lookup table is used to apply the calculated transformation efficiently to all image pixels.

The custom implementation was compared against OpenCV's `cv2.equalizeHist()` using all five development images.

| Verification Metric | Result |
|---|---:|
| Tested Images | 5 |
| Total Compared Pixels | 3,150,000 |
| Different Pixels | 0 |
| Maximum Absolute Difference | 0 |
| Mean Absolute Difference | 0 |
| Pixel Matching | 100% |

The results demonstrate complete agreement between the NumPy implementation and OpenCV on the five tested images.

Histogram equalization improved the separation between text and background in the low-contrast document. However, it significantly amplified existing noise in the noisy document and made darker regions more pronounced in the unevenly illuminated document.

The results demonstrate that correct algorithm implementation does not necessarily guarantee successful image enhancement.

## 5. Frequency-Domain Image Processing

Frequency-domain filtering was implemented using NumPy's two-dimensional Fast Fourier Transform (FFT).

The image is transformed into the frequency domain, shifted to center the zero-frequency component, multiplied by a frequency filter mask, and reconstructed using the inverse Fourier transform.

The centered logarithmic magnitude spectrum is calculated using:

S(u,v) = log(1 + |F(u,v)|)

Four frequency filters were implemented:

| Filter | Frequency Response |
|---|---|
| Ideal Low-Pass Filter | Passes frequencies within the cutoff radius |
| Ideal High-Pass Filter | Passes frequencies outside the cutoff radius |
| Gaussian Low-Pass Filter | Gradually attenuates high frequencies |
| Gaussian High-Pass Filter | Gradually attenuates low frequencies |

The Gaussian low-pass response is defined as:

H(u,v) = exp(−D²(u,v) / (2D₀²))

The corresponding Gaussian high-pass response is:

H_HP(u,v) = 1 − H_LP(u,v)

Filtering is performed through frequency-domain multiplication:

G(u,v) = H(u,v) × F(u,v)

The FFT reconstruction error was zero at the reported precision of 12 decimal places for all three tested development images.

Different cutoff frequencies were evaluated to investigate their effects on noise reduction, smoothing, and detail preservation.

Lower low-pass cutoff values produced stronger smoothing but removed more useful document details. Higher cutoff values preserved more high-frequency information.

High-pass filtering was used to extract fine details and character edges. Since the raw response contains positive and negative values, a signed visualization was implemented using intensity 128 to represent zero response.

High-pass visualizations are intended for frequency analysis and are not considered fully restored document images.

## 6. Ringing Effect Analysis

A synthetic image containing a sharp-edged square was generated to investigate the ringing artifacts associated with frequency filtering.

The background intensity was 64, and the square intensity was 192. Ideal and Gaussian low-pass filters were evaluated using a cutoff value of 12.

| Method | Raw Minimum | Raw Maximum |
|---|---:|---:|
| Original | 64.0000 | 192.0000 |
| Ideal LPF | 50.3276 | 215.1866 |
| Gaussian LPF | 64.0000 | 192.0000 |

The ideal low-pass filter produced an overshoot of 23.1866 intensity levels and an undershoot of 13.6724 intensity levels.

The Gaussian filter produced smoother transitions without significant overshoot or undershoot at the reported precision.

The intensity profiles and visual results demonstrate how an abrupt frequency-domain cutoff introduces oscillations around sharp image edges.

## 7. Evaluation Methodology

The processed images were compared against the clean reference using quantitative evaluation metrics and visual inspection.

The following metrics were used:

- **MSE:** Measures the average squared pixel error.
- **PSNR:** Measures restoration accuracy based on the squared reconstruction error.
- **SSIM:** Measures similarity in luminance, contrast, and image structure.
- **Edge Gradient Correlation:** Measures similarity between Sobel gradient magnitude maps.
- **Background Noise Standard Deviation:** Measures intensity variation within a selected blank background region.
- **Noise Reduction Percentage:** Measures the relative reduction in background intensity variation.
- **Runtime:** Measures the computational cost of each processing method.

PSNR is calculated as:

PSNR = 10 × log10(255² / MSE)

Identical images produce zero MSE, infinite PSNR, and an SSIM value of 1.

Background noise reduction is calculated as:

NR = (1 − σ_processed / σ_baseline) × 100

When the baseline standard deviation is zero, the noise reduction percentage is undefined.

For runtime evaluation, each method was executed once for warm-up and five additional times for measurement. The median execution time was recorded, excluding image loading, metric calculations, visualization, and file saving.

The degraded baseline was included in quality comparisons to identify cases where processing worsens the original image.

## 8. Controlled Experimental Results

### Intensity Enhancement Comparison

Gamma correction, contrast stretching, and histogram equalization were evaluated under four degradation conditions using 32 configurations, including baselines.

The best-performing configurations were:

| Degradation | Best Method | PSNR (dB) | SSIM |
|---|---|---:|---:|
| Dark | Contrast Stretching | 60.1624 | 0.999991 |
| Low Contrast | Contrast Stretching | 59.9352 | 0.999991 |
| Uneven Illumination | Gamma 0.5 | 11.8197 | 0.933128 |
| Gaussian Noise | Gamma 0.5 | 24.9292 | 0.562005 |

Contrast stretching achieved nearly perfect restoration of the synthetic dark and low-contrast documents because it approximately reversed the linear degradation used to generate them.

Gamma correction with γ = 0.5 achieved the best numerical results for the unevenly illuminated and noisy samples among the tested intensity transformations.

Histogram equalization achieved the lowest measured runtime for all four images, with an average of the four median runtimes of approximately 5.17 ms.

However, it significantly reduced the quality of the noisy document.

| Noisy Document | PSNR (dB) | SSIM |
|---|---:|---:|
| Baseline | 22.9317 | 0.3218 |
| Gamma 0.5 | 24.9292 | 0.5620 |
| Histogram Equalization | 5.8235 | 0.0673 |

These findings demonstrate that enhancement effectiveness depends on the degradation type and that faster processing does not necessarily produce better restoration quality.

### Spatial and Frequency Filtering Comparison

Spatial-domain and frequency-domain smoothing methods were evaluated on noisy and clean documents.

The spatial methods included mean, median, and Gaussian filtering with kernel sizes of 3×3, 5×5, and 7×7.

The frequency methods included ideal and Gaussian low-pass filtering with cutoff values of 40, 80, and 160.

OpenCV spatial filtering implementations were temporarily used to allow independent development before team integration.

A total of 32 configurations were evaluated, including baselines.

Selected noisy document results are presented below:

| Method | PSNR (dB) | SSIM | Edge Correlation | Noise STD |
|---|---:|---:|---:|---:|
| Baseline | 22.9317 | 0.3218 | 0.9733 | 14.8906 |
| Mean K3 | 21.6883 | 0.7387 | 0.9060 | 4.9644 |
| Median K3 | 23.6789 | 0.6793 | 0.9307 | 6.0993 |
| Gaussian Spatial K3 | 22.9301 | 0.7073 | 0.9518 | 5.5875 |
| Gaussian Spatial K7 | 19.9230 | 0.8459 | 0.7879 | 3.0087 |
| Ideal LPF D40 | 17.3465 | 0.7761 | 0.4069 | 1.8593 |
| Gaussian LPF D40 | 17.8074 | 0.8484 | 0.5731 | 1.3712 |
| Gaussian LPF D80 | 19.6148 | 0.8547 | 0.7758 | 2.6874 |
| Gaussian LPF D160 | 22.7252 | 0.7232 | 0.9463 | 5.3118 |

Different configurations achieved the best results according to different evaluation metrics.

| Objective | Best Tested Configuration |
|---|---|
| Highest PSNR | Median K3 |
| Highest SSIM | Gaussian LPF D80 |
| Lowest Background Noise STD | Gaussian LPF D40 |
| Highest Edge Correlation Among Filters | Gaussian Spatial K3 |
| Fastest Processing | Gaussian Spatial K3 |

Gaussian LPF D40 reduced background intensity variation by approximately 90.79%, but strong blurring remained visible.

Gaussian spatial filtering with a 3×3 kernel provided favorable edge preservation and processing speed.

The median runtime across filtering configurations was:

| Image | Spatial Domain | Frequency Domain |
|---|---:|---:|
| Noisy Document | 0.8856 ms | 149.3381 ms |
| Clean Document | 1.1867 ms | 139.9558 ms |

These measurements describe the specific implementations and parameters used in this experiment. They do not establish a universal computational advantage for spatial-domain filtering.

The spatial and frequency parameter sweeps also do not guarantee equivalent smoothing strengths.

For the clean document, the unprocessed baseline achieved the best PSNR, SSIM, and edge correlation. All evaluated smoothing methods introduced some degree of distortion or detail loss.

## 9. Observed Limitations

The implementation and controlled experiments revealed several important limitations:

- Global enhancement methods cannot independently correct spatially varying illumination.
- Histogram equalization can amplify existing noise.
- Contrast stretching does not modify images that already cover the full intensity range.
- Excessive smoothing can remove fine document character details.
- Ideal frequency filters can introduce ringing and intensity overshoot.
- High-pass filtering alone does not produce a fully restored document.
- FFT filtering without explicit padding may introduce periodic boundary artifacts.
- Higher PSNR or SSIM does not necessarily guarantee better character readability.
- Maximum background noise reduction may be accompanied by significant detail loss.
- Processing clean documents unnecessarily can reduce their quality.
- Runtime comparisons depend on hardware, implementation, image dimensions, and filtering parameters.

The development images originate from a single synthetic reference document. Consequently, the results represent preliminary controlled findings and require further validation on the shared dataset.

## 10. Software Verification and Testing

Automated tests were implemented using Pytest to verify mathematical correctness, input validation, output properties, algorithm behavior, and experimental workflows.

| Module | Passed | Total |
|---|---:|---:|
| Image Analysis | 16 | 16 |
| Intensity Transformations | 25 | 25 |
| Histogram Equalization | 37 | 37 |
| Frequency-Domain Filtering | 58 | 58 |
| Controlled Intensity Experiment | 14 | 14 |
| Controlled Filtering Experiment | 39 | 39 |
| **Total** | **189** | **189** |

The complete regression test suite produced the following result:

189 passed in 14.67 seconds.

The tests verified:

- Histogram calculations and pixel adjacency.
- Mathematical correctness of intensity transformations.
- Histogram equalization consistency with OpenCV.
- FFT reconstruction and complementary frequency filter responses.
- Handling of constant images and invalid inputs.
- Preservation of image dimensions and data types.
- Prevention of unintended input image modification.
- PSNR, SSIM, and background noise calculations.
- Runtime measurement and experimental result selection.
- Complete experimental workflows and output file generation.

## 11. Project Outputs

The implementation generated 256 output files containing processed images, image statistics, histograms, frequency spectra, comparison figures, distribution plots, evaluation metrics, and experimental summaries.

| Output Directory | Files |
|---|---:|
| `outputs/fawzia/analysis/` | 17 |
| `outputs/fawzia/intensity/` | 36 |
| `outputs/fawzia/histogram/` | 36 |
| `outputs/fawzia/frequency/` | 80 |
| `outputs/fawzia/experiments/experiment_1/` | 42 |
| `outputs/fawzia/experiments/experiment_3/` | 45 |
| **Total** | **256** |

The generated outputs provide reproducible evidence for the reported observations and numerical results.

## 12. Conclusion

The implemented image processing techniques demonstrated different advantages and limitations depending on the document degradation characteristics.

Contrast stretching was highly effective for synthetic linear intensity degradation, while gamma correction provided better results for selected uneven illumination and noisy samples.

Histogram equalization demonstrated strong implementation consistency with OpenCV but was unsuitable for some noisy documents. Frequency-domain filtering demonstrated the trade-off between noise reduction, ringing, and detail preservation.

The experimental results indicate that document enhancement requires selecting appropriate processing methods according to the degradation characteristics rather than applying the same enhancement to all images.

The individual implementation and preliminary evaluation are complete. Final parameter selection and broader evaluation will be performed after integrating the project components and shared dataset.

## 13. AI Assistance Disclosure

ChatGPT was used to assist with algorithm implementation, mathematical explanations, experimental design, automated test development, result interpretation, and documentation.

All reported experimental measurements, generated outputs, and test results were obtained from actual local program execution.