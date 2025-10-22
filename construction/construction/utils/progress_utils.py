# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Progress billing utility functions.

Helper functions for cumulative calculations in progress billing.
"""

from typing import Optional

import frappe
from frappe.utils import flt


def get_previous_cumulative_qty(
	boq_item: str,
	project: str,
	exclude_bill: Optional[str] = None
) -> float:
	"""Get previous cumulative quantity for a BOQ item across all prior progress bills.

	Args:
		boq_item: Name of the BOQ Item
		project: Name of the Project
		exclude_bill: Progress Bill to exclude (current bill being processed)

	Returns:
		Previous cumulative quantity
	"""
	filters = {
		"boq_item": boq_item,
		"parent": ["!=", exclude_bill] if exclude_bill else ["is", "set"]
	}

	# Get parent Progress Bill with project filter
	progress_bills = frappe.get_all(
		"Progress Bill",
		filters={"project": project, "docstatus": 1},
		pluck="name"
	)

	if not progress_bills:
		return 0.0

	# Get sum of this_period_qty from all submitted bills
	total_qty = frappe.db.sql(
		"""
		SELECT
			SUM(this_period_qty) as total
		FROM
			`tabProgress Bill Item`
		WHERE
			boq_item = %(boq_item)s
			AND parent IN %(progress_bills)s
			AND parenttype = 'Progress Bill'
			{exclude_clause}
		""".format(
			exclude_clause="AND parent != %(exclude_bill)s" if exclude_bill else ""
		),
		{
			"boq_item": boq_item,
			"progress_bills": progress_bills,
			"exclude_bill": exclude_bill
		},
		as_dict=True
	)

	return flt(total_qty[0].total) if total_qty and total_qty[0].total else 0.0


def get_cumulative_certified_by_project(project: str) -> dict:
	"""Get cumulative certified quantities by BOQ item for a project.

	Args:
		project: Name of the Project

	Returns:
		Dict mapping boq_item to cumulative certified qty
	"""
	progress_bills = frappe.get_all(
		"Progress Bill",
		filters={"project": project, "docstatus": 1},
		pluck="name"
	)

	if not progress_bills:
		return {}

	items = frappe.db.sql(
		"""
		SELECT
			boq_item,
			SUM(this_period_qty) as total_qty
		FROM
			`tabProgress Bill Item`
		WHERE
			parent IN %(progress_bills)s
			AND parenttype = 'Progress Bill'
		GROUP BY
			boq_item
		""",
		{"progress_bills": progress_bills},
		as_dict=True
	)

	return {item.boq_item: flt(item.total_qty) for item in items}
