# -*- coding: utf-8 -*-
"""19.0.0.4.51: creating pallet numbers is limited again, as on 17.

On 17 only the Pallet Creation group could create pallets. The 17->19
upgrade opened it to every inventory user; 19.0.0.4.50 left it open until
VIFEL decided. Decision: same as 17. Pallet Creation keeps its own right
(stock.package_stock_manager_pointperson), so add a user to that group to
let them create pallets. Existing pallets are not touched.
Running it again changes nothing.
"""
import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)

TAG = '19.0.0.4.51'


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {'lang': 'en_US'})
    standard = env['ir.model.access']
    for name in ('access_stock_package_stock_user',
                 'access_stock_package_stock_manager'):
        standard |= env.ref('stock.%s' % name, raise_if_not_found=False) or standard
    others = env['ir.model.access'].search([
        ('model_id.model', '=', 'stock.package'),
        ('perm_create', '=', True), ('id', 'not in', standard.ids)])
    if not others:
        _logger.warning("%s: no other group can create pallets, left open", TAG)
        return
    for acl in standard.filtered('perm_create'):
        acl.perm_create = False
        _logger.info("%s: %s (%s): removed create; still allowed: %s", TAG,
                     acl.name, acl.group_id.name,
                     ', '.join(a.group_id.name or 'everyone' for a in others))
