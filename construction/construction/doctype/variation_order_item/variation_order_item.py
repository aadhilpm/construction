# Copyright (c) 2025, Badeel Technology and contributors
# For license information, please see license.txt

"""Variation Order Item DocType Controller.

Child table for items affected by variation orders.
"""

from frappe.model.document import Document
from frappe.utils import flt


class VariationOrderItem(Document):
	"""Variation Order Item controller.

	Tracks quantity and cost changes for BOQ items.
	"""

	def validate(self) -> None:
		"""Calculate amount delta from qty delta and rate."""
		self.amount_delta = flt(self.qty_delta) * flt(self.rate)
