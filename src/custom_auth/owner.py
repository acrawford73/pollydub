from django.views.generic import CreateView, UpdateView, DeleteView, ListView, DetailView, TemplateView, FormView
from django.views import View
from django.contrib.auth.mixins import LoginRequiredMixin


class OwnerListView(LoginRequiredMixin, ListView):
	"""
	Sub-class the ListView to pass the request to the form.
	Owner's ListView is used to list the objects owned by the user.
	"""
	def get_queryset(self):
		qs = super(OwnerListView, self).get_queryset()
		# if self.request.user.is_staff:
		#     return qs
		# else:
		#     return qs.filter(owner=self.request.user)
		return qs.filter(owner=self.request.user)


class OwnerDetailView(LoginRequiredMixin, DetailView):
	"""
	Sub-class the DetailView to pass the request to the form.
	Owner's DetailView is used to view the details of an object owned by the user.
	"""
	def get_queryset(self):
		qs = super(OwnerDetailView, self).get_queryset()
		if self.request.user.is_staff:
			return qs
		else:
			return qs.filter(owner=self.request.user)


class OwnerCreateView(LoginRequiredMixin, CreateView):
	"""
	Sub-class of the CreateView to automatically pass the Request to the Form
	and add the owner to the saved object.
	Owner's CreateView is used to create a new object owned by the user.
	"""

	# Saves the form instance, sets the current object for the view, and redirects to get_success_url().
	def form_valid(self, form):
		#print('form_valid called')
		object = form.save(commit=False)
		object.owner = self.request.user
		object.save()
		return super(OwnerCreateView, self).form_valid(form)


class OwnerUpdateView(LoginRequiredMixin, UpdateView):
	"""
	Sub-class the UpdateView to pass the request to the form and limit the
	queryset to the requesting user.
	Owner's UpdateView is used to update an object owned by the user.
	"""

	def get_queryset(self):
		#print('update get_queryset called')
		""" Limit a User to only modifying their own data. """
		qs = super(OwnerUpdateView, self).get_queryset()
		if self.request.user.is_staff:
			return qs
		else:
			return qs.filter(owner=self.request.user)


class OwnerDeleteView(LoginRequiredMixin, DeleteView):
	"""
	Sub-class the DeleteView to restrict a User from deleting other user's data.
	Owner's DeleteView is used to delete an object owned by the user.
	"""

	def get_queryset(self):
		#print('delete get_queryset called')
		qs = super(OwnerDeleteView, self).get_queryset()
		if self.request.user.is_staff:
			return qs
		else:
			return qs.filter(owner=self.request.user)


class OwnerTemplateView(LoginRequiredMixin, TemplateView):
	"""
	Sub-class the TemplateView to pass the request to the template.
	Owner's TemplateView is used to view a template owned by the user.
	"""
	def get_queryset(self):
		qs = super(OwnerTemplateView, self).get_queryset()
		return qs.filter(owner=self.request.user)


class OwnerFormView(LoginRequiredMixin, FormView):
	"""
	Sub-class the ListView to pass the request to the form.
	Owner's FormView is used to view a form owned by the user.
	"""
	def get_queryset(self):
		qs = super(OwnerFormView, self).get_queryset()
		return qs.filter(owner=self.request.user)


class OwnerView(LoginRequiredMixin, View):
	"""
	Sub-class the View to pass the request.
	Owner's View is used to view a view owned by the user.
	"""
	def get_queryset(self):
		qs = super(OwnerView, self).get_queryset()
		return qs.filter(owner=self.request.user)



# References

# https://docs.djangoproject.com/en/4.2/ref/class-based-views/mixins-editing/#django.views.generic.edit.ModelFormMixin.form_valid
# https://stackoverflow.com/questions/862522/django-populate-user-id-when-saving-a-model
# https://stackoverflow.com/a/15540149
# https://stackoverflow.com/questions/5531258/example-of-django-class-based-deleteview
