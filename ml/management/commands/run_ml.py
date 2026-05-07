from django.core.management.base import BaseCommand
from core.models import SiteRadio
from ml.utils import predict_pci
import pandas as pd


class Command(BaseCommand):

    def handle(self, *args, **kwargs):

        qs = SiteRadio.objects.all().values(
            'id',
            'site_name',
            'cell_name',
            'pci',
            'dlnarfcn',
            'x',
            'y',
            'azimuth'
        )

        df = pd.DataFrame(list(qs))

        if df.empty:
            self.stdout.write("No data")
            return

        df = predict_pci(df)

        for _, row in df.iterrows():
            SiteRadio.objects.filter(id=row['id']).update(
                ml_result=row['ml_result']
            )

        self.stdout.write(self.style.SUCCESS("ML run completed"))