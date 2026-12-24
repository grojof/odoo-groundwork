from odoo import Command
from odoo.tests import TransactionCase, tagged


@tagged("post_install", "-at_install")
class TestHiddenBrandAccount(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        account = cls.env["account.account"]
        cls.default, cls.by_brand, cls.by_partner = (
            account.create(
                {
                    "name": name,
                    "code": code,
                    "account_type": "asset_receivable",
                    "reconcile": True,
                }
            )
            for name, code in (("Default", "HB01"), ("Brand", "HB02"), ("Both", "HB03"))
        )
        cls.income = account.create(
            {"name": "Income", "code": "HB70", "account_type": "income"}
        )
        cls.partner = cls.env["res.partner"].create(
            {"name": "Customer", "property_account_receivable_id": cls.default.id}
        )
        cls.brand = cls.env["res.brand"].create({"name": "Brand"})
        cls._rule(cls.by_brand)

    @classmethod
    def _rule(cls, account, partner=None):
        return cls.env["res.partner.account.brand"].create(
            {
                "partner_id": partner and partner.id,
                "account_id": account.id,
                "brand_id": cls.brand.id,
                "account_type": "asset_receivable",
            }
        )

    def _line(self):
        return Command.create(
            {
                "name": "Line",
                "quantity": 1,
                "price_unit": 42,
                "tax_ids": [],
                "account_id": self.income.id,
            }
        )

    def _invoice(self, **values):
        return self.env["account.move"].create(
            {
                "move_type": "out_invoice",
                "partner_id": self.partner.id,
                "invoice_line_ids": [self._line()],
                **values,
            }
        )

    def _receivable(self, move):
        return move.line_ids.filtered(
            lambda line: line.account_id.account_type == "asset_receivable"
        ).account_id

    def test_no_brand_keeps_partner_account(self):
        self.assertEqual(self._receivable(self._invoice()), self.default)

    def test_create_with_brand(self):
        move = self._invoice(brand_id=self.brand.id)
        self.assertEqual(self._receivable(move), self.by_brand)

    def test_customer_rule_wins(self):
        self._rule(self.by_partner, self.partner)
        move = self._invoice(brand_id=self.brand.id)
        self.assertEqual(self._receivable(move), self.by_partner)

    def test_write_brand_and_lines(self):
        move = self._invoice()
        move.write(
            {
                "brand_id": self.brand.id,
                "invoice_line_ids": [Command.clear(), self._line()],
            }
        )
        self.assertEqual(self._receivable(move), self.by_brand)
