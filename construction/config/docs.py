# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Documentation configuration for Construction app.

Defines documentation structure and links.
"""

def get_data():
	"""Return documentation configuration.

	Returns:
		List of documentation sections
	"""
	return [
		{
			"label": "Construction",
			"items": [
				{
					"type": "doctype",
					"name": "Bill of Quantity",
					"description": "Project BOQ with rate build-up"
				},
				{
					"type": "doctype",
					"name": "Progress Bill",
					"description": "Client RA bills with cumulative tracking"
				},
				{
					"type": "doctype",
					"name": "Subcontract Agreement",
					"description": "Subcontractor agreements"
				},
				{
					"type": "doctype",
					"name": "Subcontractor Bill",
					"description": "Subcontractor billing with retention"
				},
				{
					"type": "doctype",
					"name": "Variation Order",
					"description": "Project variations and change orders"
				},
				{
					"type": "doctype",
					"name": "Daily Site Report",
					"description": "Daily site activities"
				},
				{
					"type": "doctype",
					"name": "Equipment Log",
					"description": "Equipment usage tracking"
				}
			]
		},
		{
			"label": "Reports",
			"items": [
				{
					"type": "report",
					"name": "Project Cost Summary",
					"is_query_report": True,
					"description": "Budget vs actual cost analysis"
				},
				{
					"type": "report",
					"name": "Material Reconciliation",
					"is_query_report": True,
					"description": "BOQ vs actual material usage"
				},
				{
					"type": "report",
					"name": "RA Bill Register",
					"is_query_report": True,
					"description": "Progress bill register"
				},
				{
					"type": "report",
					"name": "Subcontractor Bill Register",
					"is_query_report": True,
					"description": "Subcontractor bill register"
				},
				{
					"type": "report",
					"name": "Equipment Utilization",
					"is_query_report": True,
					"description": "Equipment usage and downtime"
				},
				{
					"type": "report",
					"name": "Procurement Status",
					"is_query_report": True,
					"description": "Material procurement tracking"
				},
				{
					"type": "report",
					"name": "Daily Site Snapshot",
					"is_query_report": True,
					"description": "Daily site activity comparison"
				}
			]
		},
		{
			"label": "Settings",
			"items": [
				{
					"type": "doctype",
					"name": "Construction Settings",
					"description": "Construction app configuration"
				}
			]
		}
	]
