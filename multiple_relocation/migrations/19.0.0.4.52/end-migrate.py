# -*- coding: utf-8 -*-
"""19.0.0.4.52: the Annex Inventory Analyst may create pallet numbers.

Agreed exception to "same as 17": this account encodes the new physical
pallet numbers during receiving. It is added to the Pallet Creation group,
which only gives rights on pallets (create, edit, delete).
Running it again changes nothing.
"""
import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)

TAG = '19.0.0.4.52'
USER = 'ANNEX INVENTORY ANALYST'


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {'lang': 'en_US'})
    # Studio group without an xmlid: take it from its own access line.
    group = env['ir.model.access'].search([
        ('model_id.model', '=', 'stock.package'), ('perm_create', '=', True),
        ('group_id.name', '=', 'Pallet Creation')]).group_id
    user = env['res.users'].search([('name', '=', USER), ('share', '=', False)])
    if len(group) != 1 or len(user) != 1:
        _logger.warning("%s: found %s group(s) and %s user(s), nothing changed",
                        TAG, len(group), len(user))
        return
    if user in group.user_ids:
        _logger.info("%s: %s is already in %s", TAG, USER, group.name)
        return
    group.write({'user_ids': [(4, user.id)]})
    _logger.info("%s: %s (id %s) added to %s", TAG, USER, user.id, group.name)
