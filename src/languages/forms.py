from django import forms

from .models import Font, Language, LanguageFontUser


class LanguageFontUserForm(forms.ModelForm):
	class Meta:
		model = LanguageFontUser
		fields = ['language', 'font']

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)
		self.fields['language'].queryset = Language.objects.filter(enabled=True)
		self.fields['font'].queryset = Font.objects.filter(enabled=True)
