# -*- coding: utf-8 -*-
"""19.0.0.4.48: Verify Transfer reads the pallet's real stock record.

M/WR/18067 (VERDURE) could not be verified: pallets 1023 R and 40342 were
relocated while a counted quantity was still pending, so Odoo kept a 0-kg
record at the old location. The NEGATIVE STOCK PREVENTION check in server
action "X_Verifier Check on Receipt" takes the first stock record of the
pallet + product + lot, got the 0-kg one and reported the pallet as having
no stock.

Skip 0-kg records and take the one with the most stock. Records below zero
are still read as before. Same release (code): relocating a pallet clears
the pending count on the location it leaves, so no new 0-kg record stays.
Old code kept as an attachment; running it again changes nothing.
"""
import base64
import logging
import re

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)

TAG = '19.0.0.4.48'
LOOKUP = re.compile(
    r"(?P<head>quant = env\['stock\.quant'\]\.search\(\[\s*"
    r"\('package_id', '=', package_id\),\s*"
    r"\('product_id', '=', product_id\),"
    r"(?P<sep>\s*)"
    r"\('lot_id', '=', lot_id\),?)"
    r"(?P<tail>\s*\]), limit=1\)")


def _fixed(m):
    return "%s%s('quantity', '!=', 0),%s, order='quantity desc', limit=1)" % (
        m.group('head'), m.group('sep'), m.group('tail'))


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {'lang': 'en_US'})
    actions = env['ir.actions.server'].with_context(active_test=False).search([
        ('model_id.model', '=', 'stock.picking'),
        ('state', '=', 'code'),
        ('code', 'ilike', 'NEGATIVE STOCK PREVENTION'),
    ])
    for action in actions:
        code = action.code or ''
        new, n = LOOKUP.subn(_fixed, code)
        if not n:
            _logger.info("%s: action %s (%s): stock lookup not found or already fixed",
                         TAG, action.id, action.name)
            continue
        env['ir.attachment'].create({
            'name': 'server_action_%s_before_%s.py' % (action.id, TAG),
            'res_model': 'ir.actions.server',
            'res_id': action.id,
            'mimetype': 'text/plain',
            'datas': base64.b64encode(code.encode('utf-8')),
            'description': '%s: Verify skips 0-kg stock records' % TAG,
        })
        action.write({'code': new})
        _logger.info("%s: action %s (%s): Verify skips 0-kg stock records",
                     TAG, action.id, action.name)
