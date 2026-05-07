from django.db import models



class AlarmPCI(models.Model):
    site_name = models.CharField(max_length=100, db_index=True)
    alarme = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.site_name} - {self.alarme}"
class SiteRadio(models.Model):
    site_name = models.CharField(max_length=100)
    cell_name = models.CharField(max_length=100)
    pci = models.IntegerField(null=True, blank=True)
    
    dlnarfcn = models.IntegerField(null=True, blank=True)
    x = models.FloatField(null=True, blank=True)
    y = models.FloatField(null=True, blank=True)
    azimuth = models.IntegerField(null=True, blank=True)
    ml_result = models.CharField(max_length=50, null=True, blank=True)

    @property
    def pci_mod3(self):
        if self.pci is None:
            return None
        return self.pci % 3

    class Meta:
        db_table = "core_siteradio"
        managed = True