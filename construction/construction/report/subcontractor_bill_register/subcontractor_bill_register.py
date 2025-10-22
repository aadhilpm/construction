# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Subcontractor Bill Register Report.

Tracks subcontractor bills with payment status.
"""

from typing import Dict, List, Tuple

import frappe
from frappe import _


def execute(filters: Dict = None) -> Tuple[List[Dict], List[Dict]]:
	"""Execute Subcontractor Bill Register report."""
	columns = get_columns()
	data = get_data(filters)

	return columns, data


def get_columns() -> List[Dict]:
	"""Get report columns."""
	return [
		{"label": _("Subcontractor Bill"), "fieldname": "subcontractor_bill", "fieldtype": "Link", "options": "Subcontractor Bill", "width": 150},
		{"label": _("Agreement"), "fieldname": "agreement", "fieldtype": "Link", "options": "Subcontract Agreement", "width": 150},
		{"label": _("Supplier"), "fieldname": "supplier", "fieldtype": "Link", "options": "Supplier", "width": 150},
		{"label": _("Project"), "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 150},
		{"label": _("Period From"), "fieldname": "billing_period_from", "fieldtype": "Date", "width": 100},
		{"label": _("Period To"), "fieldname": "billing_period_to", "fieldtype": "Date", "width": 100},
		{"label": _("Certified Value"), "fieldname": "this_period_value", "fieldtype": "Currency", "width": 120},
		{"label": _("Retention"), "fieldname": "retention_this_period", "fieldtype": "Currency", "width": 120},
		{"label": _("Net Payable"), "fieldname": "net_payable", "fieldtype": "Currency", "width": 120},
		{"label": _("Status"), "fieldname": "status", "fieldtype": "Data", "width": 100}
	]


def get_data(filters: Dict) -> List[Dict]:
	"""Get report data."""
	data = []

	# Build filters
	bill_filters = {"docstatus": 1}
	if filters:
		if filters.get("project"):
			bill_filters["project"] = filters.get("project")
		if filters.get("supplier"):
			bill_filters["supplier"] = filters.get("supplier")
		if filters.get("from_date"):
			bill_filters["billing_period_from"] = [">=", filters.get("from_date")]
		if filters.get("to_date"):
			bill_filters["billing_period_to"] = ["<=", filters.get("to_date")]

	# Get subcontractor bills
	bills = frappe.get_all(
		"Subcontractor Bill",
		filters=bill_filters,
		fields=[
			"name", "agreement", "supplier", "project", "billing_period_from", "billing_period_to",
			"this_period_value", "retention_this_period", "net_payable", "status"
		],
		order_by="billing_period_from desc"
	)

	for bill in bills:
		data.append({
			"subcontractor_bill": bill.name,
			"agreement": bill.agreement,
			"supplier": bill.supplier,
			"project": bill.project,
			"billing_period_from": bill.billing_period_from,
			"billing_period_to": bill.billing_period_to,
			"this_period_value": bill.this_period_value,
			"retention_this_period": bill.retention_this_period,
			"net_payable": bill.net_payable,
			"status": bill.status
		})

	return data
