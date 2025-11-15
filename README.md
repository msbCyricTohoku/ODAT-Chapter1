# ODAT – Open-source Disease Analyzer Toolkit 🎱

A unified desktop workspace that brings together 10 CSV/medical-data cleaning and analysis tools into one sleek GUI.

<p align="center">
  <img src="resources/image.png" alt="ODAT – One Data Analytics Tool" width="280">
</p>

---

## 🚀 What ODAT Can Do

Each tool is a focused workflow, accessible from the left sidebar:

1. **Clean Long Format**  
   Clean and reformat long-format medical data from HTML-style tables in Excel into tidy CSV/XLSX.

2. **Combine CSV**  
   Merge multiple CSV files, keeping only columns that exist in all of them.

3. **Remove Duplicates**  
   Drop duplicate rows, optionally using a subset of columns as the deduplication key.

4. **Drop Columns**  
   Quickly select and remove unwanted columns from a CSV file.

5. **Unify UTF-8**  
   Convert CSV files to UTF-8 encoding for reliable downstream processing.

6. **ICD9 Builder**  
   Process medical CSVs and add derived columns based on ICD-9 diagnosis codes.

7. **Match Keys**  
   Compare two CSV files and count / inspect matches between chosen key columns.

8. **Clean DB++**  
   A comprehensive cleaner: standardizes headers, extracts numeric data, handles missing values, and generates reports.

9. **Clean All Zeros**  
   Remove columns where all values are zero to declutter your dataset.

10. **CSV Imputation**  
    Advanced missing-data imputation (Mean, Median, KNN, MICE, etc.) for analysis-ready tables.

---

## 🧰 Running ODAT

From the project root:

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt

