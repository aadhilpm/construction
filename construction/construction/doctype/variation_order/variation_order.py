# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Variation Order DocType Controller.

Handles project variations (additions/reductions) to the BOQ.
"""

from typing import TYPE_CHECKING

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

if TYPE_CHECKING:
	from construction.construction.doctype.variation_order_item.variation_order_item import VariationOrderItem


class VariationOrder(Document):
	"""Variation Order controller.

	Manages changes to project scope:
	- Additions or reductions
	- Impact on cost and schedule
	"""

	# Type hint for child tables
	affected_items: list["VariationOrderItem"]

	def validate(self) -> None:
		"""Validate Variation Order before save/submit."""
		self.validate_items()
		self.calculate_value_change()

	def validate_items(self) -> None:
		"""Validate affected items."""
		if not self.affected_items:
			frappe.throw(_("Variation Order must have at least one affected item"))

	def calculate_value_change(self) -> None:
		"""Calculate total value change from affected items."""
		self.value_change = sum(flt(item.amount_delta) for item in self.affected_items)

		# For reductions, make value negative
		if self.type == "Reduction" and self.value_change > 0:
			self.value_change = -self.value_change
