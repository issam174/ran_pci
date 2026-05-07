import pandas as pd
from .models import SiteRadio

def import_excel_service(file):
    df = pd.read_excel(file)

    objects = []

    for _, row in df.iterrows():
        objects.append(SiteRadio(
            site_name=row['site_name'],
            cell_name=row['cell_name'],
            pci=row['pci'],
            dlnarfcn=row['dlnarfcn'],
            x=row['x'],
            y=row['y'],
            azimuth=row['azimuth'],
            
        ))

    SiteRadio.objects.bulk_create(objects)