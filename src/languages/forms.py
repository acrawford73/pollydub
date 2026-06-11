from django import forms

from .models import Font, Language, LanguageFontUser


class LanguageFontUserForm(forms.ModelForm):
	class Meta:
		model = LanguageFontUser
		fields = ['language', 'font']

	def __init__(self, *args, **kwargs):
		self.owner = kwargs.pop('owner', None)
		super().__init__(*args, **kwargs)
		self.fields['language'].queryset = Language.objects.filter(enabled=True)
		self.fields['font'].queryset = Font.objects.filter(enabled=True)

	def clean(self):
		cleaned_data = super().clean()
		language = cleaned_data.get('language')
		owner = self.owner or getattr(self.instance, 'owner_id', None)

		if owner and language:
			qs = LanguageFontUser.objects.filter(owner=owner, language=language)
			if self.instance.pk:
				qs = qs.exclude(pk=self.instance.pk)
			if qs.exists():
				raise forms.ValidationError('You already have a font override for this language.')

		return cleaned_data
