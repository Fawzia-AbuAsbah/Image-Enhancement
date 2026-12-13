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