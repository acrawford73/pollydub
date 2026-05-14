from django import forms
from django.db.models import Q

from .models import Media, Language


class MediaForm(forms.ModelForm):
	class Meta:
		model = Media
		fields = [
			'title',
			'description',
			'content_type',
			'original_language',
		]

	def __init__(self, *args, **kwargs):
		super().__init__(*args, **kwargs)

		current_id = getattr(self.instance, 'original_language_id', None)

		query = Q(enabled=True)

		if current_id:
			query |= Q(pk=current_id)

		self.fields['original_language'].queryset = (
			Language.objects
			.filter(query)
			.order_by('language_name')
		)
