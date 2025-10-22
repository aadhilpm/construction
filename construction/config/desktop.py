# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Desktop configuration for Construction app.

Defines workspace cards and shortcuts for the Construction module.
"""

from frappe import _


def get_data():
	"""Return desktop icons configuration.

	Returns:
		List of module cards with icons and links
	"""
	return [
		{
			"module_name": "Construction",
			"category": "Modules",
			"label": _("Construction"),
			"color": "#FF8C00",
			"icon": "fa fa-building",
			"type": "module",
			"description": _("Construction Project Management")
		}
	]
