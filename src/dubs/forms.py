from django import forms
from .models import Dub


class DubForm(forms.ModelForm):
	class Meta:
		model = Dub
		fields = ['target_language']
		labels = {
			'target_language': 'Language',
		}