import numpy as np
from sklearn.neighbors import BallTree
import pandas as pd


def suggest_multi_pci(df, new_site, nb_sectors=3, radius_km=5):

    if df.empty:
        return list(range(nb_sectors))

    coords = np.radians(df[['y', 'x']].values)
    tree = BallTree(coords, metric='haversine')

    new_coord = np.radians([[new_site['y'], new_site['x']]])
    neighbors = tree.query_radius(new_coord, r=radius_km / 6371)[0]

    used_pci = set(df.iloc[neighbors]['pci'].tolist())

    results = []

    for pci in range(504):

        if pci in used_pci:
            continue

        # éviter mod3 conflit
        if any((pci % 3) == (p % 3) for p in used_pci):
            continue

        results.append(pci)

        if len(results) == nb_sectors:
            break

    return results