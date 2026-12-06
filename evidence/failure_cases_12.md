# Curated 12 Real Model Failure Cases

> Extracted directly from `data/results/*.jsonl` and `data/results/summary.json`.

## 1. `pp_01388f33` (hard • grouped_bar • rank_k)
- **Image:** `data/images/pp_01388f33.png`
- **Challenges:** no_data_labels, low_res_or_jpeg_noise, gridline_clutter, reference_line_threshold
- **Question:** Within the Managed Ops series, identify the second-highest region.
- **Reference Answer:** `Bengaluru`
- **Failure Context:** hard split (no_data_labels, low_res_or_jpeg_noise, gridline_clutter, reference_line_threshold) on grouped_bar rank_k
  - `gemini-3.1-flash-lite` [**PASS** -> `Bengaluru`]: 
  - `gemini-3.5-flash` [**PASS** -> `Bengaluru`]: 
  - `gemini-3.5-flash-lite` [**FAIL** -> `Delhi NCR`]: 
  - `gemini-3.6-flash` [**PASS** -> `Bengaluru`]: 
  - `gemini-4-hydrogen` [**PASS** -> `Bengaluru`]: 

## 2. `pp_01486d4a` (hard • scatter • comparison)
- **Image:** `data/images/pp_01486d4a.png`
- **Challenges:** no_data_labels, similar_colors, truncated_y_axis, gridline_clutter
- **Question:** Does Peak Shift reach a strictly higher maximum Occupied Beds than Weekday Avg?
- **Reference Answer:** `True`
- **Failure Context:** hard split (no_data_labels, similar_colors, truncated_y_axis, gridline_clutter) on scatter comparison
  - `gemini-3.1-flash-lite` [**FAIL** -> `False`]: 
  - `gemini-3.5-flash` [**PASS** -> `True`]: 
  - `gemini-3.5-flash-lite` [**FAIL** -> `False`]: 
  - `gemini-3.6-flash` [**PASS** -> `True`]: 
  - `gemini-4-hydrogen` [**PASS** -> `True`]: 

## 3. `pp_0138dd1d` (hard • line • ratio_or_percent_change)
- **Image:** `data/images/pp_0138dd1d.png`
- **Challenges:** no_data_labels, truncated_y_axis, low_res_or_jpeg_noise, dense_categories
- **Question:** In the Irrigated series, what is the percentage change from 2018 to 2021?
- **Reference Answer:** `7.69`
- **Failure Context:** hard split (no_data_labels, truncated_y_axis, low_res_or_jpeg_noise, dense_categories) on line ratio_or_percent_change
  - `gemini-3.1-flash-lite` [**FAIL** -> `0.0`]: 
  - `gemini-3.5-flash-lite` [**FAIL** -> `12.0`]: 
  - `gemini-3.6-flash` [**PASS** -> `7.69`]: 
  - `gemini-4-hydrogen` [**PASS** -> `7.69`]: 

## 4. `pp_01390412` (hard • pie_donut • share_of_total)
- **Image:** `data/images/pp_01390412.png`
- **Challenges:** no_data_labels, low_res_or_jpeg_noise, similar_colors, misleading_title
- **Question:** What percentage share of the total does Hyderabad West represent?
- **Reference Answer:** `C`
- **Failure Context:** hard split (no_data_labels, low_res_or_jpeg_noise, similar_colors, misleading_title) on pie_donut share_of_total
  - `gemini-3.1-flash-lite` [**PASS** -> `C (32%)`]: 
  - `gemini-3.5-flash-lite` [**PASS** -> `C (32%)`]: 
  - `gemini-3.6-flash` [**PASS** -> `C (32%)`]: 
  - `gemini-4-hydrogen` [**PASS** -> `C (32%)`]: 

## 5. `pp_0146018d` (standard • bar • rank_k)
- **Image:** `data/images/pp_0146018d.png`
- **Challenges:** dense_categories
- **Question:** Which state has the third-highest value?
- **Reference Answer:** `Odisha`
- **Failure Context:** standard split (dense_categories) on bar rank_k
  - `gemini-3.1-flash-lite` [**FAIL** -> `Maharashtra`]: 
  - `gemini-3.5-flash` [**PASS** -> `Odisha`]: 
  - `gemini-3.5-flash-lite` [**FAIL** -> `Maharashtra`]: 
  - `gemini-4-hydrogen` [**PASS** -> `Odisha`]: 

