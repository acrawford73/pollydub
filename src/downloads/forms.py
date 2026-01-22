from django import forms

from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

from .models import Download


class DownloadForm(forms.ModelForm):
	class Meta:
		model = Download
		fields = ['download_url']
		labels = {
			'download_url': 'Download URL',
		}
