import os
from pathlib import Path
from decouple import config
from decouple import Csv
from datetime import datetime

BASE_DIR = Path(__file__).resolve().parent.parent



### Logging Configuration
LOGS_DIR = os.path.join(BASE_DIR, 'logs')
error_filename = os.path.join(LOGS_DIR, 'django.log')
if not os.path.exists(LOGS_DIR):
	try:
		os.mkdir(LOGS_DIR)
	except PermissionError:
		pass

if not os.path.isfile(error_filename):
	open(error_filename, 'a').close()


LOG_LEVEL_DJANGO = config('LOG_LEVEL_DJANGO', default='INFO')
LOG_LEVEL_APPS = config('LOG_LEVEL_APPS', default='INFO')

LOGGING = {
	'version': 1,
	'disable_existing_loggers': False,
	'filters': {
		'require_debug_false': {
			'()': 'django.utils.log.RequireDebugFalse',
		},
	},
	'formatters': {
		'default': {
			#'format': '{levelname} {asctime} {name} {module} {message}',
			'format': '{levelname} {asctime} {name} {message}',
			'style': '{',
		},
		'verbose': {
			'format': '{levelname} {asctime} {name} {module} {process:d} {thread:d} {message}',
			'style': '{',
		},
	},
	'handlers': {
		'file': {
			'class': 'logging.handlers.RotatingFileHandler',
			'filename': error_filename,
			'formatter': 'default',
			'maxBytes': 1024 * 1024 * 2,  # 2 MB
			'backupCount': 5,
		},
		'console': {
			'class': 'logging.StreamHandler',
			'stream': 'ext://sys.stdout',
			'formatter': 'default',
		},
		# 'mail_admins': {
		# 	'level': 'ERROR',
		# 	'class': 'django.utils.log.AdminEmailHandler',
		# 	'filters': ['require_debug_false'],
		# },
	},
	'loggers': {
		'django': {
			'handlers': ['file', 'console'],
			#'handlers': ['console'],
			'level': LOG_LEVEL_DJANGO,
			'propagate': True,
		},
		'core': {
			'handlers': ['file', 'console'],
			'level': LOG_LEVEL_APPS,
			'propagate': False,
		},
		'encodes': {
			'handlers': ['file', 'console'],
			'level': LOG_LEVEL_APPS,
			'propagate': False,
		},
		'files': {
			'handlers': ['file', 'console'],
			'level': LOG_LEVEL_APPS,
			'propagate': False,
		},
		'transcriptions': {
			'handlers': ['file', 'console'],
			'level': LOG_LEVEL_APPS,
			'propagate': False,
		},
		'translations': {
			'handlers': ['file', 'console'],
			'level': LOG_LEVEL_APPS,
			'propagate': False,
		},
		'uploads': {
			'handlers': ['file', 'console'],
			'level': LOG_LEVEL_APPS,
			'propagate': False,
		},
	},
# 	'root': {
# 		#'handlers': ['file', 'console'],
# 		'handlers': ['console'],
# 		'level': LOG_LEVEL_DJANGO,
# 	},
}
