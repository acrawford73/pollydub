from django.utils.html import escape
from django.utils.safestring import mark_safe
from django.utils.html import format_html

from transcriptions.utils.srt_tools import format_ts

from django import template
register = template.Library()



@register.simple_tag
def row(extra_classes=""):
    return format_html('<div class="row {}">', extra_classes)


@register.simple_tag
def endrow():
    return format_html('</div>')


@register.simple_tag
def col(extra_classes=""):
    return format_html('<div class="col {}">', extra_classes)


@register.simple_tag
def endcol():
    return format_html('</div>')


@register.filter
def query_param(query_dict, key):
	"""Return a query string parameter value, or empty string if missing."""
	if query_dict is None:
		return ''
	return query_dict.get(key, '')


@register.filter
def duration_format(value):
    """
    Convert duration in seconds to "h m s" format.
    Examples:
        3665 -> "1h 1m 5s"
        125 -> "2m 5s"
        45 -> "45s"
    """
    if value is None:
        return ""
    
    try:
        total_seconds = int(float(value))
    except (ValueError, TypeError):
        return ""
    
    if total_seconds < 0:
        return ""
    
    hours = total_seconds // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60
    
    parts = []
    if hours > 0:
        parts.append(f"{hours}h")
    if minutes > 0:
        parts.append(f"{minutes}m")
    if seconds > 0 or len(parts) == 0:
        parts.append(f"{seconds}s")
    
    return " ".join(parts)


@register.filter
def srt_timestamp_format(value):
    """
    Convert seconds to SRT timestamp format (HH:MM:SS,mmm).
    Examples:
        3665 -> "01:01:05,000"
        125 -> "02:05,000"
        45 -> "00:45,000"
    """
    if value is None:
        return ""
    return format_ts(value)


@register.filter
def div(value, arg):
    """
    Divide the value by the argument.
    Examples:
        10|div:2 -> 5.0
        100|div:4 -> 25.0
    """
    try:
        return float(value) / float(arg)
    except (ValueError, TypeError, ZeroDivisionError):
        return ""


@register.filter
def mul(value, arg):
    """
    Multiply the value by the argument.
    Examples:
        5|mul:2 -> 10.0
        25|mul:4 -> 100.0
    """
    try:
        return float(value) * float(arg)
    except (ValueError, TypeError):
        return ""


@register.filter
def sub(value, arg):
    """
    Subtract the argument from the value.
    Examples:
        10|sub:3 -> 7.0
        100|sub:25 -> 75.0
    """
    try:
        return float(value) - float(arg)
    except (ValueError, TypeError):
        return ""

