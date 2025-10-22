# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Stock-related utility functions.

Helper functions for querying stock ledger and material consumption.
"""

from typing import Optional

import frappe
from frappe.utils import flt


def get_issued_qty_for_boq_item(boq_item: str, project: str) -> float:
	"""Get total issued quantity for a BOQ item.

	Args:
		boq_item: Name of the BOQ Item
		project: Name of the Project

	Returns:
		Total issued quantity
	"""
	# Query Stock Ledger Entry for issues to project
	# Assumes custom field 'boq_item' on Stock Entry Detail
	issued_qty = frappe.db.sql(
		"""
		SELECT
			SUM(ABS(sle.actual_qty)) as total_qty
		FROM
			`tabStock Ledger Entry` sle
		INNER JOIN
			`tabStock Entry Detail` sed ON sed.name = sle.voucher_detail_no
		WHERE
			sle.voucher_type = 'Stock Entry'
			AND sed.boq_item = %(boq_item)s
			AND sle.project = %(project)s
			AND sle.actual_qty < 0
		""",
		{"boq_item": boq_item, "project": project},
		as_dict=True
	)

	return flt(issued_qty[0].total_qty) if issued_qty else 0.0


def get_issued_qty_by_project(project: str, item_code: Optional[str] = None) -> dict:
	"""Get issued quantities by item for a project.

	Args:
		project: Name of the Project
		item_code: Optional item code filter

	Returns:
		Dict mapping item_code to issued qty
	"""
	filters = {
		"project": project,
		"voucher_type": "Stock Entry",
		"actual_qty": ["<", 0]
	}

	if item_code:
		filters["item_code"] = item_code

	entries = frappe.get_all(
		"Stock Ledger Entry",
		filters=filters,
		fields=["item_code", "SUM(ABS(actual_qty)) as total_qty"],
		group_by="item_code"
	)

	return {entry.item_code: flt(entry.total_qty) for entry in entries}
