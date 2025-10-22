# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Equipment Log DocType Controller.

Tracks equipment usage, fuel consumption, and downtime.
"""

import frappe
from frappe import _
from frappe.model.document import Document


class EquipmentLog(Document):
	"""Equipment Log controller.

	Tracks:
	- Equipment run hours
	- Fuel consumption
	- Downtime and reasons
	"""

	def validate(self) -> None:
		"""Validate Equipment Log."""
		self.validate_unique_asset_date()

	def validate_unique_asset_date(self) -> None:
		"""Ensure only one log per asset per date."""
		if not self.is_new():
			return

		existing = frappe.db.exists("Equipment Log", {
			"asset": self.asset,
			"date": self.date,
			"name": ["!=", self.name]
		})

		if existing:
			frappe.throw(_("Equipment Log already exists for Asset {0} on {1}").format(
				self.asset, frappe.format(self.date, {"fieldtype": "Date"})
			))
