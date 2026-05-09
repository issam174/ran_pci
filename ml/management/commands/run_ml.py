from django.core.management.base import BaseCommand
from core.models import SiteRadio
from ml.utils import predict_pci
import pandas as pd

class Command(BaseCommand):

    def handle(self, *args, **kwargs):

        qs = SiteRadio.objects.all().values(
            'id',
            'pci',
            'dlnarfcn',
            'x',
            'y'
        )

        df = pd.DataFrame(list(qs))

        if df.empty:
            self.stdout.write("No data")
            return

        # 🔥 ML prediction
        df["ml_result"] = predict_pci(df)

        # 🔥 BULK UPDATE (IMPORTANT)
        objs = [
            SiteRadio(
                id=row["id"],
                ml_result=row["ml_result"]
            )
            for _, row in df.iterrows()
        ]

        SiteRadio.objects.bulk_update(objs, ["ml_result"])

        self.stdout.write(self.style.SUCCESS(
            f"ML run completed on {len(df)} sites"
        ))