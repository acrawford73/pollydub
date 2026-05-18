from django import forms
from crispy_forms.helper import FormHelper
from crispy_forms.layout import Submit

from .models import Dub
from languages.models import Language

# Dub form must:
# - Offer transcription with original language
# - Offer any available translations by language
# - Offer voice selection for each language


class DubForm(forms.Form):
	""" 
	Form for selecting a language(s) for dubbing. 
	"""
	model = Dub
	language = forms.ModelChoiceField(
		queryset=Language.objects.filter(enabled=True).exclude(language_code="en").order_by('language_name'),
		required=True,
		label='Dub Audio',
	)
	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.helper = FormHelper()
		self.helper.form_method = 'post'
		self.helper.add_input(Submit('submit', 'Create Voiceover'))
