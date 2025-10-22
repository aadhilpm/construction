# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Progress Bill DocType Controller.

Handles client progress billing (RA Bills) with cumulative calculations.
"""

from typing import TYPE_CHECKING

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

if TYPE_CHECKING:
	from construction.construction.doctype.progress_bill_item.progress_bill_item import ProgressBillItem


class ProgressBill(Document):
	"""Progress Bill controller.

	Manages client billing with:
	- Cumulative quantity tracking
	- Retention calculation
	- Advance adjustment
	"""

	# Type hint for child tables
	items: list["ProgressBillItem"]

	def validate(self) -> None:
		"""Validate Progress Bill before save/submit."""
		self.validate_dates()
		self.fetch_boq_rates()
		self.calculate_cumulative_quantities()
		self.calculate_amounts()
		self.calculate_totals()
		self.update_status()

	def on_submit(self) -> None:
		"""Update status on submit."""
		self.status = "Submitted"
		self.db_set("status", "Submitted", update_modified=False)

	def on_cancel(self) -> None:
		"""Update status on cancel."""
		self.status = "Cancelled"
		self.db_set("status", "Cancelled", update_modified=False)

	def validate_dates(self) -> None:
		"""Validate billing period dates."""
		if self.billing_period_from and self.billing_period_to:
			if self.billing_period_from > self.billing_period_to:
				frappe.throw(_("Billing Period From cannot be after Billing Period To"))

	def fetch_boq_rates(self) -> None:
		"""Fetch rates from BOQ items."""
		for item in self.items:
			if item.boq_item and not item.rate:
				boq_item = frappe.get_cached_doc("BOQ Item", item.boq_item)
				item.rate = boq_item.rate

	def calculate_cumulative_quantities(self) -> None:
		"""Calculate cumulative quantities and previous cumulative for each item."""
		from construction.construction.utils.progress_utils import get_previous_cumulative_qty

		for item in self.items:
			if not item.boq_item:
				continue

			# Get previous cumulative qty (from all prior submitted bills)
			item.prev_cum_qty = get_previous_cumulative_qty(
				item.boq_item,
				self.project,
				self.name  # Exclude current bill
			)

			# Calculate new cumulative
			item.cum_qty = flt(item.prev_cum_qty) + flt(item.this_period_qty)

	def calculate_amounts(self) -> None:
		"""Calculate amounts and retention for each item."""
		if not self.items:
			frappe.throw(_("Progress Bill must have at least one item"))

		for item in self.items:
			# This period amount
			item.this_period_amount = flt(item.this_period_qty) * flt(item.rate)

			# Retention on this period amount
			item.retention_amount = (
				flt(item.this_period_amount) * flt(self.retention_percent) / 100
			)

	def calculate_totals(self) -> None:
		"""Calculate total amounts."""
		# Sum all this period amounts
		gross_this_period = sum(flt(item.this_period_amount) for item in self.items)

		# Total retention
		total_retention = sum(flt(item.retention_amount) for item in self.items)

		# Net amount = Gross - Retention - Advance Adjustment
		self.net_this_period = (
			gross_this_period - total_retention - flt(self.advance_adjustment_amount)
		)

		# Cumulative certified (sum of all cumulative amounts)
		self.cumulative_certified = sum(
			flt(item.cum_qty) * flt(item.rate) for item in self.items
		)

	def update_status(self) -> None:
		"""Update status based on document state."""
		if self.docstatus == 0:
			self.status = "Draft"
		elif self.docstatus == 1:
			self.status = "Submitted"
		elif self.docstatus == 2:
			self.status = "Cancelled"


@frappe.whitelist()
def make_sales_invoice_from_progress_bill(name: str) -> dict:
	"""Create Sales Invoice from Progress Bill.

	Args:
		name: Name of the Progress Bill

	Returns:
		Sales Invoice document dict
	"""
	pb = frappe.get_doc("Progress Bill", name)

	if pb.docstatus != 1:
		frappe.throw(_("Progress Bill must be submitted to create Sales Invoice"))

	if pb.status == "Invoiced":
		frappe.msgprint(_("Sales Invoice already created for this Progress Bill"))

	# Get Construction Settings
	settings = frappe.get_cached_doc("Construction Settings")

	# Create Sales Invoice
	si = frappe.new_doc("Sales Invoice")
	si.customer = pb.customer
	si.posting_date = frappe.utils.today()
	si.project = pb.project
	si.cost_center = pb.cost_center
	si.progress_bill = pb.name

	# Add items
	for item in pb.items:
		si.append("items", {
			"item_code": item.boq_item,  # Use BOQ Item as reference
			"description": frappe.db.get_value("BOQ Item", item.boq_item, "description"),
			"qty": item.this_period_qty,
			"rate": item.rate,
			"amount": item.this_period_amount,
			"project": pb.project,
			"cost_center": pb.cost_center
		})

	# Add retention as a negative line if configured
	if settings.customer_retention_account:
		total_retention = sum(flt(item.retention_amount) for item in pb.items)
		if total_retention > 0:
			si.append("items", {
				"item_name": "Retention",
				"description": f"Retention @ {pb.retention_percent}%",
				"qty": 1,
				"rate": -total_retention,
				"amount": -total_retention,
				"income_account": settings.customer_retention_account,
				"project": pb.project,
				"cost_center": pb.cost_center
			})

	# Add advance adjustment as a negative line
	if flt(pb.advance_adjustment_amount) > 0:
		si.append("items", {
			"item_name": "Advance Adjustment",
			"description": "Advance Adjustment",
			"qty": 1,
			"rate": -flt(pb.advance_adjustment_amount),
			"amount": -flt(pb.advance_adjustment_amount),
			"project": pb.project,
			"cost_center": pb.cost_center
		})

	return si.as_dict()
