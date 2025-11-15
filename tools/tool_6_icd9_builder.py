from __future__ import annotations

import re
from pathlib import Path
from typing import Optional

import pandas as pd

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFileDialog,
    QMessageBox,
    QFrame,
    QSizePolicy,
    QApplication,
)

from ui_theme import PALETTE


all_categories = {
    # ------------------------ mace categories (existing) ------------------------
    "acute myocardial infarction": [
        "410",
        "410.01",
        "410.02",
        "410.1",
        "410.11",
        "410.12",
        "410.2",
        "410.21",
        "410.22",
        "410.3",
        "410.31",
        "410.32",
        "410.4",
        "410.41",
        "410.42",
        "410.5",
        "410.51",
        "410.52",
        "410.6",
        "410.61",
        "410.62",
        "410.7",
        "410.71",
        "410.72",
        "410.8",
        "410.81",
        "410.82",
        "410.9",
        "410.91",
        "410.92",
    ],
    "heart failure": [
        "428",
        "428.1",
        "428.2",
        "428.21",
        "428.22",
        "428.23",
        "428.3",
        "428.31",
        "428.32",
        "428.33",
        "428.4",
        "428.41",
        "428.42",
        "428.43",
        "428.9",
        "398.91",
        "402.01",
        "402.11",
        "402.91",
        "404.01",
        "404.03",
        "404.11",
        "404.13",
        "404.91",
        "404.93",
    ],
    "stroke/transient ischemic attack": [
        "435",
        "435.1",
        "435.2",
        "435.3",
        "435.8",
        "435.9",
        "433.81",
        "433.91",
        "434",
        "436",
        "437",
        "437.1",
        "433.31",
        "433.01",
        "434.01",
        "434.1",
        "434.11",
        "434.9",
        "434.91",
        "437.2",
        "437.3",
        "437.4",
        "437.5",
        "437.6",
        "437.7",
        "437.8",
        "437.9",
        "430",
        "431",
        "432",
        "432.1",
        "432.9",
    ],
    # ------------------------ additional categories (existing) ------------------------
    "atrial fibrillation": ["427.31"],
    "atrial flutter": ["427.32"],
    "ventricular tachycardia": ["427.1"],
    "ventricular fibrillation": [
        "427.0"
    ],  # note: icd-9 427.0 is cardiac arrest, 427.4 is ventricular fibrillation
    "cerebral embolism": [
        "434.1"
    ],  # this is already in stroke/tia, "434.1" = cerebral embolism
    "pulmonary embolism and infarction": [
        "415.1"
    ],  # can be expanded: "415.11", "415.12", "415.13", "415.19"
    "chronic pulmonary embolism": ["416.2"],
    "phlebitis and thrombophlebitis of deep veins of lower extremities": [
        "451.1"
    ],  # can be expanded: "451.11", "451.19"
    "phlebitis and thrombophlebitis of lower extremities, unspecified": ["451.2"],
    "phlebitis and thrombophlebitis of iliac vein": ["451.81"],
    "phlebitis and thrombophlebitis of deep veins of upper extremities": ["451.83"],
    "phlebitis and thrombophlebitis of other sites": ["451.89"],
    "phlebitis and thrombophlebitis of unspecified site": ["451.9"],
    "thrombophlebitis migrans": ["453.1"],
    "other venous embolism and thrombosis of inferior vena cava": ["453.2"],
    "acute venous embolism and thrombosis of deep vessels of lower extremity": [
        "453.4",
        "453.40",
        "453.41",
        "453.42",
    ],  # expanded
    "chronic venous embolism and thrombosis of deep vessels of lower extremity": [
        "453.5",
        "453.50",
        "453.51",
        "453.52",
    ],  # expanded
    "chronic venous embolism and thrombosis of other specified vessels": ["453.7"],
    "acute venous embolism and thrombosis of other specified veins": ["453.8"],
    "acute venous embolism and thrombosis of unspecified site": ["453.9"],
    "old myocardial infarction": ["412"],
    "occlusion and stenosis of basilar artery with cerebral infarction": ["433.01"],
    "occlusion and stenosis of carotid artery with cerebral infarction": ["433.11"],
    "occlusion and stenosis of vertebral artery with cerebral infarction": ["433.21"],
    "occlusion and stenosis of multiple and bilateral precerebral arteries with cerebral infarction": [
        "433.31"
    ],
    "occlusion and stenosis of other specified precerebral artery with cerebral infarction": [
        "433.81"
    ],
    "occlusion and stenosis of unspecified precerebral artery with cerebral infarction": [
        "433.91"
    ],
    "cerebral thrombosis": [
        "434"
    ],  # can be expanded: "434.0", "434.00", "434.01", "434.9", "434.90", "434.91"
    "acute but ill-defined cerebrovascular disease": ["436"],
    "cerebral atherosclerosis": ["437.0"],
    "other generalized ischemic cerebrovascular disease": ["437.1"],
    "cerebrovascular disease (430-438)": [
        "430-438"
    ],  # this is a range, specific codes are often more useful for analysis.
    "transient cerebral ischemia": ["435"],  # covered in stroke/tia
    "diabetes mellitus": [
        "250",
        "250.0",
        "250.00",
        "250.01",
        "250.02",
        "250.03",
        "250.1",
        "250.10",
        "250.11",
        "250.12",
        "250.13",
        "250.2",
        "250.3",
        "250.4",
        "250.5",
        "250.6",
        "250.7",
        "250.8",
        "250.9",
    ],  # expanded
    "hyperlipidaemia": ["272.0", "272.1", "272.2", "272.3", "272.4"],
    "unspecified essential hypertension": [
        "401.9"
    ],  # consider also "401.0" malignant, "401.1" benign
    "essential hypertension": [
        "401",
        "401.0",
        "401.1",
        "401.9",
    ],  # added broader and specified
    "aortic aneurysm and dissection": [
        "441",
        "441.0",
        "441.00",
        "441.01",
        "441.02",
        "441.03",
        "441.1",
        "441.2",
        "441.3",
        "441.4",
        "441.5",
        "441.6",
        "441.7",
        "441.9",
    ],  # expanded
    "peripheral vascular disease, unspecified": [
        "443.9"
    ],  # consider specific pvds like "440.2" atherosclerosis of native arteries of the extremities
    "atherosclerosis of extremities": [
        "440.2",
        "440.20",
        "440.21",
        "440.22",
        "440.23",
        "440.24",
        "440.29",
    ],
    "gangrene": ["785.4"],
    "blood vessel replaced by other means": ["v43.4"],
    "arterial embolism and thrombosis": [
        "444",
        "444.0",
        "444.1",
        "444.2",
        "444.21",
        "444.22",
        "444.8",
        "444.81",
        "444.89",
        "444.9",
    ],  # expanded
    "atheroembolism": [
        "445",
        "445.0",
        "445.01",
        "445.02",
        "445.8",
        "445.81",
        "445.82",
        "445.89",
    ],  # expanded
    "chronic kidney disease": [
        "585",
        "585.1",
        "585.2",
        "585.3",
        "585.4",
        "585.5",
        "585.6",
        "585.9",
    ],  # expanded to stages
    "chronic glomerulonephritis": [
        "582",
        "582.0",
        "582.1",
        "582.2",
        "582.4",
        "582.8",
        "582.81",
        "582.89",
        "582.9",
    ],
    "nephritis and nephropathy not specified as acute or chronic": [
        "583",
        "583.0",
        "583.1",
        "583.2",
        "583.4",
        "583.8",
        "583.81",
        "583.89",
        "583.9",
    ],
    "renal failure, unspecified": ["586"],
    "disorders resulting from impaired renal function": [
        "588",
        "588.0",
        "588.1",
        "588.8",
        "588.81",
        "588.89",
        "588.9",
    ],
    "tetralogy of fallot": ["745.2"],
    "the heart chambers including univentricular heart": ["745.3"],
    "truncus arteriosus": ["745.0"],
    "transposition": ["745.1"],
    "ventricular septal defect": ["745.4"],
    "atrial septal defect": ["745.5"],
    "atrioventricular septal defect": ["745.6", "745.8"],
    "pulmonary or tricuspid valve": ["746.0", "746.1"],
    "aortic or mitral valve": ["746.3", "746.4", "746.5", "746.6"],
    "the aorta or pulmonary arteries or great arteries/veins": ["747"],
    "other cardiac malformation": ["746.9", "746.7", "746.8", "745.7", "745.9"],
    # ------------------------ new common respiratory conditions ------------------------
    "acute nasopharyngitis (common cold)": ["460"],
    "acute sinusitis": ["461", "461.0", "461.1", "461.2", "461.3", "461.8", "461.9"],
    "acute pharyngitis": ["462"],
    "acute tonsillitis": ["463"],
    "acute laryngitis and tracheitis (incl croup, epiglottitis)": [
        "464",
        "464.0",
        "464.00",
        "464.01",
        "464.1",
        "464.10",
        "464.11",
        "464.2",
        "464.20",
        "464.21",
        "464.3",
        "464.30",
        "464.31",
        "464.4",
        "464.5",
        "464.50",
        "464.51",
    ],
    "acute upper respiratory infections, multiple/unspecified": [
        "465",
        "465.0",
        "465.8",
        "465.9",
    ],
    "acute bronchitis and bronchiolitis": ["466", "466.0", "466.1", "466.11", "466.19"],
    "influenza": ["487", "487.0", "487.1", "487.8"],  # can be "488" for novel influenza
    "pneumonia, organism unspecified": ["486"],
    "other bacterial pneumonia": [
        "482",
        "482.0",
        "482.1",
        "482.2",
        "482.3",
        "482.4",
        "482.8",
        "482.9",
    ],
    "viral pneumonia": ["480", "480.0", "480.1", "480.2", "480.3", "480.8", "480.9"],
    "chronic sinusitis": ["473", "473.0", "473.1", "473.2", "473.3", "473.8", "473.9"],
    "chronic bronchitis": [
        "491",
        "491.0",
        "491.1",
        "491.2",
        "491.20",
        "491.21",
        "491.8",
        "491.9",
    ],
    "emphysema": ["492", "492.0", "492.8"],
    "asthma": [
        "493",
        "493.0",
        "493.00",
        "493.01",
        "493.02",
        "493.1",
        "493.10",
        "493.11",
        "493.12",
        "493.2",
        "493.20",
        "493.21",
        "493.22",
        "493.8",
        "493.81",
        "493.82",
        "493.9",
        "493.90",
        "493.91",
        "493.92",
    ],
    "chronic obstructive pulmonary disease (copd)": [
        "496"
    ],  # nec; often primary codes 491.x, 492.x are used
    # ------------------------ new common infections (non-respiratory) ------------------------
    "intestinal infectious diseases": [
        "008.45",
        "008.8",
        "009.0",
        "009.1",
        "009.2",
        "009.3",
    ],  # 008.45 c.diff
    "septicemia": [
        "038",
        "038.0",
        "038.1",
        "038.10",
        "038.11",
        "038.12",
        "038.19",
        "038.2",
        "038.3",
        "038.4",
        "038.40",
        "038.41",
        "038.42",
        "038.43",
        "038.44",
        "038.49",
        "038.8",
        "038.9",
    ],
    "human immunodeficiency virus (hiv) infection and aids": [
        "042",
        "v08",
    ],  # v08 asymptomatic hiv
    "viral hepatitis": [
        "070",
        "070.0",
        "070.1",
        "070.2",
        "070.20",
        "070.21",
        "070.22",
        "070.23",
        "070.3",
        "070.30",
        "070.31",
        "070.32",
        "070.33",
        "070.4",
        "070.41",
        "070.44",
        "070.5",
        "070.51",
        "070.54",
        "070.70",
        "070.71",
        "070.9",
    ],
    "urinary tract infection, site not specified": ["599.0"],
    "candidiasis (thrush, yeast infection)": [
        "112",
        "112.0",
        "112.1",
        "112.2",
        "112.3",
        "112.4",
        "112.5",
        "112.8",
        "112.9",
    ],
    "herpes zoster (shingles)": [
        "053",
        "053.0",
        "053.1",
        "053.10",
        "053.11",
        "053.12",
        "053.13",
        "053.19",
        "053.2",
        "053.7",
        "053.8",
        "053.9",
    ],
    "cellulitis and abscess": [
        "681",
        "681.0",
        "681.00",
        "681.01",
        "681.02",
        "681.1",
        "681.10",
        "681.11",
        "681.9",  # finger and toe
        "682",
        "682.0",
        "682.1",
        "682.2",
        "682.3",
        "682.4",
        "682.5",
        "682.6",
        "682.7",
        "682.8",
        "682.9",  # other sites
    ],
    # ------------------------ new common mental health disorders ------------------------
    "dementia (incl alzheimer's)": [
        "290",
        "290.0",
        "290.1",
        "290.10",
        "290.11",
        "290.12",
        "290.13",
        "290.2",
        "290.20",
        "290.21",
        "290.3",
        "290.4",
        "290.40",
        "290.41",
        "290.42",
        "290.43",
        "331.0",
    ],  # 331.0 alzheimer's
    "schizophrenia spectrum disorders": [
        "295",
        "295.0",
        "295.00",
        "295.1",
        "295.10",
        "295.2",
        "295.20",
        "295.3",
        "295.30",
        "295.4",
        "295.40",
        "295.6",
        "295.60",
        "295.7",
        "295.70",
        "295.8",
        "295.80",
        "295.9",
        "295.90",
    ],
    "major depressive disorder": [
        "296.2",
        "296.20",
        "296.21",
        "296.22",
        "296.23",
        "296.24",
        "296.25",
        "296.26",
        "296.3",
        "296.30",
        "296.31",
        "296.32",
        "296.33",
        "296.34",
        "296.35",
        "296.36",
    ],
    "bipolar disorder": [
        "296.0",
        "296.00",
        "296.01",
        "296.02",
        "296.03",
        "296.04",
        "296.05",
        "296.06",
        "296.1",
        "296.10",
        "296.11",
        "296.12",
        "296.13",
        "296.14",
        "296.15",
        "296.16",
        "296.4",
        "296.40",
        "296.41",
        "296.42",
        "296.43",
        "296.44",
        "296.45",
        "296.46",
        "296.5",
        "296.50",
        "296.51",
        "296.52",
        "296.53",
        "296.54",
        "296.55",
        "296.56",
        "296.6",
        "296.60",
        "296.61",
        "296.62",
        "296.63",
        "296.64",
        "296.65",
        "296.66",
        "296.7",
        "296.8",
        "296.80",
        "296.81",
        "296.82",
        "296.89",
        "296.9",
        "296.90",
        "296.99",
    ],
    "anxiety disorders (generalized, panic, phobias)": [
        "300.0",
        "300.00",
        "300.01",
        "300.02",
        "300.09",  # anxiety states
        "300.2",
        "300.20",
        "300.21",
        "300.22",
        "300.23",
        "300.29",  # phobic disorders
    ],
    "obsessive-compulsive disorder": ["300.3"],
    "post-traumatic stress disorder (ptsd)": ["309.81"],
    "adjustment disorders": [
        "309",
        "309.0",
        "309.1",
        "309.2",
        "309.24",
        "309.28",
        "309.3",
        "309.4",
        "309.8",
        "309.89",
        "309.9",
    ],
    "attention deficit disorder (add/adhd)": [
        "314",
        "314.0",
        "314.00",
        "314.01",
        "314.1",
        "314.2",
        "314.8",
        "314.9",
    ],
    "substance use disorders (alcohol, opioids, etc.)": [  # general categories, can be much more specific
        "303",
        "303.0",
        "303.00",
        "303.9",
        "303.90",  # alcohol dependence
        "304",
        "304.0",
        "304.00",
        "304.1",
        "304.10",
        "304.2",
        "304.20",  # drug dependence (opioid, cocaine, etc.)
        "305",
        "305.0",
        "305.00",
        "305.2",
        "305.20",
        "305.5",
        "305.50",
        "305.6",
        "305.60",  # non-dependent abuse
    ],
    # ------------------------ new common digestive system disorders ------------------------
    "gastroesophageal reflux disease (gerd)": [
        "530.11",
        "530.81",
    ],  # 530.11 reflux esophagitis, 530.81 gerd
    "gastritis and duodenitis": [
        "535",
        "535.0",
        "535.00",
        "535.01",
        "535.1",
        "535.10",
        "535.11",
        "535.3",
        "535.30",
        "535.31",
        "535.4",
        "535.40",
        "535.41",
        "535.5",
        "535.50",
        "535.51",
        "535.6",
        "535.60",
        "535.61",
        "535.7",
    ],
    "peptic ulcer disease": [
        "531",
        "531.0",
        "531.1",
        "531.2",
        "531.3",
        "531.4",
        "531.5",
        "531.6",
        "531.7",
        "531.9",  # gastric
        "532",
        "532.0",
        "532.1",
        "532.2",
        "532.3",
        "532.4",
        "532.5",
        "532.6",
        "532.7",
        "532.9",  # duodenal
        "533",  # peptic, site unspecified
        "534",
    ],  # gastrojejunal
    "irritable bowel syndrome (ibs)": ["564.1"],
    "diverticulosis and diverticulitis of colon": [
        "562.00",
        "562.01",
        "562.02",
        "562.03",  # diverticulosis of small intestine
        "562.10",
        "562.11",
        "562.12",
        "562.13",  # diverticulosis/itis of colon
    ],
    "constipation": ["564.0", "564.00", "564.01", "564.02", "564.09"],
    "hemorrhoids": ["455", "455.0", "455.2", "455.3", "455.5", "455.6", "455.8"],
    "appendicitis": ["540", "540.0", "540.1", "540.9", "541", "542"],
    "cholelithiasis and cholecystitis (gallstones)": [
        "574",
        "574.0",
        "574.00",
        "574.01",
        "574.1",
        "574.10",
        "574.11",
        "574.2",
        "574.20",
        "574.21",  # cholelithiasis
        "575.0",
        "575.1",
        "575.10",
        "575.11",
        "575.12",  # cholecystitis
    ],
    "non-infectious gastroenteritis and colitis": ["558.9"],
    "chronic liver disease and cirrhosis": [
        "571",
        "571.0",
        "571.1",
        "571.2",
        "571.3",
        "571.4",
        "571.40",
        "571.41",
        "571.49",
        "571.5",
        "571.6",
        "571.8",
        "571.9",
    ],
    # ------------------------ new common musculoskeletal conditions ------------------------
    "rheumatoid arthritis": [
        "714",
        "714.0",
        "714.1",
        "714.2",
        "714.30",
        "714.31",
        "714.32",
        "714.33",
        "714.4",
        "714.8",
        "714.89",
        "714.9",
    ],
    "osteoarthritis": [
        "715",
        "715.0",
        "715.00",
        "715.04",
        "715.09",
        "715.1",
        "715.10",
        "715.11",
        "715.12",
        "715.13",
        "715.14",
        "715.15",
        "715.16",
        "715.17",
        "715.18",
        "715.2",
        "715.3",
        "715.8",
        "715.9",
        "715.90",
        "715.91",
        "715.92",
        "715.93",
        "715.94",
        "715.95",
        "715.96",
        "715.97",
        "715.98",
    ],
    "low back pain (lumbago)": ["724.2"],
    "sciatica": ["724.3"],
    "intervertebral disc disorders (herniated disc, degeneration)": [
        "722",
        "722.0",
        "722.1",
        "722.10",
        "722.11",
        "722.2",  # cervical, thoracic, lumbar
        "722.3",
        "722.30",
        "722.31",
        "722.32",
        "722.39",  # schmorl's nodes
        "722.4",
        "722.5",
        "722.51",
        "722.52",  # degeneration
        "722.6",  # postlaminectomy syndrome
        "722.7",
        "722.70",
        "722.71",
        "722.72",
        "722.73",  # disc disorder with myelopathy
        "722.8",
        "722.80",
        "722.81",
        "722.82",
        "722.83",  # other specified
        "722.9",
        "722.90",
        "722.91",
        "722.92",
        "722.93",  # unspecified
    ],
    "osteoporosis": ["733.0", "733.00", "733.01", "733.02", "733.03", "733.09"],
    "gout": [
        "274",
        "274.0",
        "274.00",
        "274.01",
        "274.02",
        "274.03",
        "274.1",
        "274.8",
        "274.9",
    ],  # this is metabolic
    "carpal tunnel syndrome": ["354.0"],
    # ------------------------ new common cancers ------------------------
    "malignant neoplasm of bronchus and lung": [
        "162",
        "162.0",
        "162.2",
        "162.3",
        "162.4",
        "162.5",
        "162.8",
        "162.9",
    ],
    "malignant neoplasm of female breast": [
        "174",
        "174.0",
        "174.1",
        "174.2",
        "174.3",
        "174.4",
        "174.5",
        "174.6",
        "174.8",
        "174.9",
    ],
    "malignant neoplasm of male breast": ["175", "175.0", "175.9"],
    "malignant neoplasm of prostate": ["185"],
    "malignant neoplasm of colon": [
        "153",
        "153.0",
        "153.1",
        "153.2",
        "153.3",
        "153.4",
        "153.5",
        "153.6",
        "153.7",
        "153.8",
        "153.9",
    ],
    "malignant neoplasm of rectum, rectosigmoid, and anus": [
        "154",
        "154.0",
        "154.1",
        "154.2",
        "154.3",
        "154.8",
    ],
    "malignant melanoma of skin": [
        "172",
        "172.0",
        "172.1",
        "172.2",
        "172.3",
        "172.4",
        "172.5",
        "172.6",
        "172.7",
        "172.8",
        "172.9",
    ],
    "other malignant neoplasm of skin (non-melanoma)": [
        "173",
        "173.0",
        "173.1",
        "173.2",
        "173.3",
        "173.4",
        "173.5",
        "173.6",
        "173.7",
        "173.8",
        "173.9",
    ],
    "malignant neoplasm of bladder": [
        "188",
        "188.0",
        "188.1",
        "188.2",
        "188.3",
        "188.4",
        "188.5",
        "188.6",
        "188.7",
        "188.8",
        "188.9",
    ],
    "malignant neoplasm of kidney and other urinary organs": [
        "189",
        "189.0",
        "189.1",
        "189.2",
        "189.3",
        "189.4",
        "189.8",
        "189.9",
    ],
    "malignant neoplasm of thyroid gland": ["193"],
    "malignant neoplasm of brain": [
        "191",
        "191.0",
        "191.1",
        "191.2",
        "191.3",
        "191.4",
        "191.5",
        "191.6",
        "191.7",
        "191.8",
        "191.9",
    ],
    "non-hodgkin's lymphomas": [
        "200",
        "200.0",
        "200.00",
        "200.1",
        "200.10",
        "200.2",
        "200.20",
        "200.8",
        "200.80",
        "202",
        "202.0",
        "202.00",
        "202.1",
        "202.10",
        "202.2",
        "202.20",
        "202.8",
        "202.80",
        "202.9",
        "202.90",
    ],
    "hodgkin's disease": [
        "201",
        "201.0",
        "201.00",
        "201.1",
        "201.10",
        "201.2",
        "201.20",
        "201.4",
        "201.40",
        "201.5",
        "201.50",
        "201.6",
        "201.60",
        "201.7",
        "201.70",
        "201.9",
        "201.90",
    ],
    "leukemias": [
        "204",
        "204.0",
        "204.00",
        "204.1",
        "204.10",
        "204.8",
        "204.9",  # lymphoid
        "205",
        "205.0",
        "205.00",
        "205.1",
        "205.10",
        "205.3",
        "205.8",
        "205.9",  # myeloid
        "206",  # monocytic
        "207",  # other specified
        "208",
        "208.0",
        "208.00",
        "208.1",
        "208.10",
        "208.8",
        "208.9",  # unspecified cell type
    ],
    "multiple myeloma": [
        "203",
        "203.0",
        "203.00",
        "203.01",
        "203.8",
        "203.80",
        "203.81",
    ],
    "secondary malignant neoplasm (metastasis)": [  # general categories
        "196",  # lymph nodes
        "197",  # respiratory and digestive
        "198",  # other specified sites (bone, brain, liver etc)
        "199",  # unspecified site
    ],
    # ------------------------ new other common conditions ------------------------
    "anemias (iron deficiency, other unspecified)": [
        "280",
        "280.0",
        "280.1",
        "280.8",
        "280.9",  # iron deficiency
        "281",  # other deficiency anemias (b12, folate)
        "285.1",  # acute posthemorrhagic anemia
        "285.2",  # anemia in chronic disease
        "285.8",  # other specified anemias
        "285.9",  # anemia, unspecified
    ],
    "thyroid disorders (hypothyroidism, hyperthyroidism)": [
        "242",
        "242.0",
        "242.00",
        "242.01",
        "242.1",
        "242.2",
        "242.3",
        "242.4",
        "242.8",
        "242.9",
        "242.90",
        "242.91",  # thyrotoxicosis
        "244",
        "244.0",
        "244.1",
        "244.2",
        "244.3",
        "244.8",
        "244.9",  # acquired hypothyroidism
    ],
    "migraine": [
        "346",
        "346.0",
        "346.00",
        "346.01",
        "346.1",
        "346.10",
        "346.11",
        "346.2",
        "346.20",
        "346.21",
        "346.8",
        "346.80",
        "346.81",
        "346.9",
        "346.90",
        "346.91",
    ],
    "other headache syndromes": [
        "784.0",
        "307.81",
        "339.0",
        "339.1",
        "339.2",
        "339.3",
        "339.4",
        "339.8",
    ],  # 784.0 headache, 307.81 tension headache
    "allergic rhinitis": ["477", "477.0", "477.1", "477.2", "477.8", "477.9"],
    "obesity": [
        "278.00",
        "278.01",
        "278.03",
    ],  # 278.00 obesity nos, 278.01 morbid obesity, 278.03 overweight
    "sleep apnea": [
        "327.23",
        "780.51",
        "780.53",
        "780.57",
    ],  # 327.23 obstructive sleep apnea, others are symptoms like hypersomnia with sleep apnea
    "vertigo and dizziness": [
        "780.4",
        "386.0",
        "386.1",
        "386.10",
        "386.11",
        "386.12",
        "386.19",
        "386.2",
    ],  # 780.4 dizziness, 386 meniere's disease etc.
    "syncope and collapse": ["780.2"],
    "edema": ["782.3"],  # generalized edema
    "peripheral neuropathies": [
        "356.9",
        "357.9",
    ],  # unspecified polyneuropathy, unspecified inflammatory and toxic neuropathy
    "glaucoma": [
        "365",
        "365.0",
        "365.1",
        "365.10",
        "365.11",
        "365.12",
        "365.2",
        "365.9",
    ],
    "cataract": [
        "366",
        "366.0",
        "366.1",
        "366.10",
        "366.15",
        "366.16",
        "366.17",
        "366.9",
    ],
    "benign prostatic hyperplasia (bph)": [
        "600",
        "600.0",
        "600.00",
        "600.01",
        "600.1",
        "600.2",
        "600.9",
    ],
}

