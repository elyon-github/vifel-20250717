# -*- coding: utf-8 -*-
"""19.0.0.4.49: no more 0-kg stock records left by pending counts.

1. "Set to quantity on hand" (Action menu on stock lists) was limited to
   Access Rights on 17. The 17->19 upgrade added the regular inventory user
   group back, so analysts could put a pending count on pallets without
   meaning to. Back to the 17 setting.
2. Removes the 0-kg records already left behind: no stock, nothing reserved,
   a pending count, and a done move took that same pallet out of that
   location. 0-kg records no move ever emptied (an opening balance waiting
   to be applied) are not touched. They are kept as a CSV attachment.
Same release (code): any done move clears the pending count of the pallet it
emptied, and Select Pallet Stocks no longer lists 0-kg records.
Running it again finds nothing to do.
"""
import base64
import csv
import io
import logging

from odoo import api, SUPERUSER_ID

_logger = logging.getLogger(__name__)

TAG = '19.0.0.4.49'


def _restore_action_groups(env):
    action = env.ref('stock.action_view_set_quants_tree', raise_if_not_found=False)
    user_group = env.ref('stock.group_stock_user', raise_if_not_found=False)
    if not action or not user_group or user_group not in action.group_ids:
        _logger.info("%s: Set to quantity on hand already limited", TAG)
        return
    admin_group = env.ref('base.group_erp_manager')
    action.write({'group_ids': [(4, admin_group.id), (3, user_group.id)]})
    _logger.info("%s: Set to quantity on hand limited to %s", TAG,
                 ', '.join(action.group_ids.mapped('name')))


def _remove_leftovers(env):
    cr = env.cr
    cr.execute("""
        SELECT q.id, p.name, l.name, loc.complete_name, o.name,
               q.inventory_quantity, u.login, q.write_date
          FROM stock_quant q
          JOIN stock_location loc ON loc.id = q.location_id AND loc.usage = 'internal'
          JOIN stock_package p ON p.id = q.package_id
          LEFT JOIN stock_lot l ON l.id = q.lot_id
          LEFT JOIN res_partner o ON o.id = q.owner_id
          LEFT JOIN res_users u ON u.id = q.user_id
         WHERE round(COALESCE(q.quantity, 0)::numeric, 6) = 0
           AND round(COALESCE(q.reserved_quantity, 0)::numeric, 6) = 0
           AND (q.inventory_quantity_set OR q.user_id IS NOT NULL)
           AND EXISTS (SELECT 1 FROM stock_move_line ml
                        WHERE ml.state = 'done'
                          AND ml.package_id = q.package_id
                          AND ml.location_id = q.location_id
                          AND ml.product_id = q.product_id
                          AND ml.lot_id IS NOT DISTINCT FROM q.lot_id)
         ORDER BY q.id
    """)
    rows = cr.fetchall()
    if not rows:
        _logger.info("%s: no 0-kg leftover found", TAG)
        return
    out = io.StringIO()
    writer = csv.writer(out)
    writer.writerow(['quant_id', 'pallet', 'lot', 'old_location', 'owner',
                     'pending_count', 'counted_by', 'last_update'])
    writer.writerows(rows)
    env['ir.attachment'].create({
        'name': '%s removed 0-kg stock records.csv' % TAG,
        'datas': base64.b64encode(out.getvalue().encode('utf-8')),
        'mimetype': 'text/csv',
    })
    quants = env['stock.quant'].browse([r[0] for r in rows])
    quants.action_clear_inventory_quantity()
    quants.flush_recordset()
    env['stock.quant']._unlink_zero_quants()
    _logger.info("%s: removed %s of %s 0-kg leftovers", TAG,
                 len(rows) - len(quants.exists()), len(rows))


def migrate(cr, version):
    env = api.Environment(cr, SUPERUSER_ID, {'lang': 'en_US'})
    _restore_action_groups(env)
    _remove_leftovers(env)
