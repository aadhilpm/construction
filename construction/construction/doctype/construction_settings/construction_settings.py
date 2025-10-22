# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Construction Settings DocType Controller.

Single DocType for app-wide configuration.
"""

from frappe.model.document import Document


class ConstructionSettings(Document):
	"""Construction Settings controller.

	Manages app-level settings for:
	- Billing defaults (retention %)
	- Retention accounts
	- Stock management rules
	"""

	pass
