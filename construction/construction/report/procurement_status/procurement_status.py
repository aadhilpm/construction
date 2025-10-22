# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Procurement Status Report.

Tracks material requests, purchase orders, and receipts for projects.
"""

from typing import Dict, List, Tuple

import frappe
from frappe import _


def execute(filters: Dict = None) -> Tuple[List[Dict], List[Dict]]:
	"""Execute Procurement Status report."""
	columns = get_columns()
	data = get_data(filters)

	return columns, data


def get_columns() -> List[Dict]:
	"""Get report columns."""
	return [
		{"label": _("Project"), "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 150},
		{"label": _("Item"), "fieldname": "item_code", "fieldtype": "Link", "options": "Item", "width": 150},
		{"label": _("BOQ Qty"), "fieldname": "boq_qty", "fieldtype": "Float", "width": 100},
		{"label": _("Requested Qty"), "fieldname": "requested_qty", "fieldtype": "Float", "width": 120},
		{"label": _("Ordered Qty"), "fieldname": "ordered_qty", "fieldtype": "Float", "width": 100},
		{"label": _("Received Qty"), "fieldname": "received_qty", "fieldtype": "Float", "width": 120},
		{"label": _("Pending Qty"), "fieldname": "pending_qty", "fieldtype": "Float", "width": 100},
		{"label": _("Coverage %"), "fieldname": "coverage_percent", "fieldtype": "Percent", "width": 100}
	]


def get_data(filters: Dict) -> List[Dict]:
	"""Get report data."""
	data = []

	if not filters or not filters.get("project"):
		return data

	project = filters.get("project")

	# Get BOQ items for project
	boq = frappe.db.get_value("Bill of Quantity", {"project": project, "docstatus": 1}, "name", order_by="creation desc")

	if not boq:
		return data

	# Get BOQ items
	boq_items = frappe.get_all(
		"BOQ Item",
		filters={"bill_of_quantity": boq, "cost_head": "Material", "item_code": ["is", "set"]},
		fields=["item_code", "qty", "uom"],
		order_by="wbs_code"
	)

	for boq_item in boq_items:
		# Get material request qty
		mr_qty = frappe.db.sql(
			"""
			SELECT SUM(qty) as total
			FROM `tabMaterial Request Item`
			WHERE item_code = %(item_code)s
			AND docstatus = 1
			AND parent IN (SELECT name FROM `tabMaterial Request` WHERE project = %(project)s)
			""",
			{"item_code": boq_item.item_code, "project": project},
			as_dict=True
		)

		# Get purchase order qty
		po_qty = frappe.db.sql(
			"""
			SELECT SUM(qty) as total
			FROM `tabPurchase Order Item`
			WHERE item_code = %(item_code)s
			AND docstatus = 1
			AND parent IN (SELECT name FROM `tabPurchase Order` WHERE project = %(project)s)
			""",
			{"item_code": boq_item.item_code, "project": project},
			as_dict=True
		)

		# Get purchase receipt qty
		pr_qty = frappe.db.sql(
			"""
			SELECT SUM(qty) as total
			FROM `tabPurchase Receipt Item`
			WHERE item_code = %(item_code)s
			AND docstatus = 1
			AND parent IN (SELECT name FROM `tabPurchase Receipt` WHERE project = %(project)s)
			""",
			{"item_code": boq_item.item_code, "project": project},
			as_dict=True
		)

		requested = mr_qty[0].total if mr_qty and mr_qty[0].total else 0.0
		ordered = po_qty[0].total if po_qty and po_qty[0].total else 0.0
		received = pr_qty[0].total if pr_qty and pr_qty[0].total else 0.0
		pending = boq_item.qty - received
		coverage = (received / boq_item.qty * 100) if boq_item.qty else 0.0

		data.append({
			"project": project,
			"item_code": boq_item.item_code,
			"boq_qty": boq_item.qty,
			"requested_qty": requested,
			"ordered_qty": ordered,
			"received_qty": received,
			"pending_qty": pending,
			"coverage_percent": coverage
		})

	return data
