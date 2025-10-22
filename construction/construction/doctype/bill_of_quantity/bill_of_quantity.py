# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Bill of Quantity DocType Controller.

This module handles BOQ validation, calculations, and business logic.
BOQ Items are now standalone documents linked to this BOQ.
"""

from typing import TYPE_CHECKING

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import flt

if TYPE_CHECKING:
	from construction.construction.doctype.boq_item.boq_item import BOQItem


class BillofQuantity(Document):
	"""Bill of Quantity controller.

	Manages BOQ items (as linked documents), rate build-ups, markup, and total cost calculations.
	"""

	def validate(self) -> None:
		"""Validate BOQ before save/submit.

		- Set version from name
		- Set default currency from company
		- Calculate totals
		- Validate items
		"""
		self.set_version()
		self.set_default_currency()
		self.validate_items()
		self.calculate_totals()
		self.update_status()

	def on_submit(self) -> None:
		"""Update status on submit."""
		self.status = "Submitted"
		self.db_set("status", "Submitted", update_modified=False)

		# Update linked BOQ Items status
		frappe.db.sql("""
			UPDATE `tabBOQ Item`
			SET status = 'Active'
			WHERE bill_of_quantity = %s
		""", self.name)

	def on_cancel(self) -> None:
		"""Update status on cancel."""
		self.status = "Cancelled"
		self.db_set("status", "Cancelled", update_modified=False)

		# Update linked BOQ Items status
		frappe.db.sql("""
			UPDATE `tabBOQ Item`
			SET status = 'Cancelled'
			WHERE bill_of_quantity = %s
		""", self.name)

	def set_version(self) -> None:
		"""Set version field from document name."""
		if self.name and not self.version:
			self.version = self.name

	def set_default_currency(self) -> None:
		"""Set default currency from company if not set."""
		if not self.currency and self.project:
			project = frappe.get_doc("Project", self.project)
			if project.company:
				company = frappe.get_cached_doc("Company", project.company)
				self.currency = company.default_currency

	def get_boq_items(self) -> list:
		"""Get all BOQ Items linked to this BOQ.

		Returns:
			List of BOQ Item documents
		"""
		if not self.name:
			return []

		return frappe.get_all(
			"BOQ Item",
			filters={"bill_of_quantity": self.name},
			fields=["*"],
			order_by="wbs_code"
		)

	def validate_items(self) -> None:
		"""Validate BOQ items.

		- Ensure at least one item
		- Items are validated in their own DocType
		"""
		items = self.get_boq_items()

		if not items:
			frappe.msgprint(
				_("BOQ should have at least one BOQ Item. Click 'New BOQ Item' after saving."),
				indicator="orange",
				alert=True
			)

	def calculate_totals(self) -> None:
		"""Calculate total estimated cost with markup and contingency."""
		# Get all linked BOQ Items
		items = self.get_boq_items()

		# Sum all item amounts
		base_total = sum(flt(item.get("amount", 0)) for item in items)

		# Apply markup
		markup_amount = base_total * flt(self.markup_percent) / 100

		# Apply contingency
		contingency_amount = (base_total + markup_amount) * flt(self.contingency_percent) / 100

		# Final total
		self.total_estimated_cost = base_total + markup_amount + contingency_amount

	def update_status(self) -> None:
		"""Update status based on document state."""
		if self.docstatus == 0:
			self.status = "Draft"
		elif self.docstatus == 1:
			self.status = "Submitted"
		elif self.docstatus == 2:
			self.status = "Cancelled"


@frappe.whitelist()
def make_material_request_from_boq(boq: str, only_shortfall: int = 1) -> dict:
	"""Create Material Request from BOQ.

	Args:
		boq: Name of the Bill of Quantity
		only_shortfall: If 1, create MR only for shortfall (BOQ qty - issued qty)

	Returns:
		Material Request document dict
	"""
	from construction.construction.utils.stock_utils import get_issued_qty_for_boq_item

	boq_doc = frappe.get_doc("Bill of Quantity", boq)

	if boq_doc.docstatus != 1:
		frappe.throw(_("BOQ must be submitted to create Material Request"))

	# Get project details
	project = frappe.get_cached_doc("Project", boq_doc.project)

	# Get target warehouse (site warehouse from project)
	target_warehouse = frappe.db.get_value("Project", boq_doc.project, "site_warehouse")

	if not target_warehouse:
		frappe.throw(_("Please set Site Warehouse in Project {0}").format(boq_doc.project))

	# Get Construction Settings
	settings = frappe.get_cached_doc("Construction Settings")

	# Create MR
	mr = frappe.new_doc("Material Request")
	mr.material_request_type = "Material Transfer"
	mr.schedule_date = frappe.utils.today()
	mr.set_warehouse = target_warehouse

	# Set project and cost center
	mr.project = boq_doc.project
	mr.cost_center = boq_doc.cost_center

	# Get BOQ Items
	boq_items = frappe.get_all(
		"BOQ Item",
		filters={"bill_of_quantity": boq},
		fields=["name", "item_code", "qty", "uom", "warehouse", "description", "cost_head"],
		order_by="wbs_code"
	)

	# Add items
	for item in boq_items:
		# Skip non-stock items
		if not item.item_code:
			continue

		# Skip non-material items
		if item.cost_head != "Material":
			continue

		required_qty = flt(item.qty)

		if only_shortfall:
			# Get issued qty
			issued_qty = get_issued_qty_for_boq_item(item.name, boq_doc.project)
			required_qty = required_qty - issued_qty

			# Skip if already issued enough
			if required_qty <= 0:
				continue

			# Check allow_over_issue setting
			if not settings.allow_over_issue_against_boq and required_qty < 0:
				continue

		mr.append("items", {
			"item_code": item.item_code,
			"qty": required_qty,
			"uom": item.uom,
			"warehouse": item.warehouse or target_warehouse,
			"schedule_date": frappe.utils.today(),
			"project": boq_doc.project,
			"cost_center": boq_doc.cost_center,
			"boq_item": item.name,  # Link to BOQ Item
			"description": item.description
		})

	if not mr.items:
		frappe.msgprint(_("No items to request. All items are already issued or non-stock."))
		return None

	return mr.as_dict()
