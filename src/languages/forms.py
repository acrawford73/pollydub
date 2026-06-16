from django import forms

from .models import Font, FontStyle, Language, LanguageFontUser


class LanguageFontUserForm(forms.ModelForm):
	class Meta:
		model = LanguageFontUser
		fields = ['language', 'font__font_name', 'font_style', 'font_size']

	def __init__(self, *args, **kwargs):
		self.owner = kwargs.pop('owner', None)
		super().__init__(*args, **kwargs)
		self.fields['language'].queryset = Language.objects.filter(enabled=True)
		self.fields['font__font_name'].queryset = Font.objects.filter(enabled=True)
		self.fields['font_style'].queryset = FontStyle.objects.all()
		self.fields['font_size'].widget = forms.NumberInput(attrs={'min': 15, 'max': 30, 'step': 1})
		self.fields['font_size'].initial = 22
		self.fields['font_size'].help_text = 'The subtitle font size in points.'
		self.fields['font_size'].label = 'Font Size'

	def clean(self):
		cleaned_data = super().clean()
		language = cleaned_data.get('language')
		font = cleaned_data.get('font__font_name')
		font_style = cleaned_data.get('font_style')
		font_size = cleaned_data.get('font_size')
		owner = self.owner or getattr(self.instance, 'owner_id', None)

		if font and font_style:
			qs = Font.objects.filter(font_name=font, font_style=font_style, enabled=True)
			if not qs.exists():
				raise forms.ValidationError('Invalid font or font style.')

		if font_size and (font_size < 15 or font_size > 30):
			raise forms.ValidationError('Font size must be between 15 and 30 points.')

		if owner and language:
			qs = LanguageFontUser.objects.filter(owner=owner, language=language)
			if self.instance.pk:
				qs = qs.exclude(pk=self.instance.pk)
			if qs.exists():
				raise forms.ValidationError('You already have a font override for this language.')

		return cleaned_data
