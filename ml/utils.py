import numpy as np
import pandas as pd
from sklearn.neighbors import BallTree
import joblib
import os

# =========================
# LOAD MODEL
# =========================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(BASE_DIR, "ml_model", "pci_model_no_intrasite.pkl")

model = joblib.load(MODEL_PATH)


# =========================
# MAIN FUNCTION
# =========================

def predict_pci(df):
    df = df.copy().reset_index(drop=True)

    # --- convert coordinates ---
    coords = np.radians(df[['y', 'x']].values)

    # --- build spatial index ---
    tree = BallTree(coords, metric='haversine')
    radius = 5 / 6371  # 5 km

    neighbors = tree.query_radius(coords, r=radius)

    pci = df['pci'].values
    site = df['site_name'].values

    n = len(df)

    nb_neighbors = np.zeros(n)
    same_pci_neighbors = np.zeros(n)
    mod3_conflict = np.zeros(n)

    # =========================
    # FAST LOOP (optimized)
    # =========================

    for i, neigh in enumerate(neighbors):

        # remove self
        neigh = neigh[neigh != i]

        if len(neigh) == 0:
            continue

        # filter same site (vectorized)
        valid = site[neigh] != site[i]
        neigh = neigh[valid]

        if len(neigh) == 0:
            continue

        nb_neighbors[i] = len(neigh)

        same_pci_neighbors[i] = np.sum(pci[neigh] == pci[i])

        mod3_conflict[i] = np.sum((pci[neigh] % 3) == (pci[i] % 3))

    # =========================
    # ADD FEATURES
    # =========================

    df['nb_neighbors'] = nb_neighbors.astype(int)
    df['same_pci_neighbors'] = same_pci_neighbors.astype(int)
    df['mod3_conflict'] = mod3_conflict.astype(int)

    # =========================
    # MODEL PREDICTION
    # =========================

    X = df[
        [
            'pci',
            'dlnarfcn',
            'x',
            'y',
            'azimuth',
            'nb_neighbors',
            'same_pci_neighbors',
            'mod3_conflict'
        ]
    ]

    pred = model.predict(X)

    mapping = {
        0: "OK",
        1: "PCI Collision",
        2: "PCI Confusion",
        3: "PCI Mod3 Conflict"
    }

    df['ml_result'] = pd.Series(pred).map(mapping)

    return df