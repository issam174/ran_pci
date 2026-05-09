from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import SiteRadio
from ml.utils import predict_pci

@receiver(post_save, sender=SiteRadio)
def run_ml(sender, instance, created, **kwargs):
    if created:
        instance.ml_result = predict_pci({
            "pci": instance.pci,
            "x": instance.x,
            "y": instance.y,
            "dlnarfcn": instance.dlnarfcn
        })
        instance.save()