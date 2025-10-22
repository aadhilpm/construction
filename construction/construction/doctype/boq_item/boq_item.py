# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""BOQ Item DocType Controller.

Standalone DocType for Bill of Quantity items with rate build-up support.
"""

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt


class BOQItem(Document):
	"""BOQ Item controller.

	Represents a single line item in a Bill of Quantity with detailed rate build-up.
	"""

	def validate(self) -> None:
		"""Validate BOQ Item before save.

		- Set project and cost_center from parent BOQ
		- Calculate amount
		- Validate rate build-up
		"""
		self.set_parent_details()
		self.calculate_amount()
		self.validate_rate_build_up()

	def set_parent_details(self) -> None:
		"""Set project and cost_center from parent Bill of Quantity."""
		if self.bill_of_quantity and not self.project:
			boq = frappe.get_cached_doc("Bill of Quantity", self.bill_of_quantity)
			self.project = boq.project
			self.cost_center = boq.cost_center

	def calculate_amount(self) -> None:
		"""Calculate item amount from quantity and rate."""
		self.amount = flt(self.qty) * flt(self.rate)

	def validate_rate_build_up(self) -> None:
		"""Validate rate build-up matches item rate.

		If rate build-up is provided, sum should match item rate.
		"""
		if not hasattr(self, 'rate_build_up') or not self.rate_build_up:
			return

		# Calculate each rate build-up line
		for rbu in self.rate_build_up:
			rbu.cost = flt(rbu.qty) * flt(rbu.rate)

		# Sum total cost
		total_cost = sum(flt(rbu.cost) for rbu in self.rate_build_up)

		# Allow small rounding differences (1 paisa/cent)
		if abs(flt(self.rate) - total_cost) > 0.01:
			frappe.msgprint(
				_("Rate ({0}) does not match total rate build-up cost ({1})").format(
					self.rate, total_cost
				),
				indicator="orange",
				alert=True
			)

	def on_trash(self) -> None:
		"""Check if BOQ is submitted before allowing deletion."""
		if self.bill_of_quantity:
			boq_status = frappe.db.get_value("Bill of Quantity", self.bill_of_quantity, "docstatus")
			if boq_status == 1:
				frappe.throw(_("Cannot delete BOQ Item from a submitted Bill of Quantity"))
