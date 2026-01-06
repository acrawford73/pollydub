from django import forms

from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

from files.models import Media


class DownloadForm(forms.ModelForm):
	class Meta:
		model = Media
		fields = ['url']
		labels = {
			'url': 'Download URL',
		}