## 6. `pp_0139c6db` (hard • line • difference)
- **Image:** `data/images/pp_0139c6db.png`
- **Challenges:** no_data_labels, truncated_y_axis, misleading_title, overlapping_series
- **Question:** What is the absolute difference between Nov and Jul in the 30-Yr Normal series (in mm)?
- **Reference Answer:** `120.0`
- **Failure Context:** hard split (no_data_labels, truncated_y_axis, misleading_title, overlapping_series) on line difference
  - `gemini-3.1-flash-lite` [**FAIL** -> `12.7`]: 
  - `gemini-3.5-flash-lite` [**FAIL** -> `60.0`]: 

## 7. `pp_013cf8f4` (hard • bar • count_above_threshold)
- **Image:** `data/images/pp_013cf8f4.png`
- **Challenges:** log_scale, low_res_or_jpeg_noise, no_data_labels, misleading_title, reference_line_threshold
- **Question:** Count how many channels exceed the threshold of 520 k sessions.
- **Reference Answer:** `A`
- **Failure Context:** hard split (log_scale, low_res_or_jpeg_noise, no_data_labels, misleading_title, reference_line_threshold) on bar count_above_threshold
  - `gemini-3.1-flash-lite` [**FAIL** -> `C (3)`]: 
  - `gemini-3.5-flash-lite` [**FAIL** -> `C (3)`]: 

## 8. `pp_0142c152` (hard • stacked_bar • difference)
- **Image:** `data/images/pp_0142c152.png`
- **Challenges:** no_data_labels, similar_colors, dense_categories, low_res_or_jpeg_noise, misleading_title
- **Question:** What is the absolute difference between Pharmacy and Quick Commerce in combined stacked total (in INR Cr)?
- **Reference Answer:** `A`
- **Failure Context:** hard split (no_data_labels, similar_colors, dense_categories, low_res_or_jpeg_noise, misleading_title) on stacked_bar difference
  - `gemini-3.1-flash-lite` [**FAIL** -> `B (330 INR Cr)`]: 
  - `gemini-3.5-flash-lite` [**PASS** -> `A (360 INR Cr)`]: 

## 9. `pp_013797d3` (standard • line • rank_k)
- **Image:** `data/images/pp_013797d3.png`
- **Challenges:** dense_categories, overlapping_series
- **Question:** For Cloud Services, which quarter ranks third-highest?
- **Reference Answer:** `Q4 FY24`
- **Failure Context:** standard split (dense_categories, overlapping_series) on line rank_k
  - `gemini-3.1-flash-lite` [**FAIL** -> `Q1 FY26`]: 
  - `gemini-3.5-flash-lite` [**PASS** -> `Q4 FY24`]: 

## 10. `pp_0138516d` (standard • pie_donut • rank_k)
- **Image:** `data/images/pp_0138516d.png`
- **Challenges:** low_res_or_jpeg_noise
- **Question:** Identify the channel with the third-highest value in 'Share of Monthly Website Sessions by Acquisition Channel'.
- **Reference Answer:** `Paid Search`
- **Failure Context:** standard split (low_res_or_jpeg_noise) on pie_donut rank_k
  - `gemini-3.1-flash-lite` [**PASS** -> `Paid Search`]: 
  - `gemini-3.5-flash-lite` [**FAIL** -> `Social Media`]: 

## 11. `pp_0138683e` (hard • bar • comparison)
- **Image:** `data/images/pp_0138683e.png`
- **Challenges:** no_data_labels, truncated_y_axis, low_res_or_jpeg_noise
- **Question:** Comparing Maternity and Pulmonology, which one is greater?
- **Reference Answer:** `Pulmonology`
- **Failure Context:** hard split (no_data_labels, truncated_y_axis, low_res_or_jpeg_noise) on bar comparison
  - `gemini-3.1-flash-lite` [**FAIL** -> `Maternity`]: 
  - `gemini-3.5-flash` [**PASS** -> `Pulmonology`]: 
  - `gemini-3.5-flash-lite` [**PASS** -> `Pulmonology`]: 
  - `gemini-3.6-flash` [**PASS** -> `Pulmonology`]: 
  - `gemini-4-hydrogen` [**PASS** -> `Pulmonology`]: 

## 12. `pp_013929f6` (standard • line • sum_or_total)
- **Image:** `data/images/pp_013929f6.png`
- **Challenges:** similar_colors
- **Question:** In the Hybrid Seed series, what is the sum of 2017 and 2020 (in kg/ha)?
- **Reference Answer:** `8400.0`
- **Failure Context:** standard split (similar_colors) on line sum_or_total
  - `gemini-3.1-flash-lite` [**FAIL** -> `5400.0`]: 
  - `gemini-3.5-flash-lite` [**FAIL** -> `5400.0`]: 
