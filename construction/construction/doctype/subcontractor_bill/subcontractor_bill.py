# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Subcontractor Bill DocType Controller.

Handles subcontractor billing with retention and recoveries.
"""

from typing import TYPE_CHECKING

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

if TYPE_CHECKING:
	from construction.construction.doctype.measurement_sheet.measurement_sheet import MeasurementSheet
	from construction.construction.doctype.subcontractor_bill_recovery.subcontractor_bill_recovery import SubcontractorBillRecovery


class SubcontractorBill(Document):
	"""Subcontractor Bill controller.

	Manages subcontractor billing with:
	- Work measurements
	- Retention calculation
	- Advance recovery
	- Other deductions
	"""

	# Type hint for child tables
	measurements: list["MeasurementSheet"]
	other_recoveries: list["SubcontractorBillRecovery"]

	def validate(self) -> None:
		"""Validate Subcontractor Bill before save/submit."""
		self.validate_dates()
		self.fetch_agreement_details()
		self.calculate_measurements()
		self.calculate_retention()
		self.calculate_advance_recovery()
		self.calculate_net_payable()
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

	def fetch_agreement_details(self) -> None:
		"""Fetch details from Subcontract Agreement."""
		if self.agreement and not self.supplier:
			agreement = frappe.get_cached_doc("Subcontract Agreement", self.agreement)
			self.supplier = agreement.supplier
			self.project = agreement.project
			self.cost_center = agreement.cost_center

	def calculate_measurements(self) -> None:
		"""Calculate total value from measurements."""
		if not self.measurements:
			frappe.throw(_("Subcontractor Bill must have at least one measurement"))

		self.this_period_value = sum(flt(item.amount) for item in self.measurements)

	def calculate_retention(self) -> None:
		"""Calculate retention from agreement."""
		if not self.agreement:
			return

		agreement = frappe.get_cached_doc("Subcontract Agreement", self.agreement)
		retention_percent = flt(agreement.retention_percent)

		self.retention_this_period = flt(self.this_period_value) * retention_percent / 100

	def calculate_advance_recovery(self) -> None:
		"""Calculate advance recovery.

		TODO: Implement logic to calculate advance recovery based on:
		- Mobilization advance from agreement
		- Recovery schedule
		- Previous recoveries
		"""
		# Placeholder - implement recovery logic
		if not hasattr(self, 'advance_recovery') or self.advance_recovery is None:
			self.advance_recovery = 0

	def calculate_net_payable(self) -> None:
		"""Calculate net payable amount."""
		# Sum other recoveries
		total_other_recoveries = sum(
			flt(recovery.amount) for recovery in self.other_recoveries
		) if self.other_recoveries else 0

		# Net = Gross - Retention - Advance Recovery - Other Recoveries
		self.net_payable = (
			flt(self.this_period_value)
			- flt(self.retention_this_period)
			- flt(self.advance_recovery)
			- total_other_recoveries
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
def make_purchase_invoice_from_subcontractor_bill(name: str) -> dict:
	"""Create Purchase Invoice from Subcontractor Bill.

	Args:
		name: Name of the Subcontractor Bill

	Returns:
		Purchase Invoice document dict
	"""
	scb = frappe.get_doc("Subcontractor Bill", name)

	if scb.docstatus != 1:
		frappe.throw(_("Subcontractor Bill must be submitted to create Purchase Invoice"))

	if scb.status == "Invoiced":
		frappe.msgprint(_("Purchase Invoice already created for this Subcontractor Bill"))

	# Get Construction Settings
	settings = frappe.get_cached_doc("Construction Settings")

	# Create Purchase Invoice
	pi = frappe.new_doc("Purchase Invoice")
	pi.supplier = scb.supplier
	pi.posting_date = frappe.utils.today()
	pi.project = scb.project
	pi.cost_center = scb.cost_center
	pi.subcontractor_bill = scb.name

	# Add measurement items
	for item in scb.measurements:
		pi.append("items", {
			"item_code": item.boq_item if item.boq_item else None,
			"item_name": item.description or "Subcontractor Work",
			"description": item.description,
			"qty": item.qty_measured,
			"uom": item.uom,
			"rate": item.rate,
			"amount": item.amount,
			"project": scb.project,
			"cost_center": scb.cost_center
		})

	# Add retention as a negative line if configured
	if settings.supplier_retention_account and flt(scb.retention_this_period) > 0:
		pi.append("items", {
			"item_name": "Retention",
			"description": f"Retention",
			"qty": 1,
			"rate": -flt(scb.retention_this_period),
			"amount": -flt(scb.retention_this_period),
			"expense_account": settings.supplier_retention_account,
			"project": scb.project,
			"cost_center": scb.cost_center
		})

	# Add advance recovery as a negative line
	if flt(scb.advance_recovery) > 0:
		pi.append("items", {
			"item_name": "Advance Recovery",
			"description": "Advance Recovery",
			"qty": 1,
			"rate": -flt(scb.advance_recovery),
			"amount": -flt(scb.advance_recovery),
			"project": scb.project,
			"cost_center": scb.cost_center
		})

	# Add other recoveries as negative lines
	if scb.other_recoveries:
		for recovery in scb.other_recoveries:
			pi.append("items", {
				"item_name": recovery.reason or "Other Recovery",
				"description": recovery.reason,
				"qty": 1,
				"rate": -flt(recovery.amount),
				"amount": -flt(recovery.amount),
				"project": scb.project,
				"cost_center": scb.cost_center
			})

	return pi.as_dict()
