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