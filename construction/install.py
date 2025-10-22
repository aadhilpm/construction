# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Installation scripts for Construction app.

Creates necessary roles and custom fields on ERPNext DocTypes.
"""

import frappe
from frappe.custom.doctype.custom_field.custom_field import create_custom_fields


def after_install():
	"""Run after app installation.

	Creates:
	- Construction roles
	- Custom fields on ERPNext DocTypes
	"""
	create_construction_roles()
	create_custom_fields_for_erpnext()
	frappe.db.commit()


def create_construction_roles():
	"""Create Construction-specific roles."""
	roles = [
		"Construction Manager",
		"Site Engineer",
		"Quantity Surveyor",
		"Commercial",
		"Storekeeper",
		"Executive"
	]

	for role in roles:
		if not frappe.db.exists("Role", role):
			frappe.get_doc({
				"doctype": "Role",
				"role_name": role,
				"desk_access": 1
			}).insert(ignore_permissions=True)

	print("Construction roles created successfully")


def create_custom_fields_for_erpnext():
	"""Create custom fields on ERPNext DocTypes for Construction integration."""

	custom_fields = {
		"Project": [
			{
				"fieldname": "site_warehouse",
				"label": "Site Warehouse",
				"fieldtype": "Link",
				"options": "Warehouse",
				"insert_after": "cost_center",
				"description": "Default warehouse for site material issues"
			}
		],
		"Task": [
			{
				"fieldname": "construction_section",
				"label": "Construction Details",
				"fieldtype": "Section Break",
				"insert_after": "review_date",
				"collapsible": 1
			},
			{
				"fieldname": "custom_project_schedule",
				"label": "Project Schedule",
				"fieldtype": "Link",
				"options": "Project Schedule",
				"insert_after": "construction_section",
				"description": "Link to parent Project Schedule",
				"in_list_view": 0,
				"in_standard_filter": 1
			},
			{
				"fieldname": "custom_baseline_locked",
				"label": "Baseline Locked",
				"fieldtype": "Check",
				"insert_after": "custom_project_schedule",
				"description": "Task baseline is locked when schedule is submitted",
				"read_only": 1,
				"default": 0
			},
			{
				"fieldname": "custom_task_id",
				"label": "Task ID",
				"fieldtype": "Data",
				"insert_after": "custom_project_schedule",
				"description": "WBS Task ID (e.g., 1.1, 1.2)",
				"in_list_view": 1
			},
			{
				"fieldname": "custom_boq_item",
				"label": "BOQ Item",
				"fieldtype": "Link",
				"options": "BOQ Item",
				"insert_after": "custom_task_id",
				"description": "Link to BOQ Item for cost integration"
			},
			{
				"fieldname": "construction_column_break",
				"label": "",
				"fieldtype": "Column Break",
				"insert_after": "custom_boq_item"
			},
			{
				"fieldname": "custom_planned_cost",
				"label": "Planned Cost",
				"fieldtype": "Currency",
				"insert_after": "construction_column_break",
				"description": "Planned cost from BOQ",
				"read_only": 1
			},
			{
				"fieldname": "custom_actual_cost",
				"label": "Actual Cost",
				"fieldtype": "Currency",
				"insert_after": "custom_planned_cost",
				"description": "Actual cost from GL entries",
				"read_only": 1
			},
			{
				"fieldname": "custom_schedule_variance_days",
				"label": "Schedule Variance (Days)",
				"fieldtype": "Int",
				"insert_after": "custom_actual_cost",
				"description": "Planned duration - Actual duration",
				"read_only": 1
			},
			{
				"fieldname": "resources_section",
				"label": "Resource Allocation",
				"fieldtype": "Section Break",
				"insert_after": "custom_schedule_variance_days",
				"collapsible": 1
			},
			{
				"fieldname": "custom_resources",
				"label": "Resources",
				"fieldtype": "Table",
				"options": "Resource Allocation",
				"insert_after": "resources_section",
				"description": "Resource allocation for this task"
			}
		],
		"Task Depends On": [
			{
				"fieldname": "custom_dependency_type",
				"label": "Dependency Type",
				"fieldtype": "Select",
				"options": "Finish-to-Start (FS)\nStart-to-Start (SS)\nFinish-to-Finish (FF)\nStart-to-Finish (SF)",
				"default": "Finish-to-Start (FS)",
				"insert_after": "task",
				"description": "Type of dependency for CPM calculation"
			},
			{
				"fieldname": "custom_lag_days",
				"label": "Lag Days",
				"fieldtype": "Int",
				"default": 0,
				"insert_after": "custom_dependency_type",
				"description": "Lag time in days (can be negative for lead time)"
			}
		],
		"Stock Entry Detail": [
			{
				"fieldname": "boq_item",
				"label": "BOQ Item",
				"fieldtype": "Link",
				"options": "BOQ Item",
				"insert_after": "item_code",
				"description": "Link to BOQ Item for tracking material consumption"
			}
		],
		"Material Request Item": [
			{
				"fieldname": "boq_item",
				"label": "BOQ Item",
				"fieldtype": "Link",
				"options": "BOQ Item",
				"insert_after": "item_code",
				"description": "Link to BOQ Item"
			}
		],
		"Sales Invoice": [
			{
				"fieldname": "progress_bill",
				"label": "Progress Bill",
				"fieldtype": "Link",
				"options": "Progress Bill",
				"insert_after": "project",
				"description": "Link to Progress Bill"
			}
		],
		"Purchase Invoice": [
			{
				"fieldname": "subcontractor_bill",
				"label": "Subcontractor Bill",
				"fieldtype": "Link",
				"options": "Subcontractor Bill",
				"insert_after": "project",
				"description": "Link to Subcontractor Bill"
			}
		]
	}

	create_custom_fields(custom_fields, update=True)

	print("Custom fields created successfully")
