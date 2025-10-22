# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""RA Bill Register Report.

Tracks progress bills with invoicing and payment status.
"""

from typing import Dict, List, Tuple

import frappe
from frappe import _


def execute(filters: Dict = None) -> Tuple[List[Dict], List[Dict]]:
	"""Execute RA Bill Register report."""
	columns = get_columns()
	data = get_data(filters)

	return columns, data


def get_columns() -> List[Dict]:
	"""Get report columns."""
	return [
		{"label": _("Progress Bill"), "fieldname": "progress_bill", "fieldtype": "Link", "options": "Progress Bill", "width": 150},
		{"label": _("Project"), "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 150},
		{"label": _("Customer"), "fieldname": "customer", "fieldtype": "Link", "options": "Customer", "width": 150},
		{"label": _("Period From"), "fieldname": "billing_period_from", "fieldtype": "Date", "width": 100},
		{"label": _("Period To"), "fieldname": "billing_period_to", "fieldtype": "Date", "width": 100},
		{"label": _("Certified This Period"), "fieldname": "net_this_period", "fieldtype": "Currency", "width": 150},
		{"label": _("Cumulative Certified"), "fieldname": "cumulative_certified", "fieldtype": "Currency", "width": 150},
		{"label": _("Retention"), "fieldname": "retention", "fieldtype": "Currency", "width": 120},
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
		if filters.get("customer"):
			bill_filters["customer"] = filters.get("customer")
		if filters.get("from_date"):
			bill_filters["billing_period_from"] = [">=", filters.get("from_date")]
		if filters.get("to_date"):
			bill_filters["billing_period_to"] = ["<=", filters.get("to_date")]

	# Get progress bills
	bills = frappe.get_all(
		"Progress Bill",
		filters=bill_filters,
		fields=[
			"name", "project", "customer", "billing_period_from", "billing_period_to",
			"net_this_period", "cumulative_certified", "retention_percent", "status"
		],
		order_by="billing_period_from desc"
	)

	for bill in bills:
		# Calculate total retention
		retention = frappe.db.sql(
			"""
			SELECT SUM(retention_amount) as total_retention
			FROM `tabProgress Bill Item`
			WHERE parent = %(bill)s
			""",
			{"bill": bill.name},
			as_dict=True
		)

		data.append({
			"progress_bill": bill.name,
			"project": bill.project,
			"customer": bill.customer,
			"billing_period_from": bill.billing_period_from,
			"billing_period_to": bill.billing_period_to,
			"net_this_period": bill.net_this_period,
			"cumulative_certified": bill.cumulative_certified,
			"retention": retention[0].total_retention if retention and retention[0].total_retention else 0.0,
			"status": bill.status
		})

	return data
