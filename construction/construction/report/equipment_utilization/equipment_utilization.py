# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Equipment Utilization Report.

Tracks equipment run hours, fuel consumption, and downtime.
"""

from typing import Dict, List, Tuple

import frappe
from frappe import _
from frappe.utils import flt


def execute(filters: Dict = None) -> Tuple[List[Dict], List[Dict]]:
	"""Execute Equipment Utilization report."""
	columns = get_columns()
	data = get_data(filters)

	return columns, data


def get_columns() -> List[Dict]:
	"""Get report columns."""
	return [
		{"label": _("Asset"), "fieldname": "asset", "fieldtype": "Link", "options": "Asset", "width": 150},
		{"label": _("Project"), "fieldname": "project", "fieldtype": "Link", "options": "Project", "width": 150},
		{"label": _("Total Run Hours"), "fieldname": "total_run_hours", "fieldtype": "Float", "width": 120},
		{"label": _("Total Fuel"), "fieldname": "total_fuel", "fieldtype": "Float", "width": 100},
		{"label": _("Downtime Days"), "fieldname": "downtime_days", "fieldtype": "Int", "width": 100},
		{"label": _("Downtime %"), "fieldname": "downtime_percent", "fieldtype": "Percent", "width": 100}
	]


def get_data(filters: Dict) -> List[Dict]:
	"""Get report data."""
	data = []

	# Build filters
	log_filters = {}
	if filters:
		if filters.get("asset"):
			log_filters["asset"] = filters.get("asset")
		if filters.get("project"):
			log_filters["project"] = filters.get("project")
		if filters.get("from_date"):
			log_filters["date"] = [">=", filters.get("from_date")]
		if filters.get("to_date"):
			if "date" in log_filters:
				log_filters["date"] = ["between", [filters.get("from_date"), filters.get("to_date")]]
			else:
				log_filters["date"] = ["<=", filters.get("to_date")]

	# Get equipment logs grouped by asset
	logs = frappe.db.sql(
		"""
		SELECT
			asset,
			project,
			SUM(run_hours) as total_run_hours,
			SUM(fuel_qty) as total_fuel,
			COUNT(DISTINCT CASE WHEN downtime_reason IS NOT NULL AND downtime_reason != '' THEN date END) as downtime_days,
			COUNT(DISTINCT date) as total_days
		FROM
			`tabEquipment Log`
		WHERE
			{where_clause}
		GROUP BY
			asset, project
		ORDER BY
			asset
		""".format(
			where_clause=" AND ".join([f"{k} = %({k})s" for k in log_filters.keys()]) if log_filters else "1=1"
		),
		log_filters,
		as_dict=True
	)

	for log in logs:
		downtime_pct = (flt(log.downtime_days) / flt(log.total_days) * 100) if flt(log.total_days) else 0.0

		data.append({
			"asset": log.asset,
			"project": log.project,
			"total_run_hours": log.total_run_hours,
			"total_fuel": log.total_fuel,
			"downtime_days": log.downtime_days,
			"downtime_percent": downtime_pct
		})

	return data
