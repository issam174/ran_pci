
from .models import SiteRadio
from django import forms



class SiteForm(forms.ModelForm):
    class Meta:
        model = SiteRadio
        fields = "__all__"


