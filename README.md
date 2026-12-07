# Continuous Win Probability Modeling for Overwatch World Cup (2026)

This repository contains the data collection, computer vision, cleaning, and modeling pipeline for estimating live win probability on **Control** maps in the 2026 Overwatch World Cup using only information visible on the broadcast spectator HUD.

Full writeup: [OWWC_Modeling_Report.pdf](OWWC_Modeling_Report.pdf)

## Overview

- **Source data:** 6 full tournament broadcast videos on YouTube (~60.8 hours, 43,792 frames sampled every 5 seconds).
- **Dataset:** 3,719 modeling frames across 32 Control maps (24 group stage, 8 playoffs).
- **Models compared:** L2-regularized Logistic Regression, Decision Tree, and XGBoost, evaluated with Leave-One-Match-Out cross-validation and a chronological Group Stage to Playoffs split using log loss, Brier score, accuracy, and ROC-AUC.

## Code & Report Files

| File | Description |
| :--- | :--- |
| `VideoExtraction.py` | Downloads the 6 tournament broadcasts via `yt-dlp` and extracts top-HUD crops (`1920 x 250`) every 5 seconds using `ffmpeg`. |
| `Frame_Extraction.ipynb` | Fine-tunes a ResNet-18 classifier to filter out desk segments, replays, and scoreboards, extracting 15,909 live gameplay frames. |
| `OWWC_Feature_Extraction.ipynb` | Extracts HUD features (heroes, ultimate status, bans, map type, capture percentages, round scores, and players alive) using custom CNNs, MobileNetV2, and EasyOCR. |
| `OWWC_Data_Cleaning.ipynb` | Filters to the 32 Control maps, aligns manual round-score/winner labels (`wins.csv`), imputes low-confidence capture percentages, and exports the modeling dataset. |
| `OWWC_Modeling.ipynb` | Engineers game-state and team-strength features, runs Leave-One-Match-Out CV and Group-to-Playoffs evaluation, and generates the trajectory plots. |
| `OWWC_Modeling_Report.pdf` | Full project report detailing methodology, results, and conclusions. |
| `playoff_model.png` | Predicted win probability trajectories on the 8 playoff matches (trained on all 24 group stage maps with pre-playoff group-stage map differential). |
| `all_model.png` | Leave-One-Match-Out win probability trajectories across all 32 Control maps (trained without team-strength variables). |

## Data & Supporting Files

Raw broadcast video frames (~2.5 GB) are excluded for size and copyright reasons, but all extracted CSVs and annotation files needed to reproduce the pipeline are included:

| File | Description |
| :--- | :--- |
| `control_model_data.csv` | Final cleaned Control map dataset (3,751 rows) used directly by `OWWC_Modeling.ipynb`. |
| `wins.csv` | Manual ground-truth labels for all 32 Control maps (start/end frame numbers, 1-point frames, and match winners). |
| `hud_output.csv` | Raw CNN and OCR feature extraction output across all 15,909 gameplay frames. |
| `CNNCrops.csv` | Pixel bounding-box coordinates for cropping each HUD element from `1920 x 250` frames. |
| `labeling_filenames.csv` | 150 sampled gameplay frames manually annotated with map type, bans, heroes, and ultimate status for HUD CNN training. |
| `Gameplay_Labels_2.csv` | 264 manually labeled frames used to train the ResNet-18 gameplay vs. non-gameplay classifier. |
| `Shorthand_Dictionary.pdf` | Reference table mapping shorthand hero abbreviations used during manual labeling to full hero names. |

## Results Snapshots

### Playoff Predictions (Trained on Group Stage + Group Stage Record)
![Playoff Predictions (Trained on Group Stage + Group Stage Record)](playoff_model.png)

### Pure Game-State Predictions (Leave-One-Match-Out CV, No Team Strength)
![Pure Game-State Predictions (Leave-One-Match-Out CV, No Team Strength)](all_model.png)