# MACE_CATEGORY_NAMES remains the same as per your definition
MACE_CATEGORY_NAMES = [
    "Acute myocardial infarction",
    "Heart failure",
    "Stroke/transient ischemic attack",
]


class ICD9App(QWidget):
    """
    Qt / PySide6 ICD-9 builder tool.

    - Loads a CSV that contains at least:
        * "Reference Key"
        * "All Diagnosis Code (ICD9)"
        * "Reference Date"
    - Uses ALL_CATEGORIES + icd9_matches(...) to create one-hot
      indicator columns for each clinical category.
    - Derives a "MACE" column if any category in MACE_CATEGORY_NAMES
      is present in that row.
    - Lets the user save the processed CSV.
    """

    def __init__(self, parent: Optional[QWidget] = None) -> None:
        super().__init__(parent)
        self.setObjectName("ICD9App")

        self._current_path: Optional[Path] = None
        self._current_df: Optional[pd.DataFrame] = None

        self._build_ui()
        self._apply_local_styles()

    # ------------------------------ UI --------------------------------- #

    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(24, 24, 24, 28)
        outer.setSpacing(18)

        # --- Header card --- #
        header_card = QFrame(self)
        header_card.setObjectName("HeaderCard")
        header_card.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        header_layout = QVBoxLayout(header_card)
        header_layout.setContentsMargins(18, 16, 18, 16)
        header_layout.setSpacing(6)

        title = QLabel("ICD-9 builder", header_card)
        title.setObjectName("TitleLabel")
        header_layout.addWidget(title)

        subtitle = QLabel(
            "Map diagnosis codes to clinical categories and flag MACE indicators "
            "from existing CSV exports.",
            header_card,
        )
        subtitle.setObjectName("SubtitleLabel")
        subtitle.setWordWrap(True)
        header_layout.addWidget(subtitle)

        outer.addWidget(header_card)

        # --- File selection card --- #
        file_card = QFrame(self)
        file_card.setObjectName("Card")
        file_layout = QVBoxLayout(file_card)
        file_layout.setContentsMargins(18, 16, 18, 16)
        file_layout.setSpacing(10)

        step1 = QLabel("1 · Select ICD-9 CSV export", file_card)
        step1.setObjectName("SectionLabel")
        file_layout.addWidget(step1)

        row = QHBoxLayout()
        row.setSpacing(10)
        file_layout.addLayout(row)

        self.select_button = QPushButton("Browse…", file_card)
        self.select_button.setObjectName("PrimaryButton")
        self.select_button.clicked.connect(self._on_select_file)
        row.addWidget(self.select_button, 0)

        self.file_label = QLabel("No file selected.", file_card)
        self.file_label.setObjectName("BodyLabel")
        self.file_label.setWordWrap(True)
        row.addWidget(self.file_label, 1)

        required = QLabel(
            'Required columns:  "Reference Key",  "All Diagnosis Code (ICD9)",  "Reference Date".',
            file_card,
        )
        required.setObjectName("HintLabel")
        required.setWordWrap(True)
        file_layout.addWidget(required)

        outer.addWidget(file_card)

        # --- Mapping overview card --- #
        map_card = QFrame(self)
        map_card.setObjectName("Card")
        map_layout = QVBoxLayout(map_card)
        map_layout.setContentsMargins(18, 16, 18, 16)
        map_layout.setSpacing(8)

        overview_title = QLabel("2 · Mapping overview", map_card)
        overview_title.setObjectName("SectionLabel")
        map_layout.addWidget(overview_title)

        total_cats = len(ALL_CATEGORIES) if "ALL_CATEGORIES" in globals() else "?"
        mace_names = ", ".join(globals().get("MACE_CATEGORY_NAMES", [])) or "—"

        self.overview_label = QLabel(
            f"This builder currently defines <b>{total_cats}</b> clinical categories. "
            f"MACE will be flagged when any of the following categories are present: "
            f"<i>{mace_names}</i>.",
            map_card,
        )
        self.overview_label.setObjectName("BodyLabel")
        self.overview_label.setWordWrap(True)
        map_layout.addWidget(self.overview_label)

        outer.addWidget(map_card)

        # --- Actions + status card --- #
        action_card = QFrame(self)
        action_card.setObjectName("Card")
        action_layout = QVBoxLayout(action_card)
        action_layout.setContentsMargins(18, 16, 18, 16)
        action_layout.setSpacing(10)

        top_row = QHBoxLayout()
        top_row.setSpacing(10)
        action_layout.addLayout(top_row)

        self.run_button = QPushButton("Run ICD-9 mapping && save…", action_card)
        self.run_button.setObjectName("PrimaryButton")
        self.run_button.setEnabled(False)
        self.run_button.clicked.connect(self._on_run_mapping)
        top_row.addWidget(self.run_button, 0)

        self.about_button = QPushButton("About", action_card)
        self.about_button.setObjectName("SecondaryButton")
        self.about_button.clicked.connect(self._on_about)
        top_row.addWidget(self.about_button, 0)

        top_row.addStretch(1)

        self.status_label = QLabel("Waiting for a CSV file…", action_card)
        self.status_label.setObjectName("StatusLabel")
        self.status_label.setWordWrap(True)
        action_layout.addWidget(self.status_label)

        outer.addWidget(action_card)

        outer.addStretch(1)

    def _apply_local_styles(self) -> None:
        accent = PALETTE.get("accent", "#4C7EF0")
        accent_dark = PALETTE.get("accent_dark", "#375FCC")
        surface = PALETTE.get("surface", "#1F232C")
        surface_high = PALETTE.get("surface_highlight", "#232837")
        surface_alt = PALETTE.get("surface_alt", "#262C3D")
        text = PALETTE.get("text_primary", "#F5F7FF")
        text_muted = PALETTE.get("text_secondary", "#B9C1D9")

        self.setStyleSheet(
            f"""
            QWidget#ICD9App {{
                background-color: {surface_high};
            }}
            QFrame#HeaderCard {{
                background-color: {surface};
                border-radius: 14px;
            }}
            QFrame#Card {{
                background-color: {surface};
                border-radius: 12px;
            }}
            QLabel#TitleLabel {{
                color: {text};
                font-size: 18px;
                font-weight: 600;
            }}
            QLabel#SubtitleLabel {{
                color: {text_muted};
                font-size: 11px;
            }}
            QLabel#SectionLabel {{
                color: {text};
                font-size: 12px;
                font-weight: 600;
            }}
            QLabel#BodyLabel {{
                color: {text};
                font-size: 11px;
            }}
            QLabel#HintLabel {{
                color: {text_muted};
                font-size: 10px;
            }}
            QLabel#StatusLabel {{
                color: {text_muted};
                font-size: 10px;
            }}
            QPushButton#PrimaryButton {{
                background-color: {accent};
                color: {text};
                border-radius: 8px;
                padding: 7px 16px;
                font-size: 11px;
                font-weight: 600;
            }}
            QPushButton#PrimaryButton:hover {{
                background-color: {accent_dark};
            }}
            QPushButton#SecondaryButton {{
                background-color: {surface_alt};
                color: {text_muted};
                border-radius: 8px;
                padding: 7px 14px;
                font-size: 10px;
                font-weight: 500;
            }}
            QPushButton#SecondaryButton:hover {{
                background-color: {surface_high};
                color: {text};
            }}
            """
        )

    # ---------------------------- Behaviour ---------------------------- #

    def _set_status(self, text: str) -> None:
        self.status_label.setText(text)
        QApplication.processEvents()

    def _on_about(self) -> None:
        QMessageBox.information(
            self,
            "About ICD-9 builder",
            (
                "ICD-9 builder (Qt version)\n\n"
                "• Loads your hospital/registry export with ICD-9 diagnosis codes.\n"
                "• Uses your curated ALL_CATEGORIES mapping and icd9_matches() helper\n"
                "  to one-hot encode categories per row.\n"
                "• Derives a MACE flag when any of the configured MACE categories\n"
                "  are present.\n\n"
                "You can edit ALL_CATEGORIES / MACE_CATEGORY_NAMES in this module\n"
                "to customise the behaviour for different projects."
            ),
        )

    def _on_select_file(self) -> None:
        start_dir = str(self._current_path.parent) if self._current_path else ""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select ICD-9 CSV export",
            start_dir,
            "CSV files (*.csv);;All files (*)",
        )
        if not file_path:
            self._set_status("No file selected.")
            return

        path = Path(file_path)
        try:
            df = pd.read_csv(path)
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Error reading CSV",
                f"Could not read CSV:\n{exc}",
            )
            self._set_status("Error reading CSV.")
            return

        required_cols = ["Reference Key", "All Diagnosis Code (ICD9)", "Reference Date"]
        missing = [c for c in required_cols if c not in df.columns]

        if missing:
            QMessageBox.critical(
                self,
                "Missing columns",
                "The selected file is missing the following required columns:\n"
                + "\n".join(f"• {c}" for c in missing),
            )
            self._set_status("CSV is missing required columns.")
            return

        rows, cols = df.shape
        self._current_df = df
        self._current_path = path
        self.file_label.setText(f"Loaded: {path.name}  ({rows} rows × {cols} columns)")
        self.run_button.setEnabled(True)
        self._set_status("CSV loaded. Ready to run ICD-9 mapping.")

    def _on_run_mapping(self) -> None:
        if self._current_df is None or self._current_path is None:
            QMessageBox.warning(
                self,
                "No CSV loaded",
                "Please select a CSV file first.",
            )
            return

        df = self._current_df.copy()
        self._set_status("Preparing category columns…")

        # Make sure helper definitions exist
        if "ALL_CATEGORIES" not in globals() or "MACE_CATEGORY_NAMES" not in globals():
            QMessageBox.critical(
                self,
                "Configuration error",
                "ALL_CATEGORIES and/or MACE_CATEGORY_NAMES are not defined.\n"
                "Please ensure they are imported or defined above this class.",
            )
            self._set_status("Configuration error: missing mapping definitions.")
            return

        # Initialize category columns and MACE
        new_cols = pd.DataFrame(
            0,
            index=df.index,
            columns=list(ALL_CATEGORIES.keys()) + ["MACE"],
        )
        df = pd.concat([df, new_cols], axis=1)

        total_rows = len(df)
        for i in range(total_rows):
            raw = str(df.at[i, "All Diagnosis Code (ICD9)"])
            codes = [c for c in re.split(r"[^\w\.]", raw) if c]

            any_mace = False
            for cat, code_list in ALL_CATEGORIES.items():
                if any(icd9_matches(code, code_list) for code in codes):
                    df.at[i, cat] = 1
                    if cat in MACE_CATEGORY_NAMES:
                        any_mace = True

            df.at[i, "MACE"] = 1 if any_mace else 0

            if i % 250 == 0:
                self._set_status(
                    f"Processing ICD-9 mapping…  row {i + 1} / {total_rows}"
                )

        self._set_status("Mapping complete. Preparing to save…")

        default_name = self._current_path.stem + "_icd9_mapped.csv"
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save processed CSV",
            str(self._current_path.with_name(default_name)),
            "CSV files (*.csv);;All files (*)",
        )
        if not save_path:
            self._set_status("Save cancelled.")
            return

        output_cols = ["Reference Key", "MACE", "Reference Date"] + list(
            ALL_CATEGORIES.keys()
        )

        try:
            df[output_cols].to_csv(save_path, index=False)
        except Exception as exc:
            QMessageBox.critical(
                self,
                "Error saving CSV",
                f"Could not save CSV:\n{exc}",
            )
            self._set_status("Error while saving CSV.")
            return

        QMessageBox.information(
            self,
            "Success",
            f"Processed CSV saved to:\n{save_path}",
        )
        self._set_status("Conversion successful. Ready for next file.")


# Standalone test harness
if __name__ == "__main__":
    import sys

    app = QApplication(sys.argv)
    w = ICD9App()
    w.resize(780, 480)
    w.show()
    sys.exit(app.exec())
