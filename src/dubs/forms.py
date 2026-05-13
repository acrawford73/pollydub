from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

from .models import Dub
from languages.models import Language


class DubForm(forms.ModelForm):
	class Meta:
		model = Dub
		fields = ['target_language']
		labels = {
			'target_language': 'Language',
		}