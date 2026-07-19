# Project Development

Django Python files follow these basic rules.

## Import Order

- Python only packages
- Django specific packages
- App custom_user, views, models, forms, tasks
- App utilities
- Logger app
- Base paths
- Functions
- Classes

## Spacing

- One space between import groups
- Two spaces between classes and functions
- Three spaces under imports
- Keep logger commands on the same line
- Database queries may cross multiple lines

## Naming

- No underscore character at the beginning of functions or class names
- All task function names must end with '_task'

## Helper Functions

- Only use if called from multiple places
- Avoid unless necessary