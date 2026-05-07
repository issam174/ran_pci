from django import forms
from .models import SiteRadio

class SiteRadioForm(forms.ModelForm):
    class Meta:
        model = SiteRadio
        fields = '__all__'