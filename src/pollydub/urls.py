"""
URL configuration for pollydub project.

The `urlpatterns` list routes URLs to views. For more information please see:
	https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
	1. Add an import:  from my_app import views
	2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
	1. Add an import:  from other_app.views import Home
	2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
	1. Import the include() function: from django.urls import include, path
	2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""

from django.contrib import admin
from django.urls import include, path
from django.conf import settings

urlpatterns = [

	# Admin
	path('admin/', include('admin_honeypot.urls', namespace='admin_honeypot')),
	path('himitsu/', admin.site.urls),

	# Apps (don't add path '' otherwise redirect_url() will break)
	path('', include('custom_auth.urls')),
	path('', include('home.urls')),
	path('', include('apis.urls')),
	path('', include('core.urls')),
	path('', include('dictionaries.urls')),
	path('', include('downloads.urls')),
	path('', include('dubs.urls')),
	path('', include('encodes.urls')),
	path('', include('files.urls')),
	path('', include('languages.urls')),
	# path('', include('metrics.urls')),
	path('', include('ollamaai.urls')),
	path('', include('searches.urls')),
	# path('', include('subscriptions.urls')),
	path('', include('system_status.urls')),
	path('', include('transcriptions.urls')),
	path('', include('translations.urls')),
	path('', include('uploads.urls')),
]


# Admin site configuration
admin.site.site_header = "PollyDub Administration"
admin.site.site_title = "PollyDub"
admin.site.index_title = "Admin"


# Static and Media files are locally stored in DEBUG mode
if settings.DEBUG:
	import debug_toolbar
	from django.conf.urls.static import static
	urlpatterns += [
		path('__debug__/', include(debug_toolbar.urls)),
	] + static(settings.STATIC_URL, document_root=settings.STATIC_ROOT) + static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
