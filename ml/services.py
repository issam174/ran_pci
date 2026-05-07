import pandas as pd
from core.models import SiteRadio


def get_ml_kpis():

    qs = SiteRadio.objects.all().values('ml_result')
    df = pd.DataFrame(list(qs))

    if df.empty:
        return {
            "total": 0,
            "ok": 0,
            "collision": 0,
            "confusion": 0,
            "mod3": 0,
        }

    return {
        "total": len(df),
        "ok": (df["ml_result"] == "OK").sum(),
        "collision": (df["ml_result"] == "PCI Collision").sum(),
        "confusion": (df["ml_result"] == "PCI Confusion").sum(),
        "mod3": (df["ml_result"] == "PCI Mod3 Conflict").sum(),
    }