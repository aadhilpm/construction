# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Daily Site Report DocType Controller.

Captures daily site activities including manpower, machinery, and materials.
"""

from typing import TYPE_CHECKING

import frappe
from frappe import _
from frappe.model.document import Document

if TYPE_CHECKING:
	from construction.construction.doctype.daily_site_report_manpower.daily_site_report_manpower import DailySiteReportManpower
	from construction.construction.doctype.daily_site_report_machinery.daily_site_report_machinery import DailySiteReportMachinery
	from construction.construction.doctype.daily_site_report_material.daily_site_report_material import DailySiteReportMaterial


class DailySiteReport(Document):
	"""Daily Site Report controller.

	Captures daily site operations:
	- Manpower deployment
	- Machinery usage
	- Materials consumed
	"""

	# Type hint for child tables
	manpower: list["DailySiteReportManpower"]
	machinery: list["DailySiteReportMachinery"]
	material: list["DailySiteReportMaterial"]

	def validate(self) -> None:
		"""Validate Daily Site Report."""
		self.validate_unique_date_for_project()

	def validate_unique_date_for_project(self) -> None:
		"""Ensure only one report per project per date."""
		if not self.is_new():
			return

		existing = frappe.db.exists("Daily Site Report", {
			"project": self.project,
			"date": self.date,
			"name": ["!=", self.name]
		})

		if existing:
			frappe.throw(_("Daily Site Report already exists for Project {0} on {1}").format(
				self.project, frappe.format(self.date, {"fieldtype": "Date"})
			))
