from django import forms

class AlarmUploadForm(forms.Form):
    file = forms.FileField(label="Fichier Excel des alarmes PCI")