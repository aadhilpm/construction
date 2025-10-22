# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Rate Build Up DocType Controller.

Child table for detailed rate analysis in BOQ Items.
"""

from frappe.model.document import Document
from frappe.utils import flt


class RateBuildUp(Document):
	"""Rate Build Up controller.

	Breaks down the rate for a BOQ item into resource components.
	"""

	def validate(self) -> None:
		"""Calculate cost from qty and rate."""
		self.cost = flt(self.qty) * flt(self.rate)
