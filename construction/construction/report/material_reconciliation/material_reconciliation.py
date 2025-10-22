# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Material Reconciliation Report.

Compares BOQ quantities with actual issued quantities.
"""

from typing import Dict, List, Tuple

import frappe
from frappe import _
from frappe.utils import flt

from construction.construction.utils.stock_utils import get_issued_qty_for_boq_item


def execute(filters: Dict = None) -> Tuple[List[Dict], List[Dict]]:
	"""Execute Material Reconciliation report.

	Args:
		filters: Report filters (project, boq)

	Returns:
		Tuple of (columns, data)
	"""
	columns = get_columns()
	data = get_data(filters)

	return columns, data


def get_columns() -> List[Dict]:
	"""Get report columns."""
	return [
		{
			"label": _("BOQ Item"),
			"fieldname": "boq_item",
			"fieldtype": "Link",
			"options": "BOQ Item",
			"width": 120
		},
		{
			"label": _("Description"),
			"fieldname": "description",
			"fieldtype": "Data",
			"width": 200
		},
		{
			"label": _("UOM"),
			"fieldname": "uom",
			"fieldtype": "Link",
			"options": "UOM",
			"width": 80
		},
		{
			"label": _("BOQ Qty"),
			"fieldname": "boq_qty",
			"fieldtype": "Float",
			"width": 100
		},
		{
			"label": _("BOQ Value"),
			"fieldname": "boq_value",
			"fieldtype": "Currency",
			"width": 120
		},
		{
			"label": _("Issued Qty"),
			"fieldname": "issued_qty",
			"fieldtype": "Float",
			"width": 100
		},
		{
			"label": _("Issued Value"),
			"fieldname": "issued_value",
			"fieldtype": "Currency",
			"width": 120
		},
		{
			"label": _("Variance Qty"),
			"fieldname": "variance_qty",
			"fieldtype": "Float",
			"width": 100
		},
		{
			"label": _("Variance %"),
			"fieldname": "variance_percent",
			"fieldtype": "Percent",
			"width": 100
		}
	]


def get_data(filters: Dict) -> List[Dict]:
	"""Get report data."""
	data = []

	if not filters or not filters.get("project"):
		return data

	project = filters.get("project")

	# Get BOQ for project
	boq_filters = {"project": project, "docstatus": 1}
	if filters.get("boq"):
		boq_filters["name"] = filters.get("boq")

	boqs = frappe.get_all("Bill of Quantity", filters=boq_filters, pluck="name", order_by="creation desc")

	if not boqs:
		return data

	# Use latest BOQ
	boq = boqs[0]

	# Get BOQ items (only material items)
	boq_items = frappe.get_all(
		"BOQ Item",
		filters={"bill_of_quantity": boq, "cost_head": "Material"},
		fields=["name", "description", "uom", "qty", "rate", "amount", "item_code"],
		order_by="wbs_code"
	)

	for item in boq_items:
		# Get issued qty for this BOQ item
		issued_qty = get_issued_qty_for_boq_item(item.name, project)

		# Calculate variance
		variance_qty = flt(item.qty) - issued_qty
		variance_pct = (variance_qty / flt(item.qty) * 100) if flt(item.qty) else 0.0

		data.append({
			"boq_item": item.name,
			"description": item.description,
			"uom": item.uom,
			"boq_qty": item.qty,
			"boq_value": item.amount,
			"issued_qty": issued_qty,
			"issued_value": issued_qty * flt(item.rate),
			"variance_qty": variance_qty,
			"variance_percent": variance_pct
		})

	return data
