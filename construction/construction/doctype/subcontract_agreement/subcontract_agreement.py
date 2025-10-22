# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Subcontract Agreement DocType Controller.

Manages subcontractor agreements with scope, payment terms, and retention.
"""

from typing import TYPE_CHECKING

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

if TYPE_CHECKING:
	from construction.construction.doctype.measurement_sheet.measurement_sheet import MeasurementSheet


class SubcontractAgreement(Document):
	"""Subcontract Agreement controller.

	Manages subcontractor agreements with:
	- BOQ scope definition
	- Payment terms
	- Retention and mobilization advance
	"""

	# Type hint for child tables
	boq_scope: list["MeasurementSheet"]

	def validate(self) -> None:
		"""Validate Subcontract Agreement before save/submit."""
		self.calculate_scope_totals()

	def calculate_scope_totals(self) -> None:
		"""Calculate total scope value from measurement sheets."""
		if self.boq_scope:
			total = sum(flt(item.amount) for item in self.boq_scope)
			# Update contract value if different
			if not self.contract_value:
				self.contract_value = total
